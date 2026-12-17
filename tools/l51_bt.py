"""Titi, Dec 17: the last entry. 15:49:30 vs after the 15:50 candle (15:51), and the 200 EMA tap. SPY 1m sip with extended hours. No orders."""
src = open("tools/eqh_bt.py").read().split("def feats(")[0].replace("2026-12-16T21:00:00Z", "2026-12-17T21:00:00Z").replace("if 570 <= m < 960: D[", "if 240 <= m < 1200: D[")
exec(src)
A, E1, E5 = {}, {}, {}; x1 = x5 = None
for d in sorted(D):
    for m in sorted(D[d]):
        c = D[d][m][2]; x1 = c if x1 is None else x1 + (c - x1) * 2 / 201; E1[d, m] = x1
        if (m + 1) % 5 == 0: x5 = c if x5 is None else x5 + (c - x5) * 2 / 201
        E5[d, m] = x5
D = {d: {m: b for m, b in v.items() if 570 <= m < 960} for d, v in D.items()}
days = [d for d in sorted(D) if len(D[d]) > 380 and 959 in D[d]][15:]; cut = days[len(days) * 2 // 3]
def res(d, m, s):
    B = D[d]
    if m not in B: return None
    px = B[m][3]; post = [B[k] for k in sorted(B) if k >= m]
    return (post[-1][2] - px) * s / px * 7000, max(((b[0] if s > 0 else b[1]) - px) * s for b in post) / px * 7000
def row(n, v):
    v = [x for x in v if x[1]]
    if len(v) < 5: print(f"  n={len(v):3d}  {n}"); return
    f = lambda q: f"{sum(x[1][0] > 0 for x in q)/len(q)*100:3.0f}% {S.mean(x[1][0] for x in q):+5.1f}" if q else "   -   "
    print(f"  n={len(v):3d} right {f(v)} | older {f([x for x in v if x[0] < cut])} | newer {f([x for x in v if x[0] >= cut])} | ran 10+ pts {sum(x[1][1] >= 10 for x in v)/len(v)*100:3.0f}%  {n}")
print("DAYS", len(days), "newer since", cut, "(SPX points at 7000, held to 15:59)")
def mv(d, a, b):
    B = D[d]; return (B[b][2] - B[a][3]) / B[a][3] * 7000 if a in B and b in B else 0
for th in (2, 4, 6):
    print(f"the 15:50 one minute candle moved {th}+ pts:")
    row("go AGAINST it at 15:51", [(d, res(d, 951, -1 if mv(d, 950, 950) > 0 else 1)) for d in days if abs(mv(d, 950, 950)) >= th])
    row("  same days, in at 15:50 in that direction", [(d, res(d, 950, -1 if mv(d, 950, 950) > 0 else 1)) for d in days if abs(mv(d, 950, 950)) >= th])
for th in (8, 15):
    print(f"15:30 to 15:51 moved {th}+ pts:")
    row("go AGAINST it at 15:51", [(d, res(d, 951, -1 if mv(d, 930, 950) > 0 else 1)) for d in days if abs(mv(d, 930, 950)) >= th])
    row("go AGAINST it at 15:52", [(d, res(d, 952, -1 if mv(d, 930, 951) > 0 else 1)) for d in days if abs(mv(d, 930, 951)) >= th])
def tap(d, EMA, a, b, side, tol):
    """price came from above (side 1) and the low touched the EMA within tol, close still at or above it - tol; mirror side -1"""
    B = D[d]; e0 = EMA.get((d, a - 1)); p0 = B.get(a - 1)
    if not e0 or not p0 or (p0[2] - e0) * side <= 0: return False
    hit = any((B[k][1] <= EMA[d, k] + tol) if side > 0 else (B[k][0] >= EMA[d, k] - tol) for k in range(a, b) if k in B)
    return hit and (B[b - 1][2] - EMA[d, b - 1]) * side >= -tol if b - 1 in B else False
for nm, EMA in (("1m", E1), ("5m", E5)):
    for a, b, en in ((930, 951, 951), (945, 951, 951), (945, 952, 952), (950, 953, 953)):
        print(f"200 EMA on the {nm}, tapped {a//60}:{a%60:02d} to {(b-1)//60}:{(b-1)%60:02d}, in at {en//60}:{en%60:02d}:")
        row("CALLS from above", [(d, res(d, en, 1)) for d in days if tap(d, EMA, a, b, 1, .35)]); row("PUTS from below", [(d, res(d, en, -1)) for d in days if tap(d, EMA, a, b, -1, .35)])
t = days[-1]
print("TODAY", t, "200 EMA 1m at 15:50:", round(E1[t, 950], 2), "5m:", round(E5[t, 950], 2), "| SPY low 15:50 to 15:53:", min(D[t][k][1] for k in range(950, 954)), "| in 15:51 at", D[t][951][3], "15:59 close", D[t][959][2])
