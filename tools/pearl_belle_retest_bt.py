"""Research only: no orders, no Discord. Belle's first SPX alert from 10:30 to 11:00 ET, 1 contract up to $2.00, against the 30m ORB trade
on the same days, and against waiting for a retest (9:30 ET open, ORB edge, 5m IRL) after her alert. Reuses pearl_one_trade_bt.py."""
import csv
src = open("tools/pearl_one_trade_bt.py").read()
exec(src[:src.index("\nT = []")]); exec(src[src.index("def leg("):src.index("STRUCT =")]); exec(src[src.index("def peak("):src.index('for kind in ("hold"')])
AL = {}
for r in csv.DictReader(open("results/peaks.csv")):
    m = int(r["time_et"][:2]) * 60 + int(r["time_et"][3:]); d = dt.date.fromisoformat(r["date"])
    if r["contract"].startswith("SPXW") and 630 <= m <= 660 and (d not in AL or m < AL[d][0]):
        AL[d] = (m, 1 if r["side"] == "CALLS" else -1, int(r["contract"][-8:]) // 1000, float(r["entry"]))
print("== alert days", len(AL), "in data", sum(d in alld for d in AL), "left out", [str(d) for d in AL if d not in alld])
def trade(d, m, D, k0=None):
    p = alld[alld.index(d) - 1]
    px = S[d].get(m, S[d].get(m - 1))[0]; ratio = spx[p] / S[p][959][3] if 959 in S[p] else 10.04
    base = k0 or int(round((px * ratio + D * (35 if m < 720 else 10)) / 5)) * 5; ks = [base + D * 5 * j for j in range(-10, 21)]
    occ = lambda k: f"SPXW{d:%y%m%d}{'C' if D > 0 else 'P'}{k * 1000:08d}"
    q = fetch("/v1beta1/options/bars", [occ(k) for k in ks], at(d, m), at(d, m + 4)); pr = {k: q[occ(k)][0][2] + .05 for k in ks if q.get(occ(k))}
    main = next((k for k in ks[10:] if pr.get(k, 9) <= 2.0), None)
    if main is None or pr[main] < .7: main = next((k for k in reversed(ks[:11]) if .7 <= pr.get(k, 0) <= 2.0), None)
    if main is None: return None
    b = [x for x in fetch("/v1beta1/options/bars", [occ(main)], at(d, m), at(d, 960)).get(occ(main), []) if x[1] < 960]
    pre = [S[d][z] for z in S[d] if 240 <= z < 570]; ph, pl = max(z[1] for z in pre), min(z[2] for z in pre); pc = S[p][959 if 959 in S[p] else max(S[p])][3]
    tg = [("premkt", ph if D > 0 else pl)] + [(n, pc * (1 + D * v[p] / 1587)) for n, v in (("v1", v1), ("v3", v3)) if p in v]
    return dict(d=d, m=m, D=D, px=px, k=main, legs={"main": b}, tg=tg) if b else None
def level(d, m, D, name):
    x = S[d]
    if name == "9:30 open": return x[570][0]
    if name == "ORB edge": o = agg(x, 570, 30); return o[1] if D > 0 else o[2]
    c = [q for a in range(570, m - 4, 5) if (q := agg(x, a, 5))]          # 5m IRL: last swing low for calls, swing high for puts (exit_rules_bt.irl)
    for i in range(len(c) - 2, 0, -1):
        if D > 0 and c[i][2] < c[i - 1][2] and c[i][2] <= c[i + 1][2]: return c[i][2]
        if D < 0 and c[i][1] > c[i - 1][1] and c[i][1] >= c[i + 1][1]: return c[i][1]
def retest(d, m, D, L, mode, last=720):
    """Price must be past the level, come back within 0.10 SPY (about 1 SPX point), then close a 5m candle on the right side ('held'), or just touch ('touch')."""
    x = S[d]; past = (x[m - 1][3] - L) * D > 0; back = False
    if mode == "touch":
        for z in range(m, last + 1):
            if z not in x: continue
            if past and (x[z][2] <= L + .1 if D > 0 else x[z][1] >= L - .1): return z + 1
            past = past or (x[z][3] - L) * D > 0
        return None
    for a in range(-(-m // 5) * 5, last - 4, 5):
        b = agg(x, a, 5)
        if not b: continue
        ok = (b[3] - L) * D > 0
        if past and (b[2] <= L + .1 if D > 0 else b[1] >= L - .1): back = True
        if back and ok: return a + 5
        past = past or ok
    return None
def fell(t, lim=960):
    """True if the contract traded at half the buy price before it doubled."""
    b = t["legs"]["main"]; e = b[0][2] + .05
    for q in b[1:]:
        if q[1] >= lim: break
        if q[4] <= e * .5: return True
        if q[3] >= e * 2: return False
    return False
def show(tag, A):
    if not A: print("R", tag, "none"); return
    P = [peak(t, "main") for t in A]
    print(f"H {tag}: trades {len(A)} | fell -50% before doubling {sum(fell(t) for t in A)}, by noon {sum(fell(t, 720) for t in A)} | " + " ".join(f"+{k*100}% {sum(p[1][k] is not None for p in P)}" for k in (1, 2, 5, 10)) + f" | typical entry {median(t['legs']['main'][0][2] for t in A)*100:.0f} at {median(t['m'] for t in A)//60:.0f}:{median(t['m'] for t in A)%60:02.0f}")
    for stop in (.5, None):
        for plan in ("noon", "2h", "4h", "close"): rep(f"{tag} | {'no stop' if stop is None else '-50% stop'} | {plan}", A, ("main",), stop, plan)
        for tp in (1.0, 2.0): rep(f"{tag} | {'no stop' if stop is None else '-50% stop'} | all at +{tp:.0%}", A, ("main",), stop, "close", (tp, tp))
days = [d for d in sorted(AL) if d in alld and alld.index(d) > 0]; BEL, ORB = {}, {}
for d in days:
    m, D, k, e = AL[d]; t = trade(d, m, D, k if e <= 5 else None)
    if t: BEL[d] = t
    s = signals(d).get("hold")
    if s and (o := trade(d, *s)): ORB[d] = o
    f = lambda t: "none" if not t else f"{t['m']//60}:{t['m']%60:02d} {t['k']}{'C' if t['D']>0 else 'P'} {t['legs']['main'][0][2]:.2f} best {peak(t,'main')[0]:+.0%} {'FELL' if fell(t) else ''} noon {leg(t,'main',.5,'noon'):+.0f}"
    print("T", d, "belle", (k, e), f(t), "| orb", f(ORB.get(d)))
both = [d for d in days if d in BEL and d in ORB]
print("==", len(days), "days; Belle trades", len(BEL), "ORB trades", len(ORB), "both", len(both), "same side", sum(BEL[d]["D"] == ORB[d]["D"] for d in both))
show("BELLE all", list(BEL.values())); show("BELLE on ORB days", [BEL[d] for d in both]); show("ORB on same days", [ORB[d] for d in both])
show("BELLE same side as ORB", [BEL[d] for d in both if BEL[d]["D"] == ORB[d]["D"]]); show("BELLE against ORB", [BEL[d] for d in both if BEL[d]["D"] != ORB[d]["D"]])
for name in ("9:30 open", "ORB edge", "5m IRL"):
    for mode in ("held", "touch"):
        for last in (660, 720):
            R = {}
            for d, t in BEL.items():
                L = level(d, t["m"], t["D"], name); z = L and retest(d, t["m"], t["D"], L, mode, last)
                if z:
                    m, D, k, e = AL[d]; r = trade(d, z, D, k if e <= 5 else None)
                    if r: R[d] = r
            tag = f"RETEST {name} {mode} by {last//60}:00"; miss = [BEL[d] for d in BEL if d not in R]; got = [BEL[d] for d in R]
            print("==", tag, "| past the level at the alert", sum((S[d][BEL[d]['m'] - 1][3] - (level(d, BEL[d]['m'], BEL[d]['D'], name) or 0)) * BEL[d]['D'] > 0 for d in BEL), "of", len(BEL))
            f0 = [d for d in BEL if fell(BEL[d])]
            print(f"F {tag}: Belle -50% drops {len(f0)}: skipped (no retest) {sum(d not in R for d in f0)}, bought on retest and did not fall {sum(d in R and not fell(R[d]) for d in f0)}, still fell {sum(d in R and fell(R[d]) for d in f0)} | new drops {sum(fell(R[d]) for d in R if d not in f0)}")
            mp = [peak(t, "main")[1] for t in miss]; w = [t for t in miss if not fell(t) and peak(t, "main")[1][1] is not None]
            print(f"F {tag}: no retest {len(miss)} days, alert trade there: +100% {sum(p[1] is not None for p in mp)} +200% {sum(p[2] is not None for p in mp)} +1000% {sum(p[10] is not None for p in mp)} | winners missed (doubled before -50%) {len(w)}: noon {sum(leg(t,'main',.5,'noon') for t in w):+.0f}, at +100% {sum(leg(t,'main',.5,'close',1.0) for t in w):+.0f}, at +200% {sum(leg(t,'main',.5,'close',2.0) for t in w):+.0f}, close {sum(leg(t,'main',.5,'close') for t in w):+.0f} | all missed days noon {sum(leg(t,'main',.5,'noon') for t in miss):+.0f}")
            show(tag, list(R.values()))
            if last == 720: show(f"BELLE at the alert, days with that retest ({name} {mode})", got)
