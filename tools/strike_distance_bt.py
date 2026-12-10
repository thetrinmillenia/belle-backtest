"""Strike distance test (Titi, Dec 10): for every SPX alert Penny took, what if the strike were N SPX points out of the
money? Same entry minute, same side. Uses real 1m option bars (Alpaca). Max profit = the best price after the entry
(by 15:59 ET). Distances 0 to 140, plus Belle's actual pick. Titi's idea: 60 to 80 points out, never over 100."""
import csv, datetime as dt, os, requests, statistics as st
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); UTC = dt.timezone.utc
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"], "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"]}
D = "https://data.alpaca.markets"
DIST = [0, 20, 30, 40, 50, 60, 70, 80, 100, 120, 140]
y = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/%5EGSPC", params={"interval": "1d", "range": "6mo"},
                 headers={"User-Agent": "Mozilla/5.0"}, timeout=30).json()["chart"]["result"][0]
gspc = {dt.datetime.fromtimestamp(t, ET).date(): c for t, c in zip(y["timestamp"], y["indicators"]["quote"][0]["close"]) if c}
spyd = {dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(ET).date(): b["c"] for b in
        requests.get(f"{D}/v2/stocks/SPY/bars", headers=H, params={"timeframe": "1Day", "start": "2026-09-01", "feed": "sip", "limit": 1000}, timeout=30).json()["bars"]}
def ratio(day):
    prev = [d for d in sorted(gspc) if d < day and d in spyd]
    return gspc[prev[-1]] / spyd[prev[-1]] if prev else 10.0
ents = {}
for r in csv.DictReader(open("results/peaks.csv")):
    if r["source"] == "penny" and r["contract"].startswith("SPXW"):
        ents[(r["date"], r["time_et"], r["side"])] = int(r["contract"][-8:]) / 1000
extra = os.environ.get("EXTRA", "")   # e.g. 2026-12-10 10:45 PUTS
for e in filter(None, extra.split(";")):
    d, t, s = e.split(); ents[(d, t, s)] = None
res = {k: [] for k in DIST + ["belle"]}
lines = []
for (d, t, side), belleK in sorted(ents.items()):
    day = dt.date.fromisoformat(d); hh, mm = map(int, t.split(":"))
    t0 = dt.datetime.combine(day, dt.time(hh, mm), ET)
    sb = requests.get(f"{D}/v2/stocks/SPY/bars", headers=H, timeout=20, params={"timeframe": "1Min", "start": t0.astimezone(UTC).isoformat(),
                      "limit": 1, "feed": "iex"}).json().get("bars") or []
    if not sb: continue
    spx = sb[0]["c"] * ratio(day); dirn = -1 if side == "PUTS" else 1; cp = "P" if dirn == -1 else "C"
    strikes = {n: int(round((spx + dirn * n) / 5) * 5) for n in DIST}
    if belleK: strikes["belle"] = int(belleK)
    syms = {k: f"SPXW{day:%y%m%d}{cp}{int(v * 1000):08d}" for k, v in strikes.items()}
    end = dt.datetime.combine(day, dt.time(15, 59), ET)
    bars, tok = {}, None
    while True:
        p = {"symbols": ",".join(sorted(set(syms.values()))), "timeframe": "1Min", "start": t0.astimezone(UTC).isoformat(),
             "end": end.astimezone(UTC).isoformat(), "limit": 10000}
        if tok: p["page_token"] = tok
        j = requests.get(f"{D}/v1beta1/options/bars", headers=H, params=p, timeout=30).json()
        if "bars" not in j: print(d, t, j); break
        for s, bb in (j.get("bars") or {}).items(): bars.setdefault(s, []).extend(bb)
        tok = j.get("next_page_token")
        if not tok: break
    row = []
    for k, s in syms.items():
        bb = bars.get(s) or []
        if not bb: row.append("-"); continue
        ent = bb[0]["c"]; peak = max(b["h"] for b in bb[1:] or bb)
        if ent <= 0: row.append("-"); continue
        pct = (peak / ent - 1) * 100; res[k].append((ent, pct))
        row.append(f"${ent:.2f}->{pct:+.0f}%")
    lines.append(f"| {d} {t} {side} | SPX {spx:.0f} | " + " | ".join(row) + " |")
def summ(k):
    v = res[k]
    if not v: return f"| {k} | 0 | | | | |"
    c = [a for a, b in v]; p = [b for a, b in v]
    return f"| {k} | {len(v)} | ${st.median(c):.2f} | {st.median(p):+.0f}% | {sum(x >= 100 for x in p) * 100 // len(p)}% | {sum(x >= 300 for x in p) * 100 // len(p)}% |"
txt = ("# Strike distance test (SPX alerts Penny took, real 1m option bars)\n\nMax profit = best price after the entry, by 15:59 ET.\n\n"
       "| points out | trades | median cost | median max profit | reached +100% | reached +300% |\n|---|---|---|---|---|---|\n"
       + "\n".join(summ(k) for k in DIST + ["belle"]) +
       "\n\n## Each trade (cost -> max profit)\n\n| alert | SPX | " + " | ".join(f"{k}" for k in DIST + ["belle"]) + " |\n|" + "---|" * (len(DIST) + 3) + "\n" + "\n".join(lines))
os.makedirs("results", exist_ok=True); open("results/strike_distance_bt.md", "w").write(txt); print(txt[:2500])
