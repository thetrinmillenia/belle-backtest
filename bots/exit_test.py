"""EXIT TEST (Titi, Dec 9 2026). Replays every contract Penny bought (results/peaks.csv) on 1-minute option bars
from the entry to 15:59 ET under different exit rules. No orders, no Discord. Writes results/exit_test.md.

Fills: a stop fills at the stop price (or the bar open if the bar opened under it); a take profit fills at its price.
Bad prints are ignored (same rule as Raven).
"""
import csv
import datetime as dt
import os
from collections import defaultdict
from zoneinfo import ZoneInfo

import requests

ET = ZoneInfo("America/New_York")
DATA = "https://data.alpaca.markets"
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}


def bt(b):
    return dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(ET)


def clean(b):
    lo_b, hi_b = min(b["o"], b["c"]), max(b["o"], b["c"])
    return (b["l"] if b["l"] >= lo_b * 0.5 else lo_b), (b["h"] if b["h"] <= hi_b * 2 else hi_b)


def get_bars(syms, day):
    out = {}
    t0, t1 = dt.datetime.combine(day, dt.time(9, 30), ET), dt.datetime.combine(day, dt.time(16, 0), ET)
    syms = sorted(set(syms))
    for i in range(0, len(syms), 50):
        token = None
        while True:
            p = {"symbols": ",".join(syms[i:i + 50]), "timeframe": "1Min", "start": t0.isoformat(), "end": t1.isoformat(), "limit": 10000}
            if token:
                p["page_token"] = token
            j = requests.get(f"{DATA}/v1beta1/options/bars", headers=H, timeout=30, params=p).json()
            for s, b in (j.get("bars") or {}).items():
                out.setdefault(s, []).extend(b)
            token = j.get("next_page_token")
            if not token:
                break
    return out


def sim(bars, e, stop0, be_at=None, trail=None, trail_from=None, tp=None, five_green=False):
    """stop0: starting stop as a fraction of entry (0.6 = -40%). be_at: move the stop to the entry once up this much (0.5 = +50%).
    trail: trail this fraction below the best (0.2 = 20%) once up trail_from. tp: take profit at this gain (1.0 = +100%).
    five_green: at tp, wait for the 5-minute candle to close green (rising) and sell at that close (sell into strength)."""
    stop, best, armed = e * stop0, e, False
    five_open = None
    for k, b in enumerate(bars):
        lo, hi = clean(b)
        o = b["o"]
        if lo <= stop:
            return min(o, stop) if o < stop else stop
        best = max(best, hi)
        if be_at is not None and best >= e * (1 + be_at):
            stop = max(stop, e)
        if trail is not None and best >= e * (1 + (trail_from or 0)):
            stop = max(stop, best * (1 - trail))
        if tp is not None and hi >= e * (1 + tp):
            if not five_green:
                return max(o, e * (1 + tp))
            armed = True
        m = bt(b).minute
        if m % 5 == 0:
            five_open = o
        if armed and m % 5 == 4 and five_open is not None and b["c"] > five_open:
            return b["c"]
    return bars[-1]["c"] if bars else e


RULES = [
    ("Hold to 15:59, no stop", dict(stop0=0.0)),
    ("Stop only (-40% AM / -50% EOD)", dict(stop0=None)),
    ("Break-even at +30%", dict(stop0=None, be_at=0.3)),
    ("Break-even at +50%", dict(stop0=None, be_at=0.5)),
    ("BE +30%, trail 30% from +50%", dict(stop0=None, be_at=0.3, trail=0.30, trail_from=0.5)),
    ("BE +50%, trail 30% from +100%", dict(stop0=None, be_at=0.5, trail=0.30, trail_from=1.0)),
    ("BE +50%, trail 20% from +100%", dict(stop0=None, be_at=0.5, trail=0.20, trail_from=1.0)),
    ("BE +50%, trail 40% from +100%", dict(stop0=None, be_at=0.5, trail=0.40, trail_from=1.0)),
    ("BE +50%, sell at +100%", dict(stop0=None, be_at=0.5, tp=1.0)),
    ("BE +50%, sell at +200%", dict(stop0=None, be_at=0.5, tp=2.0)),
    ("BE +50%, at +100% sell on green 5m close", dict(stop0=None, be_at=0.5, tp=1.0, five_green=True)),
    ("BE +50%, at +200% sell on green 5m close", dict(stop0=None, be_at=0.5, tp=2.0, five_green=True)),
]

if __name__ == "__main__":
    with open("results/peaks.csv") as fh:
        rows = [r for r in csv.DictReader(fh) if r["entry_no"] and r["qty"] not in ("", "0")]
    byday = defaultdict(list)
    for r in rows:
        byday[r["date"]].append(r)
    res = defaultdict(lambda: defaultdict(list))   # res[group][rule] = [(pct, dollars)]
    for day, rs in sorted(byday.items()):
        bars = get_bars([r["contract"] for r in rs], dt.date.fromisoformat(day))
        for r in rs:
            hh, mm = map(int, r["time_et"].split(":"))
            start = dt.datetime.combine(dt.date.fromisoformat(day), dt.time(hh, mm), ET) + dt.timedelta(minutes=1)
            b = [x for x in bars.get(r["contract"], []) if bt(x) >= start and bt(x).hour * 60 + bt(x).minute < 959]
            e, q = float(r["entry"]), float(r["qty"])
            if not b or e <= 0:
                continue
            eod = hh * 60 + mm >= 810
            if not eod and hh >= 12:
                continue   # lunch entries (12:00 to 13:29) are left out
            g = f"{'EOD' if eod else 'Morning'} {'SPX' if r['contract'].startswith('SPXW') else 'SPY'}"
            if r["sold"]:
                s = float(r["sold"])
                res[g]["What Penny did"].append(((s - e) / e, (s - e) * 100 * q))
            for name, kw in RULES:
                kw = dict(kw)
                if kw["stop0"] is None:
                    kw["stop0"] = 0.5 if eod else 0.6
                x = sim(b, e, **kw)
                res[g][name].append(((x - e) / e, (x - e) * 100 * q))
    out = ["# Exit test: every contract Penny bought, Oct 20 to the last close",
           "", "Same entries, different exits. Replayed on 1-minute option bars to 15:59 ET.",
           "Avg % = average gain per contract (fair across sizes). $ = with Penny's real contract counts.", ""]
    for g in ("Morning SPY", "Morning SPX", "EOD SPY", "EOD SPX"):
        if g not in res:
            continue
        n = len(res[g]["Hold to 15:59, no stop"])
        out += [f"## {g} ({n} contracts)", "", "| Exit rule | Avg % | Win rate | Total $ |", "|---|---|---|---|"]
        for name in ["What Penny did"] + [n_ for n_, _ in RULES]:
            v = res[g].get(name)
            if not v:
                continue
            out.append(f"| {name} | {100 * sum(p for p, _ in v) / len(v):+.0f}% | {100 * sum(p > 0 for p, _ in v) / len(v):.0f}% | {sum(d for _, d in v):+,.0f} |")
        out.append("")
    with open("results/exit_test.md", "w") as fh:
        fh.write("\n".join(out) + "\n")
    print("\n".join(out))
