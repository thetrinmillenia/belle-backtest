"""TARGET POSTS for Pearl's chat (Titi, Dec 31 2026, approved layout). Reads prices only: no orders, no keys that can trade live money.

  10:00 ET: the big trend and its locked TP1 to TP5 (bots/tp_levels.py). 13:30 and 14:30 ET: the EOD sets (14:30 only when it changed).
  Each target posts once when SPX reaches it, with the next one. The numbers never move.
  When a 1H close flips the big trend, the other side of the same locked set is posted.
Runs with Pearl on or off. Posts only through the PEARL_WEBHOOK_URL secret (Titi adds it); without it the text stays in the GitHub log.
Two runs a day (about 09:20 and 13:20 ET) because one GitHub run cannot last the whole session.
"""
import datetime as dt
import os
import sys
import time

import requests

import tp_levels
from penny_common import ET, H, TRADE, spx_ratio, spy_bars

HOOK = os.environ.get("PEARL_WEBHOOK_URL", "").strip()
WORD = {1: "BULLISH", -1: "BEARISH"}


def now():
    return dt.datetime.now(ET)


def read_msg(big, lev, tps):
    head = f"**{WORD[big]}** {'above' if big == 1 else 'below'} ES {lev:g}" if lev else f"**{WORD[big]}**"
    return "\n\n".join([head] + [f"TP{x['tp']}: {x['spx']:.2f}" for x in tps])


def hit_msg(x, nxt):
    return f"**TP{x['tp']} HIT:** SPX {x['spx']:.2f}" + (f"\n\nNext: TP{nxt['tp']} {nxt['spx']:.2f}" if nxt else "")


def post(text):
    print(f"[{now():%H:%M:%S}]\n{text}\n", flush=True)
    if HOOK:
        try:
            requests.post(HOOK, json={"content": text[:1900]}, timeout=10)
        except Exception as e:
            print("discord failed", type(e).__name__)


def spy_last():
    try:
        return float(requests.get("https://data.alpaca.markets/v2/stocks/SPY/trades/latest", headers=H, params={"feed": "iex"}, timeout=10).json()["trade"]["p"])
    except Exception:
        return None


def ratio_now(day, old):
    try:
        r = tp_levels.spx_per_spy({dt.datetime.combine(day, dt.time(*divmod(b["m"], 60)), ET): b["c"] for b in spy_bars(day)})
        return r or old
    except Exception:
        return old


def main():
    day, m0 = now().date(), now().hour * 60 + now().minute
    cal = requests.get(f"{TRADE}/v2/calendar", headers=H, params={"start": str(day), "end": str(day)}, timeout=15).json()
    if not cal or cal[0].get("date") != str(day):
        print("market closed today")
        return
    close = int(cal[0]["close"][:2]) * 60 + int(cal[0]["close"][3:5])
    if not 535 <= m0 < min(close, 950):
        print(f"target posts: {now():%H:%M} ET is outside the session, nothing to do")
        return
    steps, end = ([("AM", 600)], 810) if m0 < 800 else ([("E1", 810), ("E2", 870)], 960)
    end = min(end, close)
    steps = [s for s in steps if s[1] < end - 10]
    plan, big, todo, r, last_h, r_t = None, 0, [], spx_ratio(day), None, 0.0
    while now().hour * 60 + now().minute < end:
        m = now().hour * 60 + now().minute
        if steps and m >= steps[0][1] and (now().second >= 5 or m > steps[0][1]):
            kind = steps.pop(0)[0]
            new = tp_levels.locked(day, kind)
            if new and new["trend"]:
                r = ratio_now(day, r)
                px = (spy_last() or 0) * r
                side = new["up" if new["trend"] == 1 else "down"]
                same = plan and [x["spx"] for x in side] == [x["spx"] for x in plan["up" if new["trend"] == 1 else "down"]]
                plan, big = new, new["trend"]
                left = [x for x in side if not px or (x["spx"] - px) * big > 0]
                if not same:
                    todo = left
                    post(read_msg(big, plan["trend_es"], side))
            last_h = m // 60
        if plan and time.time() - r_t > 300:
            r, r_t = ratio_now(day, r), time.time()
        if plan and m // 60 != last_h and m % 60 >= 1:   # one check after every 1H close
            last_h = m // 60
            t, lev = tp_levels.trend_now()
            if t and t != big:
                big = t
                px = (spy_last() or 0) * r
                todo = [x for x in plan["up" if big == 1 else "down"] if not px or (x["spx"] - px) * big > 0]
                post(read_msg(big, lev, todo))
        spy = spy_last() if todo else None
        while spy and todo and (spy * r - todo[0]["spx"]) * big >= 0:
            x = todo.pop(0)
            post(hit_msg(x, todo[0] if todo else None))
        time.sleep(10)
    print("done")


if __name__ == "__main__":
    main()
    sys.exit(0)
