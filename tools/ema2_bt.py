"""Titi, Dec 17: her three EMAs (14 / 50 / 200). ES 1m today and this week, then SPY 1m and 5m over 3 years, then the real contracts. No orders."""
src = open("tools/tier_bt.py").read().split("\nT = []")[0]
exec(src)
NS = (14, 50, 200); hm = lambda m: f"{m//60}:{m%60:02d}"
def emas(rows):
    e = {n: None for n in NS}; out = []
    for k, o, h, l, c in rows:
        for n in NS: e[n] = c if e[n] is None else e[n] + (c - e[n]) * 2 / (n + 1)
        out.append((k, o, h, l, c, e[14], e[50], e[200]))
    return out
EI = {14: 5, 50: 6, 200: 7}
stack = lambda x: 1 if x[5] > x[6] > x[7] else -1 if x[5] < x[6] < x[7] else 0
def yh(iv, rg):
    for i in range(5):
        r = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/ES%3DF", params={"interval": iv, "range": rg}, headers={"User-Agent": "Mozilla/5.0"}, timeout=20)
        if r.status_code == 200: break
        time.sleep(4)
    q = r.json()["chart"]["result"][0]; b = q["indicators"]["quote"][0]; rows = []
    for ts, o, h, l, c in zip(q["timestamp"], b["open"], b["high"], b["low"], b["close"]):
        if None in (o, h, l, c): continue
        t = dt.datetime.fromtimestamp(ts, ET); rows.append(((t.date().isoformat(), t.hour * 60 + t.minute), o, h, l, c))
    return rows
E5 = emas(yh("5m", "1mo")); E1 = emas(yh("1m", "7d"))
tr5 = {}   # (day, minute of a closed 5m) -> trend side so far (stacked 90% since 10:00)
def trend_map(F):
    out, cur, n, k = {}, None, 0, {1: 0, -1: 0}
    for x in F:
        d, m = x[0]
        if not 600 <= m < 960: continue
        if d != cur: cur, n, k = d, 0, {1: 0, -1: 0}
        n += 1; s = stack(x)
        if s: k[s] += 1
        out[d, m + 5] = 1 if n >= 6 and k[1] >= .9 * n else -1 if n >= 6 and k[-1] >= .9 * n else 0
    return out
def taps(F, i0, i1, tol, t0, cool):
    """came from the trade side, wick reached the EMA, closed back on the side"""
    last, out = {}, []
    for i in range(max(i0, 1), i1):
        x, p = F[i], F[i - 1]; m = x[0][1]
        if not t0 <= m < 955: continue
        for n in NS:
            j = EI[n]
            for s in (1, -1):
                if (p[4] - p[j]) * s > 0 and (x[3] <= x[j] + tol if s > 0 else x[2] >= x[j] - tol) and (x[4] - x[j]) * s >= 0:
                    if i - last.get((n, s), -99) > cool: out.append((m, n, s, i))
                    last[n, s] = i
    return out
def idx(F):
    o = {}
    for i, x in enumerate(F): o.setdefault(x[0][0], [i, i])[1] = i
    return o
TM = trend_map(E5); I1 = idx(E1)
print("ES 1m days", sorted(I1)[0], "to", sorted(I1)[-1], "candles", len(E1))
def after(F, i, s, d, n30, k=1):
    post = []
    for z in F[i + 1:i + 400]:
        if z[0][0] != d or z[0][1] >= 960: break
        post.append(z)
    if not post: return None
    px = post[0][1]; up = lambda q: max((z[2] - px) if s > 0 else (px - z[3]) for z in q) * k; dn = lambda q: max((px - z[3]) if s > 0 else (z[2] - px) for z in q) * k
    f10 = 0
    for z in post[:n30]:
        a, b = ((z[2] - px) if s > 0 else (px - z[3])) * k, ((px - z[3]) if s > 0 else (z[2] - px)) * k
        if b >= 5: f10 = -1; break
        if a >= 10: f10 = 1; break
    return dict(px=px, b30=up(post[:n30]), w30=dn(post[:n30]), b=up(post), w=dn(post), r30=(post[min(n30, len(post)) - 1][4] - px) * s * k, r=(post[-1][4] - px) * s * k, f=f10)
