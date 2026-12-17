"""Titi, Dec 17: buy the morning SPX back and HOLD it. After Max sells, the same contract is bought on the first 5m tag of the 14 or 50 EMA that closes back. Real 1m prices. No orders."""
src = open("tools/keep_bt.py").read().split("\nL = [(6, 3)")[0].replace('from zoneinfo', 'from zoneinfo', 1)
src = src.replace('by = collections', 'by = collections')
exec(src)
EM = {}; e14 = e50 = None
for d in sorted(M):
    for m in sorted(M[d]):
        if (m + 1) % 5 == 0:
            c = M[d][m][2]; p14, p50 = e14, e50; e14 = c if e14 is None else e14 + (c - e14) * 2 / 15; e50 = c if e50 is None else e50 + (c - e50) * 2 / 51; b = [M[d][k] for k in range(m - 4, m + 1) if k in M[d]]
            EM[d, m + 1] = (max(x[0] for x in b), min(x[1] for x in b), c, e14, e50)
def ex(P, t, dr=None, room5=True, until=959, lod=None, floor=None):
    """(gain, minute sold)"""
    best = 1
    for i, (m, o, h, l, c) in enumerate(P):
        nx = (P[i + 1][1] if i + 1 < len(P) else c) * .97 - 1
        if h >= 31: return 30, m
        if m >= until: return o * .97 - 1, m
        best = max(best, h)
        if m - t < 5: continue
        if lod and m >= lod: return nx, m
        if best >= 11 and (c < 11 or c <= best - 1): return nx, m
        if dr and best >= 2.5 and c <= best - (3 if best >= 6 and room5 else dr): return nx, m
    return P[-1][4] * .97 - 1, P[-1][0]
G = []
seen = set()
for x in sorted(X, key=lambda q: (q["d"], q["t"])):
    if x["root"] != "SPX" or x["t"] >= 810: continue
    g, ts = ex(x["P"], x["t"], 1)
    if g <= 0 or ts >= 940: continue
    k = next((q for q in range(ts - ts % 5 + 5, 946, 5) if (x["d"], q) in EM and any((EM[x["d"], q][1] <= e <= EM[x["d"], q][2]) if x["s"] > 0 else (EM[x["d"], q][0] >= e >= EM[x["d"], q][2]) for e in EM[x["d"], q][3:])), None)
    B = BARS[x["d"], x["c"]]; nx = [m for m in sorted(B) if k and m >= k]
    if not nx or nx[0] > k + 5: continue
    e = B[nx[0]][0]; P = [(m, *[v / e for v in B[m]]) for m in nx if m < 960]
    if e <= 0 or not P: continue
    dup = (x["d"], x["c"], k) in seen; seen.add((x["d"], x["c"], k))
    if dup: continue
    lv = min(b[1] for m, b in M[x["d"]].items() if m <= x["t"]) if x["s"] > 0 else max(b[0] for m, b in M[x["d"]].items() if m <= x["t"])
    lod = next((m + 1 for m in sorted(M[x["d"]]) if m > k and ((M[x["d"]][m][2] < lv) if x["s"] > 0 else (M[x["d"]][m][2] > lv))), None)
    G.append(dict(d=x["d"], c=x["c"], t=x["t"], first=g, e1=x["e"], ts=ts, k=k, e=e, mx=max(p[2] for p in P), r={n: ex(P, k, **kw)[0] for n, kw in (("Max's rule now (100% drop)", dict(dr=1)), ("150% drop", dict(dr=1.5)), ("no sale until +500%, then 300% drop", dict(dr=99, room5=True)), ("hold to 15:59", {}), ("hold, out only if the LOD/HOD breaks", dict(lod=lod)))}))
print("START re-entries", len(G), "on", len({x["d"] for x in G}), "days; first trade kept avg", f"{S.mean(x['first'] for x in G)*100:+.0f}%", "re-entry paid avg $", round(S.mean(x["e"] for x in G) * 100))
def show(n, g):
    if len(g) < 6: print(n, len(g)); return
    ds = sorted({x["d"] for x in g}); cut = ds[len(ds) // 2]; print(f"\n== {n}: n={len(g)} on {len(ds)} days, paid avg ${S.mean(x['e'] for x in g)*100:.0f} | +100% {sum(x['mx']>=2 for x in g)/len(g)*100:.0f}% | +500% {sum(x['mx']>=6 for x in g)} | 1,000% {sum(x['mx']>=11 for x in g)}")
    for k in g[0]["r"]:
        v = [x["r"][k] for x in g]; a = [x["r"][k] for x in g if x["d"] < cut]; b = [x["r"][k] for x in g if x["d"] >= cut]
        print(f"  {S.mean(v)*100:+5.0f}% | 1st half {S.mean(a)*100:+5.0f}% | since {cut} {S.mean(b)*100:+5.0f}% | won {sum(q>0 for q in v)/len(v)*100:3.0f}% | w/o best 2 {S.mean(sorted(v)[:-2])*100:+5.0f}% | ${sum(q*x['e']*100 for q,x in zip(v,g)):+,.0f}  {k}")
show("all re-entries", G); show("first bought before 11:00", [x for x in G if x["t"] < 660]); show("re-entry before 12:00", [x for x in G if x["k"] < 720]); show("re-entry 12:00 on", [x for x in G if x["k"] >= 720]); show("paid $3 or less", [x for x in G if x["e"] <= 3]); show("paid $1 to $3", [x for x in G if 1 <= x["e"] <= 3]); show("paid over $3", [x for x in G if x["e"] > 3])
