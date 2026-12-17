"""Tip check, Dec 17: gap up and no new low in the first 30 minutes = trends up the rest of the day? SPY 1m sip. No orders."""
src = open("tools/eqh_bt.py").read().split("def feats(")[0].replace("2026-12-16T21:00:00Z", "2026-12-17T21:00:00Z")
exec(src)
alld = sorted(D); R = []
for i, d in enumerate(alld):
    if i == 0 or d not in days: continue
    B, P = D[d], D[alld[i - 1]]; pc = P[max(P)][2]; o = B[570][3]
    c5 = [B[m] for m in range(570, 575) if m in B]; r30 = [B[m] for m in range(575, 600) if m in B]; rest = [B[m] for m in sorted(B) if m >= 600]
    l5, l30, h30 = min(b[1] for b in c5), min(b[1] for b in r30), max(b[0] for b in c5 + r30)
    px = rest[0][3]; cl = rest[-1][2]; hi, lo = max(b[0] for b in rest), min(b[1] for b in rest)
    R.append(dict(d=d, gap=(o / pc - 1) * 100, held5=l30 >= l5, heldopen=min(l5, l30) >= o * .9995, px=px, up=cl > px, pts=(cl - px) / px * 7000, run=(hi - px) / px * 7000, dd=(px - lo) / px * 7000,
                  low=lo >= min(l5, l30), top=(cl - min(lo, l5, l30)) / (max(hi, h30) - min(lo, l5, l30)), nh=hi > h30))
print("N", len(R), R[0]["d"], R[-1]["d"]); cut = R[len(R) * 2 // 3]["d"]
def row(n, v):
    if not v: return print("  none", n)
    a, b = [x for x in v if x["d"] < cut], [x for x in v if x["d"] >= cut]; u = lambda q: f"{sum(x['up'] for x in q)/len(q)*100:3.0f}%" if q else " - "
    print(f"n={len(v):3d} up from 10:00 {u(v)} (older {u(a)}, newer {u(b)}) avg {S.mean(x['pts'] for x in v):+5.1f} pts | low of day held {sum(x['low'] for x in v)/len(v)*100:3.0f}% | new high after 10:00 {sum(x['nh'] for x in v)/len(v)*100:3.0f}% | closes top 25% {sum(x['top']>=.75 for x in v)/len(v)*100:3.0f}% | best {S.mean(x['run'] for x in v):4.1f} worst -{S.mean(x['dd'] for x in v):4.1f}  {n}")
row("every day", R)
row("no gap up, low held", [x for x in R if x["gap"] <= 0 and x["held5"]])
for g in (0, .2, .5, 1):
    row(f"gap up {g}%+", [x for x in R if x["gap"] > g]); row(f"  TIP: gap up {g}%+, 9:30 5m low NOT broken by 10:00", [x for x in R if x["gap"] > g and x["held5"]])
    row(f"  gap up {g}%+, low WAS broken", [x for x in R if x["gap"] > g and not x["held5"]]); row(f"  gap up {g}%+, never under the open", [x for x in R if x["gap"] > g and x["heldopen"]])
print("newer since", cut); t = R[-1]; print("TODAY", {k: (round(v, 2) if isinstance(v, float) else v) for k, v in t.items()})
