"""Titi, Dec 17: how good are the 13 / 50 / 200 EMA taps as entries. Today on ES and SPY, then SPY over 3 years, then the real contracts. No orders."""
src = open("tools/tier_bt.py").read().split("\nT = []")[0]
exec(src)
NS = (13, 50, 200)
def emas(rows):
    """rows [(key, o, h, l, c)] -> adds the EMAs including this candle"""
    e = {n: None for n in NS}; out = []
    for k, o, h, l, c in rows:
        for n in NS: e[n] = c if e[n] is None else e[n] + (c - e[n]) * 2 / (n + 1)
        out.append((k, o, h, l, c, dict(e)))
    return out
def taps(S_, d, tol, t0=575, t1=955, cool=3):
    """candle came from the trade side, wick reached the EMA, closed back on the side. Returns [(minute, n, side, index)]"""
    out, last = [], {}
    for i in range(1, len(S_)):
        (dd, m), o, h, l, c, e = S_[i]
        if dd != d or not t0 <= m < t1: continue
        pc, pe = S_[i - 1][4], S_[i - 1][5]
        for n in NS:
            for s in (1, -1):
                if (pc - pe[n]) * s > 0 and (l <= e[n] + tol if s > 0 else h >= e[n] - tol) and (c - e[n]) * s >= 0 and i - last.get((n, s), -99) > cool:
                    last[n, s] = i; out.append((m, n, s, i))
    return out
def stack(e): return 1 if e[13] > e[50] > e[200] else -1 if e[13] < e[50] < e[200] else 0
hm = lambda m: f"{m//60}:{m%60:02d}"
# ---------- today, ES 5m from Yahoo
try:
    q = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/ES%3DF", params={"interval": "5m", "range": "10d"}, headers={"User-Agent": "Mozilla/5.0"}, timeout=20).json()["chart"]["result"][0]
    b = q["indicators"]["quote"][0]; rows = []
    for ts, o, h, l, c in zip(q["timestamp"], b["open"], b["high"], b["low"], b["close"]):
        if None in (o, h, l, c): continue
        t = dt.datetime.fromtimestamp(ts, ET); rows.append(((t.date().isoformat(), t.hour * 60 + t.minute), o, h, l, c))
    E_ = emas(rows); td = "2026-12-17"
    day = [x for x in E_ if x[0][0] == td and 570 <= x[0][1] < 960]
    print("ES candles today", len(day), "| EMAs at 9:30", {n: round(day[0][5][n], 2) for n in NS}, "| at 15:55", {n: round(day[-1][5][n], 2) for n in NS})
    print("candles with 13 over 50 over 200:", sum(stack(x[5]) == 1 for x in day), "of", len(day))
    for m, n, s, i in taps(E_, td, 1.0):
        post = [x for x in E_[i + 1:] if x[0][0] == td and x[0][1] < 960]
        if not post: continue
        px = post[0][1]; f_ = lambda k: (max((x[2] - px) if s > 0 else (px - x[3]) for x in post[:k]), max((px - x[3]) if s > 0 else (x[2] - px) for x in post[:k]))
        a, z = f_(6), f_(999)
        print(f"  ES {hm(m)} candle tapped the {n}, {'CALLS' if s > 0 else 'PUTS'} at {hm(m+5)} {px:.2f} | 30 min: best +{a[0]:.1f}, against -{a[1]:.1f} | to 15:59: best +{z[0]:.1f}, against -{z[1]:.1f}, ended {(post[-1][4]-px)*s:+.1f} {'| with the stack' if stack(E_[i][5]) == s else ''}")
