"""Hold test (Titi, Dec 14): "we need to hold trades for at least 30 minutes". Every SPX trade Penny took, real 1m bars.
Inside the hold only the -70% emergency stop; after it -50% (afternoon -60%), breakeven after +100%, sell +200%, else 15:59."""
import csv, datetime as dt, os, requests
from zoneinfo import ZoneInfo
exec(open("tools/pm_exit_bt.py").read().split("\nents = []")[0])
src = open("tools/pm_exit_bt.py").read()
exec("def mins" + src.split("\ndef mins")[1].split("\ndef sim")[0])
def sim(bb, e, m0, hold, sl):
    peak = e
    for b in bb:
        m = mins(b["t"])
        if m >= 959: return b["o"]
        st = e * 0.30 if (m - m0 < hold and peak < 2 * e) else e * (1 - sl)
        if peak >= 2 * e: st = max(st, e)
        if b["l"] <= st: return st
        if b["h"] >= 3 * e: return 3 * e
        peak = max(peak, b["h"])
    return bb[-1]["c"] if bb else e
ents = [r for r in csv.DictReader(open("results/peaks.csv")) if r["source"] == "penny" and r["contract"].startswith("SPXW")]
first = {}
for r in sorted(ents, key=lambda r: (r["date"], r["time_et"])):
    if r["time_et"] >= "13:30": first.setdefault(r["date"], r["time_et"])
HOLDS = ["now", 30, 45, 60]
res = {p: {h: [] for h in HOLDS} for p in ("am", "pm")}
for r in ents:
    bb = bars_for(r["contract"], r["date"], r["time_et"])
    if not bb: continue
    hh, mm = map(int, r["time_et"].split(":")); m0 = hh * 60 + mm; e = float(r["entry"]); pm = m0 >= 810
    for h in HOLDS:
        hold = h if h != "now" else (30 if pm and r["time_et"] == first.get(r["date"]) else (15 if m0 < 900 else 5))
        if h != "now" and m0 >= 900: hold = min(hold, max(5, 959 - m0))
        res["pm" if pm else "am"][h].append((sim(bb, e, m0, hold, 0.40 if pm else 0.50) - e) * 100)
L = ["# Hold test: SPX trades, hold length (only -70% stop inside the hold)", "",
     "| Hold | Morning P/L | Morning won | Afternoon P/L | Afternoon won |", "|---|---|---|---|---|"]
for h in HOLDS:
    a, p = res["am"][h], res["pm"][h]
    nm = "Now (AM 15m, PM first 30m / 15m / 5m)" if h == "now" else f"{h} min, all trades"
    L.append(f"| {nm} | {sum(a):+,.0f} | {sum(x>0 for x in a)}/{len(a)} | {sum(p):+,.0f} | {sum(x>0 for x in p)}/{len(p)} |")
open("results/hold_bt.md", "w").write("\n".join(L) + "\n"); print("\n".join(L))
