"""Afternoon filter + wider stop test (Titi, Dec 14). SPX trades Penny took at 13:30+.
Filter: 5m SPY 14 EMA past the 50 in the trade's direction, and no entry at :20-:29 / :50-:59.
Stops after the hold: -50% (now), -60%, -70%, and a 30 min hold for every afternoon trade.
Exit as now: breakeven after +100%, sell +200%, else 15:59. Real 1m option bars. Test only, not coded."""
import csv, datetime as dt, os, requests
from zoneinfo import ZoneInfo
import importlib.util, sys
ET = ZoneInfo("America/New_York"); UTC = dt.timezone.utc
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"], "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"]}
D = "https://data.alpaca.markets"
sys.argv = ["x"]
def load(name):
    src = open(f"tools/{name}.py").read().split("\nents = []")[0] if name == "pm_exit_bt" else None
    return src
exec(open("tools/pm_exit_bt.py").read().split("\nents = []")[0])          # bars_for, mins
exec(open("tools/entry_quality_bt.py").read().split("\ncache, rows")[0])  # day_bars, ema

def sim(bb, e, m0, hold, sl):
    peak = e
    for b in bb:
        m = mins(b["t"])
        if m >= 959: return b["o"]
        inhold = m - m0 < hold and peak < 2 * e
        st = e * 0.30 if inhold else e * (1 - sl)
        if peak >= 2 * e: st = max(st, e)
        if b["l"] <= st: return st
        if b["h"] >= 3 * e: return 3 * e
        peak = max(peak, b["h"])
    return bb[-1]["c"] if bb else e

ents = [r for r in csv.DictReader(open("results/peaks.csv")) if r["source"] == "penny" and r["contract"].startswith("SPXW") and r["time_et"] >= "13:30"]
first = {}
for r in sorted(ents, key=lambda r: (r["date"], r["time_et"])): first.setdefault(r["date"], r["time_et"])
V = [("Now (-50% after hold)", 0.50, False), ("-60% after hold", 0.60, False), ("-70% after hold", 0.70, False),
     ("30 min hold for all, then -50%", 0.50, True), ("30 min hold for all, then -70%", 0.70, True)]
res = {"all": {v[0]: [] for v in V}, "pass": {v[0]: [] for v in V}, "fail": {v[0]: [] for v in V}}
cache, n = {}, {"pass": 0, "fail": 0}
for r in sorted(ents, key=lambda r: (r["date"], r["time_et"])):
    day = dt.date.fromisoformat(r["date"]); hh, mm = map(int, r["time_et"].split(":")); m0 = hh * 60 + mm
    if day not in cache: cache[day] = day_bars(day)
    sb = cache[day]; t0 = dt.datetime.combine(day, dt.time(hh, mm), ET)
    idx = [i for i, (t, b) in enumerate(sb) if t + dt.timedelta(minutes=5) <= t0]
    if len(idx) < 60: continue
    cl = [b["c"] for t, b in sb[: idx[-1] + 1]]; dirn = -1 if r["side"] == "PUTS" else 1
    ok = (ema(cl, 14)[-1] - ema(cl, 50)[-1]) * dirn > 0 and mm % 30 < 20
    bb = bars_for(r["contract"], r["date"], r["time_et"])
    if not bb: continue
    e = float(r["entry"]); grp = "pass" if ok else "fail"; n[grp] += 1
    for name, sl, h30 in V:
        hold = 30 if (h30 or r["time_et"] == first[r["date"]]) else (15 if m0 < 900 else 5)
        pl = (sim(bb, e, m0, hold, sl) - e) * 100
        res["all"][name].append(pl); res[grp][name].append(pl)
L = ["# Afternoon filter + wider stop test (SPX, 13:30+)", "",
     f"Pass the filter (14 past the 50 with the trade, not :20-:29/:50-:59): {n['pass']} trades. Filtered out: {n['fail']}.", "",
     "| Stop | All trades | Filter passes | Filtered out |", "|---|---|---|---|"]
for name, *_ in V:
    c = lambda g: f"{sum(res[g][name]):+,.0f} ({sum(x > 0 for x in res[g][name])}/{len(res[g][name])} won)"
    L.append(f"| {name} | {c('all')} | {c('pass')} | {c('fail')} |")
open("results/pm_filter_bt.md", "w").write("\n".join(L) + "\n"); print("\n".join(L))
