"""TARGET POSTS for Pearl's chat (Titi, Dec 31 2026: "just send targets twice a day in pearl alerts, once 30-60 min after open then one at 14:00").
Reads prices only: no orders, no keys that can trade live money.

  10:00 ET: the big trend and its locked TP1 to TP5 (bots/tp_levels.py, the morning set).
  14:00 ET: the same post with the EOD set that was locked at 13:30 ET. Only the targets price has not reached yet.
Nothing else is posted: no target hit messages, no trend change messages.
Runs with Pearl on or off. Posts only through the PEARL_WEBHOOK_URL secret; without it the text stays in the GitHub log.
Started early by Vercel's clock (belle-cron/vercel.json); it waits for the time, posts once and ends.
"""
import datetime as dt
import os
import time

import requests

import tp_levels
from penny_common import ET, H, TRADE, spx_ratio, spy_bars

HOOK = os.environ.get("PEARL_WEBHOOK_URL", "").strip()
WORD = {1: "BULLISH", -1: "BEARISH"}
# name, set, starts allowed from, post time, last minute it may still go out (New York minutes)
POSTS = (("AM", "AM", 535, 600, 630), ("PM", "E1", 775, 840, 870))


def now():
    return dt.datetime.now(ET)


def minute():
    return now().hour * 60 + now().minute


def read_msg(big, lev, tps):
    head = f"**{WORD[big]}** {'above' if big == 1 else 'below'} ES {lev:g}" if lev else f"**{WORD[big]}**"
    return "\n\n".join([head] + [f"TP{x['tp']}: {x['spx']:.2f}" for x in tps])


def spx_now(day):
    """SPX right now: SPY's last price times today's real SPX / SPY ratio. None when it can't be read."""
    try:
        p = float(requests.get("https://data.alpaca.markets/v2/stocks/SPY/trades/latest", headers=H, params={"feed": "iex"}, timeout=10).json()["trade"]["p"])
        r = tp_levels.spx_per_spy({dt.datetime.combine(day, dt.time(*divmod(b["m"], 60)), ET): b["c"] for b in spy_bars(day)})
        return p * (r or spx_ratio(day))
    except Exception as e:
        print("SPX price failed", type(e).__name__)
        return None


def lists():
    w = requests.get(f"{TRADE}/v2/watchlists", headers=H, timeout=10).json()
    return w if isinstance(w, list) else []


def main():
    day, m = now().date(), minute()
    cal = requests.get(f"{TRADE}/v2/calendar", headers=H, params={"start": str(day), "end": str(day)}, timeout=15).json()
    if not cal or cal[0].get("date") != str(day):
        print("market closed today")
        return
    close = int(cal[0]["close"][:2]) * 60 + int(cal[0]["close"][3:5])
    job = next((p for p in POSTS if p[2] <= m < p[4] and p[3] < close), None)
    if not job:
        print(f"target posts: {now():%H:%M} ET is not a posting time, nothing to do")
        return
    name, kind, _, at, last = job
    mark = f"tppost-{day}-{name}"   # an empty paper watchlist, so a second start never posts twice
    while minute() < at or (minute() == at and now().second < 5):
        time.sleep(10)
    if any(w.get("name") == mark for w in lists()):
        print("already posted")
        return
    while minute() < last:
        plan = tp_levels.locked(day, kind)
        big, lev = tp_levels.trend_now()
        if plan and not big:
            big, lev = plan["trend"], plan["trend_es"]
        if plan and big:
            px = spx_now(day) if name == "PM" else None
            side = [x for x in plan["up" if big == 1 else "down"] if not px or (x["spx"] - px) * big > 0]
            text = read_msg(big, lev, side)
            print(text)
            if HOOK and requests.post(HOOK, json={"content": text[:1900]}, timeout=10).status_code >= 300:
                print("discord refused the post, trying again")
            else:
                break
        time.sleep(60)
    else:
        print("no targets in time, nothing posted")
        return
    for w in lists():
        if str(w.get("name", "")).startswith("tppost-") and not w["name"].startswith(f"tppost-{day}"):
            requests.delete(f"{TRADE}/v2/watchlists/{w['id']}", headers=H, timeout=10)
    requests.post(f"{TRADE}/v2/watchlists", headers=H, timeout=10, json={"name": mark, "symbols": []})


if __name__ == "__main__":
    main()
