"""Titi, Dec 17: the first low or high of the day. Low prints first in the first hour = calls, high first = puts. Nothing else. No orders."""
src = open("tools/ib50_bt.py").read().split("cut = days[len(days) * 2 // 3]")[0]
exec(src)
q = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/%5EGSPC", params={"interval": "1d", "range": "2y"}, headers={"User-Agent": "Mozilla/5.0"}, timeout=30).json()["chart"]["result"][0]
GX = {dt.datetime.fromtimestamp(t, ET).date().isoformat(): c for t, c in zip(q["timestamp"], q["indicators"]["quote"][0]["close"]) if c}
occ = lambda d, root, cp, k: f"{root}{d[2:4]}{d[5:7]}{d[8:10]}{cp}{int(round(k*1000)):08d}"
def read(d, end=630): return ib(D["SPY"][d], end)[3]
print("START", len(days), "days")
print("\nA) IS THE READ RIGHT? SPY 10:30 to 15:59, in SPX points")
for end, nm in ((630, "first hour (to 10:30)"), (600, "first 30 min (to 10:00)")):
    v = []
    for d in days:
        s = read(d, end); B = D["SPY"][d]
        if not s: continue
        px = B[end][0]; k = 7000 / px; post = [B[m] for m in sorted(B) if m >= end]
        v.append(dict(d=d, r=(post[-1][3] - px) * s * k, b=max(((x[1] - px) if s > 0 else (px - x[2])) for x in post) * k, w=max(((px - x[2]) if s > 0 else (x[1] - px)) for x in post) * k))
    cutd = "2025-12-26"
    print(f"  {nm}: {len(v)} days | right by 15:59 {sum(x['r']>0 for x in v)/len(v)*100:.0f}% (since Dec 26 2025: {sum(x['r']>0 for x in v if x['d']>=cutd)/max(1,sum(x['d']>=cutd for x in v))*100:.0f}%) | avg {S.mean(x['r'] for x in v):+.1f} pts | moved 20+ its way {sum(x['b']>=20 for x in v)/len(v)*100:.0f}%, 20+ against {sum(x['w']>=20 for x in v)/len(v)*100:.0f}%")
print("\nB) BUY AT 10:30 WITH THE READ, Penny style contract, Max's rule. Jun 2025 to Dec 17 2026, real 0DTE prices")
R = []
for d in [d for d in days if d >= "2025-06-01"]:
    s = read(d)
    if not s or d not in GX: continue
    cp = "C" if s > 0 else "P"; B = D["SPY"][d]; spy = B[630][0]; spx = spy * GX[d] / B[959][3]
    syms = {("SPY", o): occ(d, "SPY", cp, round(spy) + o * s) for o in (1, 2, 3, 4, 5)}
    syms.update({("SPX", o): occ(d, "SPXW", cp, round(spx / 5) * 5 + o * s) for o in (20, 30, 40, 50, 60, 70)})
    j = get("https://data.alpaca.markets/v1beta1/options/bars", dict(symbols=",".join(syms.values()), timeframe="1Min", start=f"{d}T15:29:00Z", end=f"{d}T21:00:00Z", limit=10000))
    bb = {}
    for sy, b in (j.get("bars") or {}).items():
        for y in b:
            t = dt.datetime.fromisoformat(y["t"].replace("Z", "+00:00")).astimezone(ET); bb.setdefault(sy, {})[t.hour * 60 + t.minute] = (y["o"], y["h"], y["l"], y["c"])
    for root, band in (("SPY", (.19, .60)), ("SPX", (.70, 2.50))):
        c = [(o, sy) for (r_, o), sy in sorted(syms.items()) if r_ == root and 630 in bb.get(sy, {}) and band[0] <= bb[sy][630][0] <= band[1]]
        if not c: continue
        o, sy = c[0]; b = bb[sy]; e = b[630][0]; P = [(m, *[v / e for v in b[m]]) for m in sorted(b) if m >= 630]
        best, out = 1, None
        for i, (m, op, h, l, cl) in enumerate(P):
            nx = (P[i + 1][1] if i + 1 < len(P) else cl) * .97 - 1; best = max(best, h)
            if m < 635: continue
            if best >= 11 and (cl < 11 or cl <= best - 1): out = nx; break
            if best >= 2.5 and cl <= best - (3 if best >= 6 else 1): out = nx; break
        R.append(dict(d=d, root=root, s=s, e=e, g=out if out is not None else P[-1][4] * .97 - 1, cl=P[-1][4] * .97 - 1, mx=max(p[2] for p in P), wd=dt.date.fromisoformat(d).weekday()))
def row(n, g):
    if len(g) < 6: print(f"  {n}: n={len(g)}"); return
    a = [x for x in g if x["d"] < "2026-04-01"]; b = [x for x in g if x["d"] >= "2026-04-01"]; f = lambda q: f"{S.mean(x['g'] for x in q)*100:+.0f}%" if q else "-"
    print(f"  {n}: n={len(g)} paid ${S.median(x['e'] for x in g)*100*(3 if g[0]['root']=='SPY' else 1):.0f} | Max's rule {f(g)} (to Mar {f(a)}, Apr on {f(b)}) won {sum(x['g']>0 for x in g)/len(g)*100:.0f}% | held to close {S.mean(x['cl'] for x in g)*100:+.0f}% | +100% {sum(x['mx']>=2 for x in g)/len(g)*100:.0f}% +500% {sum(x['mx']>=6 for x in g)/len(g)*100:.0f}% 1,000% {sum(x['mx']>=11 for x in g)}")
for root in ("SPX", "SPY"):
    g = [x for x in R if x["root"] == root]; row(f"{root} every read", g); row(f"{root}   low first = CALLS", [x for x in g if x["s"] > 0]); row(f"{root}   high first = PUTS", [x for x in g if x["s"] < 0])
print("\nC) OUR BOT TRADES since Oct 20, with vs against the first low or high (SPY), kept = what we sold at")
Z = []
for r in csv.DictReader(open("results/peaks.csv")):
    if not int(r["qty"] or 0) or not r["side"] or not r["sold"] or r["date"] not in D["SPY"]: continue
    t = int(r["time_et"][:2]) * 60 + int(r["time_et"][3:5]); d = r["date"]; s = 1 if r["side"].startswith("C") else -1
    rd = read(d, 630) if t >= 630 else read(d, t)
    Z.append(dict(d=d, t=t, root=r["contract"][:3], w=rd == s, g=float(r["sold"]) / float(r["entry"]) - 1, pk=float(r["peak"] or 0) / float(r["entry"])))
def zr(n, g):
    if len(g) < 5: print(f"  {n}: n={len(g)}"); return
    print(f"  {n}: n={len(g)} | won {sum(x['g']>0 for x in g)/len(g)*100:.0f}% | kept {S.mean(x['g'] for x in g)*100:+.0f}% | +100% {sum(x['pk']>=2 for x in g)/len(g)*100:.0f}% +500% {sum(x['pk']>=6 for x in g)/len(g)*100:.0f}%")
for root in ("SPX", "SPY"):
    for nm, a, b in (("before 10:30 (read so far)", 0, 630), ("10:30 to 13:59", 630, 840), ("14:00 on", 840, 960)):
        g = [x for x in Z if x["root"] == root and a <= x["t"] < b]; zr(f"{root} {nm} WITH", [x for x in g if x["w"]]); zr(f"{root} {nm} AGAINST", [x for x in g if not x["w"]])