except Exception as ex: print("ES failed", type(ex).__name__, ex)
# ---------- SPY history with extended hours
def spy(a, b):
    out, tok = [], None
    while True:
        p = dict(timeframe="5Min", feed="sip", start=a, end=b, limit=10000)
        if tok: p["page_token"] = tok
        for i in range(30):
            r = requests.get("https://data.alpaca.markets/v2/stocks/SPY/bars", headers=H, params=p, timeout=60)
            if r.status_code == 200: break
            time.sleep(6)
        r.raise_for_status(); j = r.json()
        for y in j.get("bars") or []:
            t = dt.datetime.fromisoformat(y["t"].replace("Z", "+00:00")).astimezone(ET); out.append(((t.date().isoformat(), t.hour * 60 + t.minute), y["o"], y["h"], y["l"], y["c"]))
        tok = j.get("next_page_token")
        if not tok: return out
A = emas(spy("2024-01-02T09:00:00Z", "2026-12-17T21:00:00Z")); IX = collections.defaultdict(list)
for i, x in enumerate(A): IX[x[0][0]].append(i)
days = [d for d in sorted(IX) if sum(570 <= A[i][0][1] < 960 for i in IX[d]) >= 77][10:]; cut = days[len(days) * 2 // 3]
EV = []
for d in days:
    ii = IX[d]; seg = A[ii[0] - 1:ii[-1] + 1]; base = ii[0] - 1; cnt = collections.Counter()
    for m, n, s, i in taps(seg, d, A[ii[0]][4] * .00015):
        g = base + i; post = [A[k] for k in ii if k > g and A[k][0][1] < 960]
        if not post: continue
        px = post[0][1]; k_ = 7000 / px; e = A[g][5]; cnt[n, s] += 1
        today = [A[k][5] for k in ii if 600 <= A[k][0][1] <= m]
        tr = len(today) >= 6 and sum(stack(q) == s for q in today) >= .9 * len(today)
        EV.append(dict(d=d, m=m, n=n, s=s, st=stack(e) == s, tr=tr, no=cnt[n, s], r30=(post[min(5, len(post) - 1)][4] - px) * s * k_, r=(post[-1][4] - px) * s * k_,
                       b30=max(((x[2] - px) if s > 0 else (px - x[3])) for x in post[:6]) * k_, w30=max(((px - x[3]) if s > 0 else (x[2] - px)) for x in post[:6]) * k_, best=max(((x[2] - px) if s > 0 else (px - x[3])) for x in post) * k_))
print("\nSPY days", len(days), "newer since", cut, "(SPX points at 7000)")
def row(n, v):
    if len(v) < 8: print(f"  n={len(v):4d} {n}"); return
    w = lambda q, k: f"{sum(x[k] > 0 for x in q)/len(q)*100:3.0f}%" if q else " - "
    nw = [x for x in v if x["d"] >= cut]
    print(f"  n={len(v):4d} right after 30m {w(v,'r30')} (newer {w(nw,'r30')}) avg {S.mean(x['r30'] for x in v):+5.1f} | right to 15:59 {w(v,'r')} (newer {w(nw,'r')}) avg {S.mean(x['r'] for x in v):+5.1f} | 10+ pts in 30m before -10: {sum(x['b30'] >= 10 for x in v)/len(v)*100:3.0f}% vs against {sum(x['w30'] >= 10 for x in v)/len(v)*100:3.0f}% | ran 20+ {sum(x['best'] >= 20 for x in v)/len(v)*100:3.0f}%  {n}")
for n in NS:
    g = [x for x in EV if x["n"] == n]; print(f"{n} EMA:")
    row("every tap", g); row("13/50/200 stacked with the trade", [x for x in g if x["st"]]); row("not stacked with it", [x for x in g if not x["st"]]); row("TREND DAY (stacked since 10:00)", [x for x in g if x["tr"]])
    row("trend day, first tap", [x for x in g if x["tr"] and x["no"] == 1]); row("trend day, before 11:30", [x for x in g if x["tr"] and x["m"] < 690]); row("trend day, 11:30 to 13:59", [x for x in g if x["tr"] and 690 <= x["m"] < 840]); row("trend day, 14:00 on", [x for x in g if x["tr"] and x["m"] >= 840])
BASE = []
for d in days:
    ii = [k for k in IX[d] if 570 <= A[k][0][1] < 960]
    for g in ii[6:-2:3]:
        today = [A[k][5] for k in ii if 600 <= A[k][0][1] <= A[g][0][1]]; s = stack(A[g][5])
        if len(today) < 6 or not s or sum(stack(q) == s for q in today) < .9 * len(today): continue
        post = [A[k] for k in ii if k > g]; px = post[0][1]; k_ = 7000 / px
        BASE.append(dict(d=d, r30=(post[min(5, len(post) - 1)][4] - px) * s * k_, r=(post[-1][4] - px) * s * k_, b30=max(((x[2] - px) if s > 0 else (px - x[3])) for x in post[:6]) * k_, w30=max(((px - x[3]) if s > 0 else (x[2] - px)) for x in post[:6]) * k_, best=max(((x[2] - px) if s > 0 else (px - x[3])) for x in post) * k_))
print("no tap, any time on a trend day (to compare):"); row("baseline", BASE)
print("\nSPY TODAY:")
for x in EV:
    if x["d"] == "2026-12-17": print(f"  {hm(x['m'])} tapped the {x['n']}, {'CALLS' if x['s'] > 0 else 'PUTS'} | 30 min {x['r30']:+.1f}, best +{x['b30']:.1f}, against -{x['w30']:.1f} | best to close +{x['best']:.1f}, ended {x['r']:+.1f} {'stacked' if x['st'] else ''}")
# ---------- our real contracts: bought within 10 minutes after a tap on the trade's side
def go(P, t, steps):
    best = 1
    for i, (m, o, h, l, c) in enumerate(P):
        nxt = (P[i + 1][1] if i + 1 < len(P) else c) * .97 - 1
        if h >= 31: return 30
        best = max(best, h)
        if m - t < 5: continue
        if best >= 11 and (c < 11 or c <= best - 1): return nxt
        b = next((p for q, p in steps if best >= q), None)
        if b and c <= best - b: return nxt
    return P[-1][4] * .97 - 1
tp = collections.defaultdict(list)
for x in EV: tp[x["d"], x["s"]].append(x)
Z = []
for r in R:
    t, e = mm(r["time_et"]), float(r["entry"]); B = BARS.get((r["date"], r["contract"]), {}); P = [(m, *[v / e for v in B[m]]) for m in sorted(B) if t < m < 960]
    if not P: continue
    s = 1 if r["side"].startswith("C") else -1; near = {x["n"] for x in tp[r["date"], s] if x["m"] + 5 <= t <= x["m"] + 15}
    Z.append(dict(d=r["date"], t=t, root=r["contract"][:3], near=near, a=go(P, t, [(6, 3), (2.5, 1)]), b=go(P, t, [(6, 3), (2.5, 1.5)]), mx=max(p[2] for p in P)))
print("\nREAL CONTRACTS (live 100% drop | 150% drop | reached +100% | +500%)")
def zr(n, g):
    if len(g) < 5: print(f"  n={len(g)} {n}"); return
    print(f"  n={len(g):3d} {S.mean(x['a'] for x in g)*100:+5.0f}% | {S.mean(x['b'] for x in g)*100:+5.0f}% | {sum(x['mx'] >= 2 for x in g)/len(g)*100:3.0f}% | {sum(x['mx'] >= 6 for x in g)/len(g)*100:3.0f}%  {n}")
for root in ("SPX", "SPY"):
    for nm, a, b in (("before 11:00", 0, 660), ("11:00 to 13:29", 660, 810), ("13:30 on", 810, 960)):
        g = [z for z in Z if z["root"] == root and a <= z["t"] < b]
        zr(f"{root} {nm}: after an EMA tap", [z for z in g if z["near"]]); zr(f"{root} {nm}: no tap", [z for z in g if not z["near"]]); zr(f"{root} {nm}: 200 tap", [z for z in g if 200 in z["near"]])
