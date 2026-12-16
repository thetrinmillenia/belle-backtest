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
SL = 0.97   # sales at the market give back 3%
def sim(P, t0, tgts=None, clock=None, stop=None, arm=None, trail=None, hold=0):
    """tgts: list of multiples, one slice each (None = runner). clock: minute to sell. stop: multiple. arm/trail: once best >= arm, sell at trail x best."""
    left = list(tgts or [None]); n = len(left); got = 0; best = 1
    for m, o, h, l, c in P:
        if clock and m >= clock: return (got + len(left) * o * SL) / n - 1
        lv = 0
        if m - t0 >= hold:
            if stop: lv = stop
            if arm and best >= arm: lv = max(lv, best * trail)
        if lv and l <= lv: return (got + len(left) * min(o, lv) * SL) / n - 1
        for x in [x for x in left if x and h >= x]: got += x; left.remove(x)
        if not left: return got / n - 1
        best = max(best, h)
    return (got + len(left) * P[-1][4] * SL) / n - 1
PL = {"actual": None, "hold 15:59": {}}
for a in (1.5, 2, 2.5, 3, 4, 5, 6, 8, 11): PL[f"all out +{int((a-1)*100)}"] = dict(tgts=[a])
for a, b in ((1.5, 2), (2, 3), (2, 4), (2, 6), (3, 6), (1.5, 4)): PL[f"1/3 +{int((a-1)*100)}, 1/3 +{int((b-1)*100)}, run"] = dict(tgts=[a, b, None])
PL["1/3 +100, 1/3 +300, 1/3 +500"] = dict(tgts=[2, 4, 6]); PL["1/3 +50 1/3 +100 1/3 +500"] = dict(tgts=[1.5, 2, 6])
for c in (660, 690, 720, 780, 825, 840, 900, 930, 945, 950, 955): PL[f"clock {c//60}:{c%60:02d}"] = dict(clock=c)
for a in (2, 3, 4, 6):
    for tr in (.5, .6, .7, .8): PL[f"from +{(a-1)*100} trail {int(round((1-tr)*100))}%"] = dict(arm=a, trail=tr)
for st in (.3, .5): PL[f"stop -{int(round((1-st)*100))}% hold"] = dict(stop=st, hold=5); PL[f"stop -{int(round((1-st)*100))}% +300 trail 30%"] = dict(stop=st, hold=5, arm=4, trail=.7); PL[f"stop -{int(round((1-st)*100))}% all +400"] = dict(stop=st, hold=5, tgts=[5])
cut = sorted({x["d"] for x in T})[len({x["d"] for x in T}) // 2]
def table(n, g):
    print(f"\n== {n} n={len(g)}  (avg % per trade | 1st half | 2nd half | win% | without best 3 | $ total)"); O = []
    for k, a in PL.items():
        v = [x["act"] if a is None else sim(x["P"], x["t"], **{q: w for q, w in a.items() if not (q == "clock" and w <= x["t"])}) for x in g]
        h1 = [y for y, x in zip(v, g) if x["d"] < cut]; h2 = [y for y, x in zip(v, g) if x["d"] >= cut]
        O.append((S.mean(v), k, S.mean(h1) if h1 else 0, S.mean(h2) if h2 else 0, sum(y > 0 for y in v) / len(v), S.mean(sorted(v)[:-3]), sum(y * x["cost"] for y, x in zip(v, g))))
    O.sort(reverse=True)
    for i, o in enumerate(O):
        if i < 14 or o[1] in ("actual", "hold 15:59"): print(f"{o[0]*100:+5.0f}% | {o[2]*100:+5.0f}% | {o[3]*100:+5.0f}% | {o[4]*100:3.0f}% | {o[5]*100:+5.0f}% | {o[6]:+6.0f}  {o[1]}")
print("split at", cut)
for n, q in (("MORNING SPX", lambda x: x["t"] < 750 and x["root"] == "SPX"), ("MORNING SPY", lambda x: x["t"] < 750 and x["root"] == "SPY"), ("13:30-14:29", lambda x: 810 <= x["t"] < 870), ("14:30 on SPX", lambda x: x["t"] >= 870 and x["root"] == "SPX"), ("14:30 on SPY", lambda x: x["t"] >= 870 and x["root"] == "SPY")):
    table(n, [x for x in T if q(x)])
# what a trade looks like when it ends as a winner or a loser: best level reached by minute
print("\nMORNING: chance to reach +100% later, by where it was after N minutes")
for N in (5, 10, 15, 30, 60):
    for lo, hi, nm in ((0, .5, "down 50%+"), (.5, .8, "down 20-50"), (.8, 1.1, "flat"), (1.1, 1.5, "up 10-50"), (1.5, 99, "up 50%+")):
        g = []
        for x in T:
            if x["t"] >= 750: continue
            e = [b for b in x["P"] if b[0] <= x["t"] + N]
            if e and lo <= e[-1][4] < hi:
                rest = [b for b in x["P"] if b[0] > x["t"] + N]
                if rest: g.append((max(b[2] for b in rest), e[-1][4], x["P"][-1][4]))
        if g: print(f"after {N:2d} min {nm:11s} n={len(g):3d}  later hit +100%: {100*sum(a>=2 for a,_,_ in g)/len(g):3.0f}%  +300%: {100*sum(a>=4 for a,_,_ in g)/len(g):3.0f}%  close avg {100*(S.mean(c for _,_,c in g)-1):+4.0f}%")
# after a first touch of +X, how often it goes on to the next level before falling back to half of it
print("\nAfter first touching +X: goes on to next level before giving back half the price")
for am in (1, 0):
    for a, b in ((1.5, 2), (2, 3), (3, 4), (4, 6), (6, 8), (6, 11), (11, 16)):
        w = n = 0
        for x in T:
            if (x["t"] < 750) != bool(am): continue
            i = next((i for i, y in enumerate(x["P"]) if y[2] >= a), None)
            if i is None: continue
            n += 1
            for y in x["P"][i + 1:]:
                if y[3] <= a * .5: break
                if y[2] >= b: w += 1; break
        if n: print("AM" if am else "PM", f"+{int((a-1)*100)} -> +{int((b-1)*100)}: {w}/{n} = {100*w/n:.0f}%")
