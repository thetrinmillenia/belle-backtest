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

G = []
for x in T:
    i = next((i for i, b in enumerate(x["P"]) if b[2] >= 11), None)
    if i is not None: G.append((x, x["P"][i:]))
print("reached +1000:", len(G), {r: sum(x["root"] == r for x, _ in G) for r in ("SPX", "SPY")})
for x, Z in G: print(x["d"], x["root"], x["side"], f"in {x['t']//60}:{x['t']%60:02d}", f"hit 1000 at {Z[0][0]//60}:{Z[0][0]%60:02d}", "peak %+.0f at %d:%02d" % ((max(b[2] for b in Z) - 1) * 100, *divmod(max(Z, key=lambda b: b[2])[0], 60)), "close %+.0f" % ((Z[-1][4] - 1) * 100), "sold %+.0f" % (x["act"] * 100))
def go(Z, drop=None, stall=None, cap=31, floor=False, red=False):
    best, bm = 0, Z[0][0]
    for i, (m, o, h, l, c) in enumerate(Z):
        nxt = (Z[i + 1][1] if i + 1 < len(Z) else c) * .97 - 1
        if h >= cap: return cap - 1
        if h > best: best, bm = h, m
        if drop and c <= best * drop: return nxt
        if floor and i and c < 11: return nxt
        if stall and m - bm >= stall: return nxt
        if red and i and c < o: return nxt
    return Z[-1][4] * .97 - 1
P = {"sell at 1000": None, "hold 15:59, cap 3000": {}}
for f in (False, True):
    for d in (.95, .9, .85, .8, .7, .6): P[f"{round((1-d)*100)}% off best{' or under 1000' if f else ''}"] = dict(drop=d, floor=f)
    for q in (1, 2, 3, 5, 10): P[f"no new high {q}m{' or under 1000' if f else ''}"] = dict(stall=q, floor=f)
P["first red minute"] = dict(red=True); P["only under 1000"] = dict(floor=True)
for nm, g in (("ALL", G), ("SPX", [z for z in G if z[0]["root"] == "SPX"]), ("in before 12:30", [z for z in G if z[0]["t"] < 750]), ("in 14:30 on", [z for z in G if z[0]["t"] >= 870])):
    if not g: continue
    print("\n==", nm, len(g))
    for a, k, w, md in sorted(((S.mean(v), k, min(v), S.median(v)) for k, p in P.items() for v in [[10 if p is None else go(Z, **p) for _, Z in g]]), reverse=True)[:12] + [(10, "sell at 1000", 10, 10)]: print(f"avg {a*100:+5.0f}%  median {md*100:+5.0f}%  worst {w*100:+5.0f}%  {k}")
