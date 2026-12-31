"""Test only (Titi, Dec 30): IRL exit, and the first two trades of the day held at least two hours. No orders. 1 contract each."""
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, "bots")
from exit_log import rows, spy_days, option_bars, chart, play, mm, hm, FIRST

A = [r for r in rows("results/alert_targets.csv") if r["date"] >= FIRST and r["entry"]]
R = [r for r in A if r["contract"].startswith("SPXW")]
DAY = spy_days(FIRST)
B = {}
for r, b in zip(R, ThreadPoolExecutor(6).map(lambda r: option_bars(r["date"], [r["contract"]], 570)[r["contract"]], R)):
    B[id(r)] = {x["m"]: x for x in b}
kind = lambda r: "re" if " RE" in r["label"] else "ct" if r["label"].endswith("CT") else "with"

def sell(r, held, mode, hrs=120):
    """mode: none = nothing sells in the hold, stop = Belle's chart stop can, k = the +1,000% rule can, now = Max's rule."""
    b, t0, e, s, st, d = B[id(r)], mm(r["time_et"]), float(r["entry"]), 1 if r["contract"][-9] == "C" else -1, float(r["spy_stop"] or 0), r["date"]
    if mode == "now" or not held:
        return play("max_rule" if mode == "now" else "irl", DAY, d, s, e, t0, st, b, False)
    ks = [m for m in sorted(b) if m > t0]; best = 0.0; adr, adr0 = False, chart(DAY, d, t0, s)[3]
    for i, m in enumerate(ks):
        if m >= 959: return b[m]["o"], m, "15:59"
        px, nx = b[m]["c"], ks[min(i + 1, len(ks) - 1)]; best = max(best, b[m]["h"]); out = b[nx]["o"], nx
        irl, _, c5, level = chart(DAY, d, m + 1, s); adr = adr or (level and not adr0)
        inside = m - t0 < hrs
        big = best >= e * 11 and (px >= e * 31 or px < e * 11 or px <= best - e)
        if inside:
            if mode == "stop" and m - t0 >= 5 and m % 5 == 4 and st and c5 and (c5 - st) * s <= 0: return *out, "chart stop"
            if mode in ("k", "stop") and big: return *out, "+1000%"
            continue
        if big: return *out, "+1000%"
        if irl and ((best >= e * 2.5 and px <= best - (e * 3 if best >= e * 6 else e)) or (adr and best >= e * 1.5 and px <= best - e * 0.5)): return *out, "fast drop"
    return b[ks[-1]]["c"], ks[-1], "last price"

by = defaultdict(list)
for r in sorted(R, key=lambda r: (r["date"], r["time_et"])): by[r["date"]].append(r)
W2 = {id(r) for v in by.values() for r in [x for x in v if kind(x) == "with"][:2]}      # first two with-trend SPX
S2 = {id(r) for v in by.values() for r in v[:2]}                                       # first two SPX of any kind
al = defaultdict(list)
for r in sorted(A, key=lambda r: (r["date"], r["time_et"], 0 if r["contract"].startswith("SPY") else 1)): al[r["date"]].append(r)
F2 = {id(r) for v in al.values() for r in v[:2]}                                       # first two buys, SPY counted (SPY fills first in the morning)
real = lambda r: ((float(r["sold"]) if r["sold"] else B[id(r)][max(B[id(r)])]["c"]) - float(r["entry"])) * 100
pl = lambda r, H, mode, hrs=120: (sell(r, id(r) in H, mode, hrs)[0] - float(r["entry"])) * 100
L = ["# IRL exit with a two-hour hold on the first two trades", ""]

def table(title, X, cols):
    L.extend(["", f"## {title}: {len(X)} trades", "", "| Exit | Won | Total | Without Dec 30 | Without its 2 best days | Dec 30 | Worst day |", "|---|---|---|---|---|---|---|"])
    for n, f in cols:
        d, w = defaultdict(float), 0
        for r in X: p = f(r); d[r["date"]] += p; w += p > 0
        v = sorted(d.values()); t = sum(v); k = min(d, key=d.get)
        L.append(f"| {n} | {w} | {t:+.0f} | {t - d['2026-12-30']:+.0f} | {sum(v[:-2]):+.0f} | {d['2026-12-30']:+.0f} | {d[k]:+.0f} {k[5:]} |")

def cols(H):
    return [("Really sold", real), ("Max now", lambda r: pl(r, H, "now")), ("IRL alone", lambda r: pl(r, set(), "irl")),
            ("IRL + 2h, nothing sells", lambda r: pl(r, H, "none")), ("IRL + 2h, only +1,000% sells", lambda r: pl(r, H, "k")), ("IRL + 2h, chart stop or +1,000% sells", lambda r: pl(r, H, "stop"))]
X = [r for r in R if kind(r) == "with"]
table("All with-trend, hold first two with-trend SPX", X, cols(W2))
table("All with-trend, hold first two SPX of any kind", X, cols(S2))
table("All with-trend, hold first two buys counting SPY", X, cols(F2))
table("Only the held trades (first two with-trend SPX)", [r for r in X if id(r) in W2], cols(W2))
ctr = lambda H, mode: (lambda r: pl(r, H, mode) if id(r) in H or kind(r) == "with" else real(r))
table("Every SPX trade, against-trend and re-entries at their real result unless held", R, [("Really sold", real), ("IRL alone", ctr(set(), "irl")), ("2h nothing sells", ctr(S2, "none")), ("2h chart stop", ctr(S2, "stop"))])
table("Hold length, nothing but +1,000% sells", X, [(f"{h} min", lambda r, h=h: pl(r, W2, "k", h)) for h in (30, 60, 90, 120, 150, 180)])
L += ["", "## Each held trade", "", "| Date | Time | Contract | Kind | Paid | Really | Max now | IRL alone | 2h nothing | 2h +1,000% | 2h chart stop | At 2h | Low in 2h |", "|---" * 13 + "|"]
for r in sorted(R, key=lambda r: (r["date"], r["time_et"])):
    if id(r) not in W2 | S2: continue
    b, e, t0 = B[id(r)], float(r["entry"]), mm(r["time_et"]); f = lambda q: f"{(q[0] - e) * 100:+.0f} ({hm(q[1])} {q[2]})"
    z = [m for m in b if t0 < m <= t0 + 120]
    L.append(f"| {r['date']} | {r['time_et']} | {r['label']} | {kind(r)} | {e} | {real(r):+.0f} | " + " | ".join(f(q) for q in (sell(r, 0, "now"), sell(r, 0, "irl"), sell(r, 1, "none"), sell(r, 1, "k"), sell(r, 1, "stop"))) + f" | {(b[max(z)]['c'] - e) * 100:+.0f} | {(min(b[m]['l'] for m in z) - e) * 100:+.0f} |")
open("results/hold2h_bt.md", "w").write("\n".join(L) + "\n")
