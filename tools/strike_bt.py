"""Titi, Dec 17: is Penny's strike a good target? How often price reaches it, how close the day's extreme lands, and the GEX walls. No orders."""
src = open("tools/keep_bt.py").read().split("\nL = [(6, 3)")[0].replace("def path(d, c, t, e)", "def path(d, c, t, e)")
exec(src)
q = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/%5EGSPC", params={"interval": "1d", "range": "6mo"}, headers={"User-Agent": "Mozilla/5.0"}, timeout=30).json()["chart"]["result"][0]
GX = {dt.datetime.fromtimestamp(t, ET).date().isoformat(): c for t, c in zip(q["timestamp"], q["indicators"]["quote"][0]["close"]) if c}
Z = []
for x in X:
    B = M[x["d"]]; post = [(m, B[m]) for m in sorted(B) if m > x["t"]]
    if not post or x["d"] not in GX: continue
    rt = GX[x["d"]] / B[max(B)][2] if x["root"] == "SPX" else 1; k = int(x["c"][-8:]) / 1000 / rt; s = x["s"]; px = [B[m][2] for m in sorted(B) if m <= x["t"]][-1]
    ext = max(b[0] for _, b in post) if s > 0 else min(b[1] for _, b in post); hit = next((m for m, b in post if (b[0] >= k if s > 0 else b[1] <= k)), None)
    Z.append(dict(x, k=k, px=px, dist=(k - px) * s * 10, past=(ext - k) * s * 10, hit=hit, mx=max(p[2] for p in x["P"])))
print("START", len(Z), "trades (distances in SPX points)")
def row(n, g):
    if len(g) < 6: print(" ", n, len(g)); return
    h = [x for x in g if x["hit"]]
    print(f"  {n}: n={len(g)} | strike {S.median(x['dist'] for x in g):.0f} pts away | price REACHED it {len(h)/len(g)*100:.0f}%" + (f", usual time {S.median(x['hit']-x['t'] for x in h):.0f} min | then ran {S.median(x['past'] for x in h):.0f} pts past it, best gain +{(S.median(x['mx'] for x in h)-1)*100:.0f}%" if h else "") + f" | top/bottom landed within 10 pts of it {sum(abs(x['past'])<=10 for x in g)/len(g)*100:.0f}%, within 5: {sum(abs(x['past'])<=5 for x in g)/len(g)*100:.0f}% | not reached: best gain +{(S.median([x['mx'] for x in g if not x['hit']] or [1])-1)*100:.0f}%")
for root in ("SPY", "SPX"):
    for n, a, b in (("before 11:00", 0, 660), ("11:00 to 13:29", 660, 810), ("13:30 on", 810, 960)): row(f"{root} {n}", [x for x in Z if x["root"] == root and a <= x["t"] < b])
print("GEX call/put walls, SPY (the morning list for that day)")
rows = [r for r in csv.DictReader(open("results/gex_log.csv")) if r["sym"] == "SPY"]; seen = {}
for r in rows: seen[r["day"]] = r
for d, r in seen.items():
    if d not in M: continue
    B = M[d]; hi, lo, o = max(b[0] for b in B.values()), min(b[1] for b in B.values()), B[min(B)][2]
    print(f"  {d} high {hi:.2f} low {lo:.2f} | calls " + " ".join(f"{float(r[c]):g}{'*' if abs(hi-float(r[c]))<=.75 else ('hit' if lo<=float(r[c])<=hi else '-')}" for c in ("C1","C2","C3")) + " | puts " + " ".join(f"{float(r[c]):g}{'*' if abs(lo-float(r[c]))<=.75 else ('hit' if lo<=float(r[c])<=hi else '-')}" for c in ("P1","P2","P3")) + f" | HVL {float(r['hvl']):.1f}")
