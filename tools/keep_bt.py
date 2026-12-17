"""Titi, Dec 17: keep the morning trades longer, and use the morning contract again later instead of going further out. Real 1m option prices. No orders."""
src = open("tools/tier_bt.py").read().split("\nT = []")[0]
exec(src)
def spy(a, b):
    out, tok = collections.defaultdict(dict), None
    while True:
        p = dict(timeframe="1Min", feed="sip", start=a.isoformat(), end=b.isoformat(), limit=10000)
        if tok: p["page_token"] = tok
        for i in range(30):
            r = requests.get("https://data.alpaca.markets/v2/stocks/SPY/bars", headers=H, params=p, timeout=60)
            if r.status_code == 200: break
            time.sleep(6)
        r.raise_for_status(); j = r.json()
        for y in j.get("bars") or []:
            t = dt.datetime.fromisoformat(y["t"].replace("Z", "+00:00")).astimezone(ET); m = t.hour * 60 + t.minute
            if 570 <= m < 960: out[t.date().isoformat()][m] = (y["h"], y["l"], y["c"])
        tok = j.get("next_page_token")
        if not tok: return out
DS = sorted(by); M = spy(dt.datetime.combine(dt.date.fromisoformat(DS[0]), dt.time(9, 30), ET), dt.datetime.combine(dt.date.fromisoformat(DS[-1]), dt.time(16, 0), ET))
def path(d, c, t, e): return [(m, *[v / e for v in BARS[d, c][m]]) for m in sorted(BARS.get((d, c), {})) if t < m < 960]
X = []
for r in R:
    t, e = mm(r["time_et"]), float(r["entry"]); P = path(r["date"], r["contract"], t, e)
    if P: X.append(dict(d=r["date"], t=t, c=r["contract"], root=r["contract"][:3], s=1 if r["side"].startswith("C") else -1, e=e, P=P))
days = sorted({x["d"] for x in X}); print("trades", len(X), days[0], days[-1])
def broke(x):
    """first minute SPY takes out the low (calls) / high (puts) of the day that stood at the entry"""
    B = M[x["d"]]; pre = [B[m] for m in B if m <= x["t"]]
    if not pre: return None
    lv = min(b[1] for b in pre) if x["s"] > 0 else max(b[0] for b in pre)
    for m in sorted(B):
        if m > x["t"] and ((B[m][2] < lv) if x["s"] > 0 else (B[m][2] > lv)): return m
def go(x, steps=None, lod=False, from_m=0, P=None):
    P = P or x["P"]; best = 1; k = broke(x) if lod else None
    for i, (m, o, h, l, c) in enumerate(P):
        nxt = (P[i + 1][1] if i + 1 < len(P) else c) * .97 - 1
        if h >= 31: return 30
        best = max(best, h)
        if m - x["t"] < 5: continue
        if k and m >= k: return nxt
        if best >= 11 and (c < 11 or c <= best - 1): return nxt
        b = next((p for q, p in (steps or []) if best >= q), None)
        if b and c <= best - b: return nxt
    return P[-1][4] * .97 - 1
def show(n, g, V):
    if len(g) < 6: print(f"\n== {n} n={len(g)} too few"); return
    ds = sorted({x["d"] for x in g}); cut = ds[len(ds) // 2]
    print(f"\n== {n} n={len(g)} on {len(ds)} days (avg | 1st half | since {cut} | win | w/o best 3 | reached 1,000%)")
    for k, fn in V:
        v = [fn(x) for x in g]; h = [[a for a, x in zip(v, g) if (x["d"] < cut) == z] or [0] for z in (True, False)]
        print(f"{S.mean(v)*100:+5.0f}% | {S.mean(h[0])*100:+5.0f}% | {S.mean(h[1])*100:+5.0f}% | {sum(a>0 for a in v)/len(v)*100:3.0f}% | {S.mean(sorted(v)[:-3])*100:+5.0f}% | {sum(a>=9 for a in v)}  {k}")
L = [(6, 3), (2.5, 1)]
V = [("100% drop (live)", lambda x: go(x, L)), ("150% drop", lambda x: go(x, [(6, 3), (2.5, 1.5)])), ("200% drop from +200%", lambda x: go(x, [(6, 3), (3, 2)])), ("300% drop from +500% only", lambda x: go(x, [(6, 3)])),
     ("hold to 15:59", lambda x: go(x)), ("hold, out only if the LOD/HOD breaks", lambda x: go(x, None, True)), ("150% drop + out if the LOD/HOD breaks", lambda x: go(x, [(6, 3), (2.5, 1.5)], True)), ("100% drop + out if the LOD/HOD breaks", lambda x: go(x, L, True))]
for root in ("SPX", "SPY"):
    for n, a, b in (("bought before 11:00", 0, 660), ("11:00 to 13:29", 660, 810), ("13:30 on", 810, 960)):
        show(f"{root} {n}", [x for x in X if x["root"] == root and a <= x["t"] < b], V)
print("\n######## the morning contract again, later in the day (same side, SPX)")
Q = []
for x in X:
    if x["root"] != "SPX" or x["t"] < 720: continue
    ys = [y for y in X if y["d"] == x["d"] and y["root"] == "SPX" and y["s"] == x["s"] and y["t"] < 690]
    if not ys: continue
    y = min(ys, key=lambda q: q["t"]); B = BARS[y["d"], y["c"]]; nx = [m for m in sorted(B) if m > x["t"]]
    if not nx: continue
    e2 = B[nx[0]][0]
    if e2 <= 0: continue
    k1, k2 = int(x["c"][-8:]) / 1000, int(y["c"][-8:]) / 1000
    Q.append(dict(x, e2=e2, P2=path(x["d"], y["c"], x["t"], e2), far=(k1 - k2) * x["s"]))
print(len(Q), "later trades with a same side morning contract |", sum(q["far"] > 0 for q in Q), "went further out,", sum(q["far"] == 0 for q in Q), "same strike,", sum(q["far"] < 0 for q in Q), "closer")
def cmp(n, g):
    if len(g) < 4: print(n, len(g), "too few"); return
    for k, st in (("live exit", L), ("held to 15:59", None)):
        a, b = [go(q, st) for q in g], [go(q, st, P=q["P2"]) for q in g]
        print(f"{n} n={len(g)} on {len({q['d'] for q in g})} days, {k}: contract we bought (avg ${S.mean(q['e'] for q in g)*100:.0f}) {S.mean(a)*100:+.0f}%, ${sum(v*q['e']*100 for v,q in zip(a,g)):+,.0f}, win {sum(v>0 for v in a)/len(a)*100:.0f}% | morning contract (avg ${S.mean(q['e2'] for q in g)*100:.0f}) {S.mean(b)*100:+.0f}%, ${sum(v*q['e2']*100 for v,q in zip(b,g)):+,.0f}, win {sum(v>0 for v in b)/len(b)*100:.0f}% | morning better {sum(p>o for o,p in zip(a,b))}")
F = [q for q in Q if q["far"] != 0]
cmp("different strike, any price", F); cmp("morning one $0.70 to $2.50", [q for q in F if .7 <= q["e2"] <= 2.5]); cmp("morning one $0.70 to $4", [q for q in F if .7 <= q["e2"] <= 4]); cmp("morning one over $2.50", [q for q in F if q["e2"] > 2.5]); cmp("morning one under $0.70", [q for q in F if q["e2"] < .7])
