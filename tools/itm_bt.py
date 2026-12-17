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
    T.append(dict(k=int(r["contract"][-8:])/1000, cp=r["contract"][-9], d=r["date"], t=t, root=r["contract"][:3], side=r["side"], P=P, act=x / float(r["entry"]) - 1, cost=float(r["entry"]) * int(r["qty"]) * 100))
print("trades", len(T), T[0]["d"], T[-1]["d"])

import glob
X = {}
for p in glob.glob("data/archive/SPX_*_1m.csv"):
    d = os.path.basename(p)[4:14]
    for r in csv.DictReader(open(p)):
        t = r["Datetime"]; X.setdefault(d, {})[int(t[11:13]) * 60 + int(t[14:16])] = float(r["close"])
T = [x for x in T if x["root"] == "SPX" and not 810 <= x["t"] < 840]
print("SPX trades", len(T), "with SPX prices", sum(x["d"] in X for x in T))
def itm(x, m, by=0):
    u = X.get(x["d"], {}); p = u.get(m) or u.get(m - 1)
    return p is not None and (p - x["k"]) * (1 if x["cp"] == "C" else -1) > by
def go(x, room=None, by=0, floor=None, kb=1, kfloor=True, cap=31, base500=3, stick=False):
    """live rule: 100 back from +150, 300 back from +500, 1,000%+: kb back, under 1,000 (kfloor), or cap. room: pullback once ITM; floor: the lowest price it may wait for."""
    P, best, was = x["P"], 1, False
    for i, (m, o, h, l, c) in enumerate(P):
        nxt = (P[i + 1][1] if i + 1 < len(P) else c) * .97 - 1
        if cap and h >= cap: return cap - 1
        best = max(best, h); now_ = itm(x, m, by); was = was or now_
        if m - x["t"] < 5: continue
        if best >= 11:
            if (kfloor and c < 11) or c <= best - kb: return nxt
            continue
        if best < 2.5: continue
        lv = best - (base500 if best >= 6 else 1)
        if room and (was if stick else now_): lv = min(lv, best - room); lv = max(lv, floor) if floor else lv
        if c <= lv: return nxt
    return P[-1][4] * .97 - 1
PL = {"LIVE NOW": {}}
for q in (1.5, 2, 3, 99):
    for f_ in (1, 1.5):
        PL[f"ITM: {'hold' if q == 99 else int(q*100)} back, never under +{int((f_-1)*100)}"] = dict(room=q, floor=f_)
PL["ITM by 5+: 300 back, never under +50"] = dict(room=3, floor=1.5, by=5); PL["ITM by 10+: 300 back, never under +50"] = dict(room=3, floor=1.5, by=10); PL["ITM by 10+: hold, never under +0"] = dict(room=99, floor=1, by=10)
K = {"1000+: 100 back or under 1000 (LIVE NOW)": {}}
for kb in (1, 1.5, 2, 3, 4, 5): 
    K[f"1000+: {int(kb*100)} back, may go under 1000"] = dict(kb=kb, kfloor=False)
    if kb > 1: K[f"1000+: {int(kb*100)} back or under 1000"] = dict(kb=kb)
K["1000+: 300 back, no 3000 top"] = dict(kb=3, kfloor=False, cap=None); K["1000+: 200 back, no 3000 top"] = dict(kb=2, kfloor=False, cap=None); K["1000+: hold to 15:59"] = dict(kb=99, kfloor=False, cap=None); K["1000+: sell right at 1000"] = dict(cap=11)
days = sorted({x["d"] for x in T}); cut = days[len(days) // 2]
def table(n, g, PL):
    O = []
    for k, a in PL.items():
        v = [go(x, **a) for x in g]; h = [[y for y, x in zip(v, g) if (x["d"] < cut) == z] or [0] for z in (True, False)]
        O.append((S.mean(v), k, S.mean(h[0]), S.mean(h[1]), sum(y > 0 for y in v) / len(v), S.mean(sorted(v)[:-3]), sum(y >= 8.5 for y in v), min(v), max(v)))
    print(f"\n== {n} n={len(g)} (avg | 1st half | since {cut} | win | w/o best 3 | sold near or over 1000 | worst | best)")
    for o in sorted(O, reverse=True): print(f"{o[0]*100:+6.1f}% | {o[2]*100:+5.0f}% | {o[3]*100:+5.0f}% | {o[4]*100:3.0f}% | {o[5]*100:+5.0f}% | {o[6]} | {o[7]*100:+5.0f} | {o[8]*100:+5.0f}  {o[1]}")
G = [x for x in T if x["d"] in X]
table("ITM ROOM, all SPX", G, PL); table("ITM ROOM, morning", [x for x in G if x["t"] < 750], PL); table("ITM ROOM, 14:00 on", [x for x in G if x["t"] >= 840], PL)
g = [x for x in G if any(b[2] >= 2.5 and itm(x, b[0]) for b in x["P"])]; table("ITM ROOM, only trades up 150%+ while ITM", g, PL)
table("ABOVE 1000, all SPX", T, K); table("ABOVE 1000, only the ones live rule lets reach 1000", [x for x in T if go(x, cap=11) >= 9.99], K)
n = [x for x in G if max(b[2] for b in x["P"]) >= 11]; print("\nreached 1000:", len(n), "ITM when they first crossed +1000:", sum(itm(x, next(b[0] for b in x["P"] if b[2] >= 11)) for x in n), "| first crossed +500 ITM:", sum(itm(x, next(b[0] for b in x["P"] if b[2] >= 6)) for x in n), "| +150 ITM:", sum(itm(x, next(b[0] for b in x["P"] if b[2] >= 2.5)) for x in n))
