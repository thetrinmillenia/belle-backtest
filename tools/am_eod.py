"""Titi, Dec 17: how can the morning trades help EOD? No orders."""
src = open("tools/keep_bt.py").read().split("\nV = [")[0]
exec(src)
A_ = collections.defaultdict(list)
for x in X:
    if x["t"] < 720: x["mx"] = max(p[2] for p in x["P"] if p[0] < 840) if any(p[0] < 840 for p in x["P"]) else 1; A_[x["d"]].append(x)
E_ = [x for x in X if x["t"] >= 840]
def spy_at(d, m): v = [M[d][k][2] for k in M[d] if k <= m]; return v[-1] if v else None
R_ = []
for x in E_:
    am = A_.get(x["d"], [])
    if not am: continue
    win = {s: max([a["mx"] for a in am if a["s"] == s], default=0) for s in (1, -1)}; first = min(am, key=lambda a: a["t"]); best = max(am, key=lambda a: a["mx"])
    ref = spy_at(x["d"], best["t"]); now = spy_at(x["d"], x["t"])
    R_.append(dict(x, g=go(x, L), hold=go(x), first=first["s"], bs=best["s"], bm=best["mx"], win=win, still=(now - ref) * best["s"] > 0, mx=max(p[2] for p in x["P"])))
cut = dt.date(2026, 11, 23).isoformat()
def row(n, g):
    if len(g) < 6: print(f"  {n}: n={len(g)}"); return
    a, b = [x["g"] for x in g if x["d"] < cut], [x["g"] for x in g if x["d"] >= cut]; f = lambda v: f"{S.mean(v)*100:+.0f}%" if v else "-"
    print(f"  n={len(g):3d} on {len({x['d'] for x in g}):2d} days | won {sum(x['g']>0 for x in g)/len(g)*100:3.0f}% | avg {f([x['g'] for x in g])} (before Nov 23 {f(a)}, since {f(b)}) | w/o best 2 {S.mean(sorted(x['g'] for x in g)[:-2])*100:+.0f}% | +100% {sum(x['mx']>=2 for x in g)/len(g)*100:.0f}% +500% {sum(x['mx']>=6 for x in g)/len(g)*100:.0f}%  {n}")
for root in ("SPX", "SPY"):
    G = [x for x in R_ if x["root"] == root]; print("START" if root == "SPX" else "", root, "bought 14:00 on")
    row("all", G); row("same side as the best morning trade", [x for x in G if x["s"] == x["bs"]]); row("other side", [x for x in G if x["s"] != x["bs"]])
    row("same side, morning one hit +100%", [x for x in G if x["s"] == x["bs"] and x["bm"] >= 2]); row("same side, morning one hit +300%", [x for x in G if x["s"] == x["bs"] and x["bm"] >= 4]); row("same side, hit +100% and price still past that entry", [x for x in G if x["s"] == x["bs"] and x["bm"] >= 2 and x["still"]]); row("same side, but price came back through that entry", [x for x in G if x["s"] == x["bs"] and not x["still"]])
    row("other side, price came back through the morning entry", [x for x in G if x["s"] != x["bs"] and not x["still"]]); row("other side, price still past the morning entry", [x for x in G if x["s"] != x["bs"] and x["still"]]); row("no morning trade hit +100%", [x for x in G if x["bm"] < 2])
