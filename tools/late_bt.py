"""Titi, Dec 17: "should have kept 7195C". SPX bought 13:30-15:45 ET: how much room before the pullback sale. No orders."""
src = open("tools/tier_bt.py").read().split("\ndef go(")[0]
exec(src)
def go(x, steps, last10=True):
    """steps = [(best multiple, pullback multiple)], highest first"""
    P, best, lb = x["P"], 1, 0
    for i, (m, o, h, l, c) in enumerate(P):
        nxt = (P[i + 1][1] if i + 1 < len(P) else c) * .97 - 1
        if h >= 31: return 30
        best = max(best, h)
        if m - x["t"] < 5: continue
        if best >= 11 and (c < 11 or c <= best - 1): return nxt
        b = next((p for k, p in steps if best >= k), None)
        if b and c <= best - b: return nxt
        if last10 and m >= 950:
            lb = max(lb, h)
            if lb >= 2 and c <= lb - (3 if lb >= 6 else 1): return nxt
    return P[-1][4] * .97 - 1
V = [("100% room (live)", [(6, 3), (2.5, 1)]), ("150% room", [(6, 3), (2.5, 1.5)]), ("200% room, from +300%", [(6, 3), (4, 2), (2.5, 1)]), ("200% room, from +200%", [(6, 3), (3, 2), (2.5, 1)]),
     ("300% room from +300%", [(4, 3), (2.5, 1)]), ("no pullback sale until +500%", [(6, 3)])]
E_ = [x for x in T if x["root"] == "SPX"]
for n, g in (("SPX 14:00 ET on", [x for x in E_ if x["t"] >= 840]), ("SPX before 13:30", [x for x in E_ if x["t"] < 810])):
    ds = sorted({x["d"] for x in g}); cut = ds[len(ds) // 2]
    r = [x for x in g if max(b[2] for b in x["P"]) >= 2.5]
    print(f"== {n} n={len(g)} on {len(ds)} days, {len(r)} got to +150% (avg | 1st half | since {cut} | win | w/o best 3 | only the +150% ones)")
    for k, s in V:
        v = [go(x, s) for x in g]; h = [[a for a, x in zip(v, g) if (x["d"] < cut) == z] or [0] for z in (True, False)]
        print(f"{S.mean(v)*100:+5.0f}% | {S.mean(h[0])*100:+5.0f}% | {S.mean(h[1])*100:+5.0f}% | {sum(a>0 for a in v)/len(v)*100:3.0f}% | {S.mean(sorted(v)[:-3])*100:+5.0f}% | {S.mean([go(x, s) for x in r])*100:+5.0f}%  {k}")