td = "2026-12-17"
print("\nES 1m TODAY (ES points, 10 min between taps of the same EMA)")
for m, n, s, i in taps(E1, I1[td][0], I1[td][1] + 1, .5, 571, 10):
    a = after(E1, i, s, td, 30); T5 = TM.get((td, m - m % 5), 0)
    if a and (n == 200 or s == 1): print(f"  {hm(m)} {n} EMA {E1[i][EI[n]]:.2f} {'CALLS' if s > 0 else 'PUTS '} in {a['px']:.2f} | 30m best +{a['b30']:.1f} against -{a['w30']:.1f} | to 15:59 best +{a['b']:.1f} against -{a['w']:.1f} ended {a['r']:+.1f}{' | 1m stacked' if stack(E1[i]) == s else ''}{' | trend day' if T5 == s else ''}")
sm = collections.defaultdict(list); wk = collections.defaultdict(list)
for d in sorted(I1):
    for m, n, s, i in taps(E1, I1[d][0], I1[d][1] + 1, .5, 571, 10):
        a = after(E1, i, s, d, 30)
        if a:
            a["tr"] = TM.get((d, m - m % 5), 0) == s; wk[n].append(a)
            if n == 200: sm[d].append((m, s, a))
            if d == td: sm["today", n, s].append(a)
f = lambda v: f"n={len(v)} | right after 30m {sum(x['r30']>0 for x in v)/len(v)*100:.0f}%, by 15:59 {sum(x['r']>0 for x in v)/len(v)*100:.0f}% | +10 before -5: {sum(x['f']==1 for x in v)/len(v)*100:.0f}%, -5 first: {sum(x['f']==-1 for x in v)/len(v)*100:.0f}% | 30m best +{S.mean(x['b30'] for x in v):.1f} against -{S.mean(x['w30'] for x in v):.1f} | 30m avg {S.mean(x['r30'] for x in v):+.1f}" if v else "none"
print("\nToday by EMA:"); [print(f"  {n} {'calls' if s > 0 else 'puts'}: {f(sm['today', n, s])}") for n in NS for s in (1, -1)]
print("\nAll ES 1m days:"); [print(f"  {n} all: {f(wk[n])}\n  {n} with the 5m trend day: {f([x for x in wk[n] if x['tr']])}") for n in NS]
print("\n200 EMA ES 1m taps by day:")
for d in sorted(I1):
    if sm[d]: print(" ", d, " ; ".join(f"{hm(m)} {'C' if s > 0 else 'P'} +{a['b30']:.0f}/-{a['w30']:.0f}" for m, s, a in sm[d]))
def spy(tf, a, b):
    out, tok = [], None
    while True:
        p = dict(timeframe=tf, feed="sip", start=a, end=b, limit=10000)
        if tok: p["page_token"] = tok
        for i in range(40):
            r = requests.get("https://data.alpaca.markets/v2/stocks/SPY/bars", headers=H, params=p, timeout=60)
            if r.status_code == 200: break
            time.sleep(6)
        r.raise_for_status(); j = r.json()
        for y in j.get("bars") or []:
            t = dt.datetime.fromisoformat(y["t"].replace("Z", "+00:00")).astimezone(ET); out.append(((t.date().isoformat(), t.hour * 60 + t.minute), y["o"], y["h"], y["l"], y["c"]))
        tok = j.get("next_page_token")
        if not tok: return out
