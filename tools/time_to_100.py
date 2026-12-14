"""Time to +100% (Titi, Dec 14): after the entry, how many minutes until the contract first trades at +100%?
And if it has not hit +100% by minute M, how often does it still get there (by 15:59)? All Penny trades in peaks.csv,
real 1m option bars (Alpaca). Split morning (before 13:30) and EOD (13:30+), SPX and SPY."""
import csv, datetime as dt, os, requests, statistics as st
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); UTC = dt.timezone.utc
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"], "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"]}
D = "https://data.alpaca.markets"
def bars(sym, t0, t1):
    out, tok = [], None
    while True:
        p = {"symbols": sym, "timeframe": "1Min", "start": t0.astimezone(UTC).isoformat(), "end": t1.astimezone(UTC).isoformat(), "limit": 10000}
        if tok: p["page_token"] = tok
        j = requests.get(f"{D}/v1beta1/options/bars", headers=H, params=p, timeout=30).json()
        out += (j.get("bars") or {}).get(sym, [])
        tok = j.get("next_page_token")
        if not tok: return out
R = []
for r in csv.DictReader(open("results/peaks.csv")):
    if r["source"] != "penny": continue
    day = dt.date.fromisoformat(r["date"]); hh, mm = map(int, r["time_et"].split(":"))
    t0 = dt.datetime.combine(day, dt.time(hh, mm), ET) + dt.timedelta(minutes=1)
    bb = bars(r["contract"], t0, dt.datetime.combine(day, dt.time(15, 59), ET))
    if not bb: continue
    e = float(r["entry"]); hit = None
    for b in bb:
        if b["h"] >= 2 * e:
            t = dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(ET)
            hit = (t - t0).total_seconds() / 60 + 1; break
    R.append({"pm": hh * 60 + mm >= 810, "spx": r["contract"].startswith("SPXW"), "hit": hit,
              "left": (dt.datetime.combine(day, dt.time(15, 59), ET) - t0).total_seconds() / 60})
def block(name, g):
    hits = [x["hit"] for x in g if x["hit"] is not None]
    L = [f"### {name}: {len(g)} trades, {len(hits)} reached +100% ({100*len(hits)/max(1,len(g)):.0f}%)", ""]
    if hits:
        q = sorted(hits)
        L.append(f"Minutes to +100% (winners): median {st.median(q):.0f}, fastest 25% by {q[len(q)//4]:.0f}, 75% by {q[3*len(q)//4]:.0f}, 90% by {q[int(len(q)*0.9)]:.0f}")
    L += ["", "| Not at +100% yet after | Trades still open | Later hit +100% | Chance |", "|---|---|---|---|"]
    for M in (5, 10, 15, 20, 30, 45, 60, 90, 120):
        alive = [x for x in g if (x["hit"] is None or x["hit"] > M) and x["left"] > M]
        later = [x for x in alive if x["hit"] is not None]
        if alive: L.append(f"| {M} min | {len(alive)} | {len(later)} | {100*len(later)/len(alive):.0f}% |")
    return L + [""]
L = ["# Time to +100% after the entry", ""]
L += block("All", R)
L += block("Morning (before 13:30) SPX", [x for x in R if not x["pm"] and x["spx"]])
L += block("Morning SPY", [x for x in R if not x["pm"] and not x["spx"]])
L += block("EOD (13:30+) SPX", [x for x in R if x["pm"] and x["spx"]])
L += block("EOD SPY", [x for x in R if x["pm"] and not x["spx"]])
open("results/time_to_100.md", "w").write("\n".join(L) + "\n"); print("\n".join(L))
