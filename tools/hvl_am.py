"""HVL morning test (read only). For each SPY day in gex_log: did price trade at the HVL between 9:30 and 11:30 ET, when,
did it reach HVL before the day's other GEX walls (C1/P1), and what happened after the touch (bounce or break at +30 min)."""
import csv, datetime as dt, os, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York")
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
G = {}
for r in csv.DictReader(open("data/gex_snap.csv")):
    if r["sym"] == "SPY": G[r["day"]] = r
END = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=20)).strftime("%Y-%m-%dT%H:%M:%SZ")
bars, tok = [], None
while True:
    q = {"timeframe": "5Min", "feed": "sip", "start": "2026-12-09T00:00:00Z", "end": END, "limit": 10000}
    if tok: q["page_token"] = tok
    j = requests.get("https://data.alpaca.markets/v2/stocks/SPY/bars", headers=H, params=q, timeout=60).json()
    bars += j.get("bars") or []; tok = j.get("next_page_token")
    if not tok: break
B = {}
for b in bars:
    t = dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(ET); b["T"] = t
    if dt.time(9, 30) <= t.time() < dt.time(16): B.setdefault(t.date().isoformat(), []).append(b)
print("HV,day,open,hvl,open_vs_hvl,touch_time,first_level,after30,regime")
for d, g in sorted(G.items()):
    R = B.get(d)
    if not R: continue
    hvl = float(g["hvl"]); c1 = float(g["C1"]); p1 = float(g["P1"])
    def first(lv): return next((b["T"].strftime("%H:%M") for b in R if b["l"] <= lv <= b["h"]), "")
    th = first(hvl); tc = first(c1); tp = first(p1)
    order = sorted([(t, n) for t, n in ((th, "HVL"), (tc, "C1 " + g["C1"]), (tp, "P1 " + g["P1"])) if t])
    after = ""
    if th:
        i = next(k for k, b in enumerate(R) if b["T"].strftime("%H:%M") == th)
        if i + 6 < len(R):
            side = 1 if R[0]["o"] > hvl else -1   # came from above = test as support
            mv = (R[i + 6]["c"] - hvl) * side
            after = f"{'bounce' if mv > 0 else 'break'} {mv:+.2f}"
    print(",".join(["HV", d, f"{R[0]['o']:.2f}", f"{hvl:.2f}", f"{R[0]['o'] - hvl:+.2f}", th, order[0][1] if order else "", after, g["regime"]]))