A5 = emas(spy("5Min", "2024-01-02T09:00:00Z", "2026-12-17T21:00:00Z")); TS = trend_map(A5); A1 = emas(spy("1Min", "2024-01-02T09:00:00Z", "2026-12-17T21:00:00Z"))
def hist(F, name, n30, t0, cool):
    J = idx(F); days = sorted(J)[10:]; cut = days[len(days) * 2 // 3]; EV = []
    for d in days:
        seen = collections.Counter()
        px0 = F[J[d][0]][4]; k = 7000 / px0
        for m, n, s, i in taps(F, J[d][0], J[d][1] + 1, px0 * .00007, t0, cool):
            a = after(F, i, s, d, n30, k)
            if not a: continue
            seen[n, s] += 1; a.update(d=d, m=m, n=n, s=s, st=stack(F[i]) == s, tr=TS.get((d, m - m % 5), 0) == s, ag=TS.get((d, m - m % 5), 0) == -s, no=seen[n, s]); EV.append(a)
    print(f"\n{name}: SPY in SPX points, newer since {cut}")
    def row(nm, v):
        if len(v) < 15: print(f"  n={len(v):5d} {nm}"); return
        nw = [x for x in v if x["d"] >= cut]; w = lambda q, z: f"{sum(x[z] > 0 for x in q)/len(q)*100:3.0f}%" if q else " - "
        print(f"  n={len(v):5d} 30m {w(v,'r30')} (newer {w(nw,'r30')}) avg {S.mean(x['r30'] for x in v):+4.1f} | 15:59 {w(v,'r')} (newer {w(nw,'r')}) | +10 before -5 {sum(x['f']==1 for x in v)/len(v)*100:3.0f}% (newer {sum(x['f']==1 for x in nw)/max(1,len(nw))*100:.0f}%) vs -5 first {sum(x['f']==-1 for x in v)/len(v)*100:3.0f}%  {nm}")
    for n in NS:
        g = [x for x in EV if x["n"] == n]; row(f"{n} every tap", g); row(f"{n} with the trend day", [x for x in g if x["tr"]]); row(f"{n} trend day, first tap", [x for x in g if x["tr"] and x["no"] == 1])
        row(f"{n} trend day, before 11:30", [x for x in g if x["tr"] and x["m"] < 690]); row(f"{n} trend day, 11:30 to 13:59", [x for x in g if x["tr"] and 690 <= x["m"] < 840]); row(f"{n} trend day, 14:00 on", [x for x in g if x["tr"] and x["m"] >= 840]); row(f"{n} against the trend day", [x for x in g if x["ag"]])
    return EV
H1 = hist(A1, "1 MINUTE", 30, 571, 10); H5 = hist(A5, "5 MINUTE", 6, 575, 3)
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
print("\nREAL CONTRACTS (live | 150% drop | reached +100%)")
for nm, EV, w in (("1m", H1, 6), ("5m", H5, 15)):
    tp = collections.defaultdict(list)
    for x in EV: tp[x["d"], x["s"]].append(x)
    Z = []
    for r in R:
        t, e = mm(r["time_et"]), float(r["entry"]); B = BARS.get((r["date"], r["contract"]), {}); P = [(m, *[v / e for v in B[m]]) for m in sorted(B) if t < m < 960]
        if not P: continue
        s = 1 if r["side"].startswith("C") else -1; near = {x["n"] for x in tp[r["date"], s] if 0 <= t - x["m"] <= w}
        Z.append((r["contract"][:3], t, near, go(P, t, [(6, 3), (2.5, 1)]), go(P, t, [(6, 3), (2.5, 1.5)]), max(p[2] for p in P)))
    for root in ("SPX", "SPY"):
        for lab, c in (("14 tap", lambda q: 14 in q), ("50 tap", lambda q: 50 in q), ("200 tap", lambda q: 200 in q), ("no tap", lambda q: not q)):
            g = [z for z in Z if z[0] == root and c(z[2])]
            if len(g) > 4: print(f"  {root} {nm} {lab}: n={len(g)} {S.mean(z[3] for z in g)*100:+.0f}% | {S.mean(z[4] for z in g)*100:+.0f}% | {sum(z[5] >= 2 for z in g)/len(g)*100:.0f}%")
