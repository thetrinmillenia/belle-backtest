"""Titi, Dec 16: analyse the weeks, wins and losses, exits that keep the most. Real 1m option prices of every contract bought. No orders."""
import csv, os, time, collections, statistics as S, datetime as dt, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York")
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
f = lambda x: float(x) if x not in ("", None) else None
mm = lambda t: int(t[:2]) * 60 + int(t[3:5])
R = [r for r in csv.DictReader(open("results/peaks.csv")) if int(r["qty"] or 0) and r["entry"] and r["peak"]]
by = collections.defaultdict(set)
for r in R: by[r["date"]].add(r["contract"])
BARS = {}
for d, cs in sorted(by.items()):
    day = dt.date.fromisoformat(d); p = {"symbols": ",".join(cs), "timeframe": "1Min", "start": dt.datetime.combine(day, dt.time(9, 30), ET).isoformat(), "end": dt.datetime.combine(day, dt.time(16, 0), ET).isoformat(), "limit": 10000}
    while True:
        for i in range(6):
            x = requests.get("https://data.alpaca.markets/v1beta1/options/bars", headers=H, params=p, timeout=60)
            if x.status_code == 200: break
            time.sleep(6)
        if x.status_code != 200: print(d, x.text[:80]); break
        j = x.json()
        for s, b in (j.get("bars") or {}).items():
            for y in b:
                t = dt.datetime.fromisoformat(y["t"].replace("Z", "+00:00")).astimezone(ET)
                BARS.setdefault((d, s), {})[t.hour * 60 + t.minute] = (y["o"], y["h"], y["l"], y["c"])
        if not j.get("next_page_token"): break
        p["page_token"] = j["next_page_token"]
T = []
for r in R:
    B = BARS.get((r["date"], r["contract"]))
    if not B: continue
    t = mm(r["time_et"]); P = [(m, *[v / float(r["entry"]) for v in B[m]]) for m in sorted(B) if t < m < 960]
    if not P: continue
    x = f(r["sold"]) if f(r["sold"]) is not None else f(r["close_1559"]) or 0
    T.append(dict(d=r["date"], t=t, root=r["contract"][:3], side=r["side"], P=P, act=x / float(r["entry"]) - 1, cost=float(r["entry"]) * int(r["qty"]) * 100))
print("trades", len(T), T[0]["d"], T[-1]["d"])

def go(x, tiers):
    """tiers: [(best multiple from which it applies, pullback in multiples of the entry)]. 1,000%+: 100 back, under 1,000, or 3,000."""
    P, best = x["P"], 1
    for i, (m, o, h, l, c) in enumerate(P):
        nxt = (P[i + 1][1] if i + 1 < len(P) else c) * .97 - 1
        if h >= 31: return 30
        best = max(best, h)
        if m - x["t"] < 5: continue
        if best >= 11 and (c < 11 or c <= best - 1): return nxt
        b = None
        for a, q in tiers:
            if best >= a: b = q
        if b and c <= best - b: return nxt
    return P[-1][4] * .97 - 1
PL = {"live now: 100 back from +150": [(2.5, 1)]}
for a in (4, 5, 6):
    for q in (1.5, 2, 2.5, 3, 4): PL[f"100 back, then {int(q*100)} back from +{(a-1)*100}"] = [(2.5, 1), (a, q)]
PL["100 back from +150, 200 from +300, 300 from +500"] = [(2.5, 1), (4, 2), (6, 3)]
PL["100 back from +150, 150 from +300, 300 from +500"] = [(2.5, 1), (4, 1.5), (6, 3)]
PL["150 from +200, 200 from +300, 300 from +500"] = [(3, 1.5), (4, 2), (6, 3)]
PL["100 back from +300"] = [(4, 1)]; PL["100 from +300, 300 from +500"] = [(4, 1), (6, 3)]; PL["200 from +300, 300 from +500"] = [(4, 2), (6, 3)]
days = sorted({x["d"] for x in T}); cut = days[len(days) // 2]
for n, q in (("SPX ALL but 13:30-13:59", lambda x: not 810 <= x["t"] < 840), ("SPX MORNING", lambda x: x["t"] < 750), ("SPX 14:00 on", lambda x: x["t"] >= 840)):
    g = [x for x in T if x["root"] == "SPX" and q(x)]; O = []; K = sum(max(b[2] for b in x["P"]) >= 11 for x in g)
    for k, t in PL.items():
        v = [go(x, t) for x in g]; h = [[y for y, x in zip(v, g) if (x["d"] < cut) == z] for z in (True, False)]
        O.append((S.mean(v), k, S.mean(h[0]), S.mean(h[1]), sum(y > 0 for y in v) / len(v), S.mean(sorted(v)[:-3]), sum(y >= 8.5 for y in v), sum(max(b[2] for b in x["P"]) >= 2.5 and y < 0 for y, x in zip(v, g))))
    print(f"\n== {n} n={len(g)}, {K} reached +1000 (avg | 1st half | since {cut} | win | w/o best 3 | sold near or over 1000 | was +150 and lost)")
    for o in sorted(O, reverse=True): print(f"{o[0]*100:+5.0f}% | {o[2]*100:+5.0f}% | {o[3]*100:+5.0f}% | {o[4]*100:3.0f}% | {o[5]*100:+5.0f}% | {o[6]} | {o[7]}  {o[1]}")
