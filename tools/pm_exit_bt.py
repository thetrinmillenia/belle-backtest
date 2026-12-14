"""Afternoon exit test (Titi, Dec 14): SPX trades entered at or after 13:30 ET. Does selling the runner at a 30 min mark
(15:00 / 15:30) beat the current exit (breakeven after +100% until +200%)? The 30 min marks often turn the move.
Real 1m option bars (Alpaca), the actual contract Penny bought, entry = the fill price. Stops fill at their level.
All versions keep the same hold: first EOD alert 30 min, others 15 min (5 min from 15:00), only -70% stop inside it,
then -50% stop. Not coded in the bots: test only."""
import csv, datetime as dt, os, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); UTC = dt.timezone.utc
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"], "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"]}
D = "https://data.alpaca.markets"

ents = []
for r in csv.DictReader(open("results/peaks.csv")):
    if r["source"] == "penny" and r["contract"].startswith("SPXW") and r["time_et"] >= "13:30":
        ents.append((r["date"], r["time_et"], r["side"], r["contract"], float(r["entry"])))
first = {}
for d, t, *_ in sorted(ents):
    first.setdefault(d, t)

def mins(ts):
    x = dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(ET)
    return x.hour * 60 + x.minute

def bars_for(sym, d, t):
    day = dt.date.fromisoformat(d); hh, mm = map(int, t.split(":"))
    s = dt.datetime.combine(day, dt.time(hh, mm), ET).astimezone(UTC)
    e = dt.datetime.combine(day, dt.time(16, 0), ET).astimezone(UTC)
    out, tok = [], None
    while True:
        p = {"symbols": sym, "timeframe": "1Min", "start": s.isoformat(), "end": e.isoformat(), "limit": 10000}
        if tok: p["page_token"] = tok
        j = requests.get(f"{D}/v1beta1/options/bars", headers=H, params=p, timeout=30).json()
        out += (j.get("bars") or {}).get(sym, [])
        tok = j.get("next_page_token")
        if not tok: return out

def sim(bb, e, m0, hold, mode):
    """mode: now = BE after +100%, sell +200%, else 15:59
       m1530 = same risk, but sell at 15:30 if still in
       mark = once +100% seen, sell at the next :00/:30 mark (BE stop kept until then)
       mark_nobe = once +100%, sell at the next :00/:30 mark, -50% stop only (no BE)
       titi = no BE, -50% stop after the hold, sell at 15:30"""
    peak, stop = e, None
    for b in bb:
        m = mins(b["t"])
        if m >= 959: return b["o"], "15:59"
        if mode in ("m1530", "titi") and m >= 930 and m0 < 930: return b["o"], "15:30"
        if mode in ("mark", "mark_nobe") and peak >= 2 * e and m % 30 == 0 and m > m0: return b["o"], f"{m//60}:{m%60:02d}"
        inhold = m - m0 < hold and peak < 2 * e
        st = e * 0.30 if inhold else e * 0.50
        if peak >= 2 * e and mode not in ("mark_nobe", "titi"): st = max(st, e)
        if b["l"] <= st: return st, "stop"
        if mode in ("now", "m1530") and b["h"] >= 3 * e: return 3 * e, "+200%"
        peak = max(peak, b["h"])
    return (bb[-1]["c"] if bb else e), "end"

MODES = ["now", "m1530", "mark", "mark_nobe", "titi"]
tot = {k: 0.0 for k in MODES}; wins = {k: 0 for k in MODES}; best_tot = 0.0
rows = []
for d, t, side, sym, e in sorted(ents):
    bb = bars_for(sym, d, t)
    if not bb: continue
    m0 = int(t[:2]) * 60 + int(t[3:])
    hold = 30 if t == first[d] else (15 if m0 < 900 else 5)
    pk = max(b["h"] for b in bb); best_tot += (pk - e) * 100
    cells = []
    for k in MODES:
        x, why = sim(bb, e, m0, hold, k)
        pl = (x - e) * 100; tot[k] += pl; wins[k] += pl > 0
        cells.append(f"{pl:+.0f} ({why})")
    rows.append(f"| {d} {t} | {side} {sym[-9:]} | {e:.2f} | {(pk/e-1)*100:+.0f}% | " + " | ".join(cells) + " |")

n = len(rows)
L = ["# Afternoon exit test: SPX entries 13:30 or later", "",
     f"{n} SPX trades (1 contract each). P/L in dollars. Same hold for all (first EOD 30 min, -70% only).", "",
     "| Exit | Total P/L | Winners |", "|---|---|---|"]
names = {"now": "Now: BE after +100%, sell +200%, else 15:59", "m1530": "Now + sell at 15:30",
         "mark": "After +100%, sell at next :00/:30 mark (BE kept)", "mark_nobe": "After +100%, sell at next :00/:30 mark (no BE)",
         "titi": "No BE, -50% stop, sell at 15:30"}
for k in MODES:
    L.append(f"| {names[k]} | {tot[k]:+,.0f} | {wins[k]}/{n} |")
L += ["", f"Best possible (sell at the peak every time): {best_tot:+,.0f}", "",
      "| Entry | Contract | Fill | Peak | " + " | ".join(MODES) + " |", "|---" * (4 + len(MODES)) + "|"] + rows
open("results/pm_exit_bt.md", "w").write("\n".join(L) + "\n")
print("\n".join(L[:12]))
