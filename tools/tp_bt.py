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

SL = 0.97
def sim(x, tp=None, spike=None, then=None, arm=None, drop=None, n=15, stall=None):
    """tp: limit sale at that multiple. spike=(up, min, gain): once up >= `up`, sell at the close of a minute that is `gain`x the price `min` minutes ago.
    then: ladder by time [(minutes since entry, multiple)]. arm/drop: the fast drop. stall=(lo, hi, minutes) no new high."""
    P, t0 = x["P"], x["t"]; best, bt, C = 1, t0, {}
    for i, (m, o, h, l, c) in enumerate(P):
        nxt = (P[i + 1][1] if i + 1 < len(P) else c) * SL - 1
        T_ = tp
        if then:
            for a, b in then:
                if m - t0 >= a: T_ = b
        if T_ and m - t0 >= 5 and h >= T_: return max(T_, o) - 1
        if h > best: best, bt = h, m
        C[m] = c
        if spike and c >= spike[0] and m - t0 >= 5:
            p = [C[k] for k in C if m - spike[1] <= k < m]
            if p and c >= spike[2] * min(p): return nxt
        if arm and best >= arm and m - bt <= n and c <= best * drop: return nxt
        if stall and stall[0] <= best < stall[1] and m - bt >= stall[2]: return nxt
    return P[-1][4] * SL - 1
PL = {"actual": None, "hold 15:59": {}, "fast drop (live now)": dict(arm=4, drop=.7), "fast drop + stall (live now, with trend)": dict(arm=4, drop=.7, stall=(2, 3, 10))}
for a in (20, 30, 50, 75, 100, 125, 150, 175, 200, 250, 300, 350, 400, 500, 600, 700, 800, 1000): PL[f"TP +{a}%"] = dict(tp=1 + a / 100)
for a in (2, 2.5, 3, 4):
    for q in (2, 3, 5):
        for g in (1.25, 1.4, 1.6, 2): PL[f"SPIKE up {round((a-1)*100)}%+, x{g} in {q}m"] = dict(spike=(a, q, g))
for L in ([(0, 4), (60, 3), (120, 2)], [(0, 4), (120, 3), (180, 2)], [(0, 3), (60, 4)], [(0, 4), (90, 6)], [(0, 4), (60, 2)]): PL["TP by time " + " ".join(f"{a}m:+{round((b-1)*100)}" for a, b in L)] = dict(then=L)
days = sorted({x["d"] for x in T}); cut = days[len(days) // 2]
for n, q in (("SPX MORNING", lambda x: x["t"] < 750), ("SPX 13:30-14:29", lambda x: 810 <= x["t"] < 870), ("SPX 14:30 on", lambda x: x["t"] >= 870), ("SPX 14:30-15:29", lambda x: 870 <= x["t"] < 930)):
    g = [x for x in T if x["root"] == "SPX" and q(x)]; O = []
    for k, a in PL.items():
        v = [x["act"] if a is None else sim(x, **a) for x in g]; h = [[y for y, x in zip(v, g) if (x["d"] < cut) == z] or [0] for z in (True, False)]
        O.append((S.mean(v), k, S.mean(h[0]), S.mean(h[1]), sum(y > 0 for y in v) / len(v), S.mean(sorted(v)[:-3]), sum(y * x["cost"] for y, x in zip(v, g))))
    print(f"\n== {n} n={len(g)} (avg | 1st half | since {cut} | win | w/o best 3 | $)")
    for i, o in enumerate(sorted(O, reverse=True)):
        if i < 8 or o[1].startswith(("TP", "actual", "hold", "fast")): print(f"{i+1:3d} {o[0]*100:+5.0f}% | {o[2]*100:+5.0f}% | {o[3]*100:+5.0f}% | {o[4]*100:3.0f}% | {o[5]*100:+5.0f}% | {o[6]:+6.0f}  {o[1]}")
