"""Titi, Dec 17: how often does Eden lose, and is 15:20 better than 15:00? Real SPXW 1m option prices, live exits. No orders."""
src = open("tools/lotto_bt.py").read().split("\nside = {}")[0]
exec(src)
side = collections.defaultdict(list)
for r in csv.DictReader(open("results/peaks.csv")):
    if int(r["qty"] or 0) and "eod" not in r["source"].lower() and r["side"]: side[dt.date.fromisoformat(r["date"])].append((int(r["time_et"][:2]) * 60 + int(r["time_et"][3:5]), 1 if r["side"].startswith("C") else -1))
def belle(d, m): v = [x for x in side.get(d, []) if x[0] < m]; return max(v)[1] if v else 0
occ = lambda d, cp, k: f"SPXW{d:%y%m%d}{cp}{int(k*1000):08d}"
EM = {}; e14 = e50 = None   # SPY 5m 14/50, regular hours
for d in sorted(A):
    for m in sorted(A[d]):
        if (m + 1) % 5 == 0:
            c = A[d][m][3]; e14 = c if e14 is None else e14 + (c - e14) * 2 / 15; e50 = c if e50 is None else e50 + (c - e50) * 2 / 51; EM[d, m + 1] = (e14, e50)
def trend(d, m):
    g = [EM[d, k] for k in range(605, m + 1, 5) if (d, k) in EM]
    if len(g) < 20: return 0
    u = sum(a > b for a, b in g) / len(g); return 1 if u >= .9 else -1 if u <= .1 else 0
def held(d, k, s):   # the last hour turn rule
    pre = [(m, A[d][m]) for m in sorted(A[d]) if m < k]; hi, lo, px = max(b[1] for _, b in pre), min(b[2] for _, b in pre), pre[-1][1][3]
    if hi <= lo or ((px - lo) if s > 0 else (hi - px)) / (hi - lo) < .5: return False
    tol, n, last = px * .0005, 0, -99
    for m, b in pre:
        if m >= k - 91 and ((b[1] >= hi - tol) if s > 0 else (b[2] <= lo + tol)): n += m - last >= 5; last = m
    return n >= 2 and ((hi - px) if s > 0 else (px - lo)) >= px * .0007
TIMES = (870, 885, 900, 905, 910, 915, 920, 925, 930, 935, 940); OUT = []
for d in sorted(A):
    if d not in GX or 959 not in A[d] or len(A[d]) < 380: continue
    ratio = GX[d] / A[d][959][3]; ps = [A[d][m][3] * ratio for m in TIMES if m in A[d]]; lo_, hi_ = round(min(ps) / 5) * 5, round(max(ps) / 5) * 5; syms = {}
    for k in range(lo_ - 10, hi_ + 95, 5): syms[occ(d, "C", k)] = (1, k)
    for k in range(lo_ - 90, hi_ + 15, 5): syms[occ(d, "P", k)] = (-1, k)
    B = collections.defaultdict(dict); L = list(syms)
    for q_ in range(0, len(L), 90):
        tk = None
        while True:
            p = dict(symbols=",".join(L[q_:q_ + 90]), timeframe="1Min", start=dt.datetime.combine(d, dt.time(14, 29), ET).isoformat(), end=dt.datetime.combine(d, dt.time(16, 0), ET).isoformat(), limit=10000)
            if tk: p["page_token"] = tk
            j = get("https://data.alpaca.markets/v1beta1/options/bars", p)
            for s, b in (j.get("bars") or {}).items():
                for y in b:
                    t = dt.datetime.fromisoformat(y["t"].replace("Z", "+00:00")).astimezone(ET); B[s][t.hour * 60 + t.minute] = (y["o"], y["h"], y["l"], y["c"])
            tk = j.get("next_page_token")
            if not tk: break
    tn = {s: {k for k in range(905, 960, 5) if held(d, k, s)} for s in (1, -1)}
    for m0 in TIMES:
        px = A[d][m0][0] * ratio if m0 in A[d] else None
        if not px: continue
        for s in (1, -1):
            c = sorted((abs(k - px), sy, k) for sy, (z, k) in syms.items() if z == s and (k - px) * s > -3 and m0 in B[sy] and 1.0 <= B[sy][m0][0] <= 2.0)
            if not c: continue
            _, sy, k = c[0]; e = B[sy][m0][0]; P = [(m, *[v / e for v in B[sy][m]]) for m in sorted(B[sy]) if m >= m0]
            def go(turn):
                best, lb = 1, 0
                for i, (m, o, h, l, c_) in enumerate(P):
                    if h >= 31: return 30
                    nx = (P[i + 1][1] if i + 1 < len(P) else c_) * .97 - 1
                    if m >= 959: return o * .97 - 1
                    best = max(best, h)
                    if m - m0 < 5: continue
                    if best >= 11 and (c_ < 11 or c_ <= best - 1): return nx
                    if turn and m + 1 in tn[s] and m - m0 >= 6: return nx
                    if best >= 2.5 and c_ <= best - (3 if best >= 6 else 1): return nx
                    if m >= 950:
                        lb = max(lb, h)
                        if lb >= 2 and c_ <= lb - (3 if lb >= 6 else 1): return nx
                return P[-1][4] * .97 - 1
            b, t_ = belle(d, m0), trend(d, m0)
            OUT.append(dict(d=d, m=m0, s=s, e=e, g=go(True), old=go(False), mx=max(x[2] for x in P), b=b, t=t_, side=t_ or b))
hm = lambda m: f"{m//60}:{m%60:02d}"; cut = dt.date(2026, 6, 15)
print("START", len({x["d"] for x in OUT}), "days", min(x["d"] for x in OUT), max(x["d"] for x in OUT))
def row(n, g):
    if len(g) < 8: print(f"  {n}: n={len(g)}"); return
    f = lambda q: f"{S.mean(x['g'] for x in q)*100:+.0f}%" if q else "-"
    print(f"  {n}: n={len(g):3d} lost {sum(x['g']<=0 for x in g)/len(g)*100:3.0f}% | lost half or more {sum(x['g']<=-.5 for x in g)/len(g)*100:3.0f}% | avg {f(g)} (older {f([x for x in g if x['d']<cut])}, newer {f([x for x in g if x['d']>=cut])}) | w/o best 2 {S.mean(sorted(x['g'] for x in g)[:-2])*100:+.0f}% | +100% {sum(x['mx']>=2 for x in g)/len(g)*100:3.0f}% | +500% {sum(x['mx']>=6 for x in g)/len(g)*100:3.0f}% | 1,000% {sum(x['mx']>=11 for x in g)}")
o = dt.date(2026, 10, 20)
print("A. EDEN'S RULE (EMA trend day, else Belle's last side), since Oct 20"); [row(hm(m), [x for x in OUT if x["m"] == m and x["d"] >= o and x["side"] == x["s"]]) for m in TIMES]
same = set.intersection(*[{x["d"] for x in OUT if x["m"] == m and x["d"] >= o and x["side"] == x["s"]} for m in (900, 920)])
print("   only days with both times:"); [row(hm(m), [x for x in OUT if x["m"] == m and x["d"] in same and x["side"] == x["s"]]) for m in (900, 920)]
print("B. EMA TREND DAYS ONLY, 1 year, with the trend"); [row(hm(m), [x for x in OUT if x["m"] == m and x["t"] == x["s"]]) for m in TIMES]
print("C. EVERY DAY, calls and puts, 1 year (timing alone)"); [row(hm(m), [x for x in OUT if x["m"] == m]) for m in TIMES]
