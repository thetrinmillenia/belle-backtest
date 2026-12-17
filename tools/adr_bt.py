"""Titi, Dec 17: teach Max. The ADR sale on SPX (on / off) and on the SPY runner, real 1m option prices of every contract bought. No orders."""
src = open("tools/tier_bt.py").read().split("\ndef go(")[0]
exec(src)
UT = dt.timezone.utc
def spy(tf, a, b, feed="iex"):
    out, tok = [], None
    while True:
        p = dict(timeframe=tf, feed=feed, start=a.isoformat(), end=b.isoformat(), limit=10000)
        if tok: p["page_token"] = tok
        for i in range(20):
            r = requests.get("https://data.alpaca.markets/v2/stocks/SPY/bars", headers=H, params=p, timeout=60)
            if r.status_code == 200: break
            time.sleep(8)
        r.raise_for_status(); j = r.json()
        for y in j.get("bars") or []:
            t = dt.datetime.fromisoformat(y["t"].replace("Z", "+00:00")).astimezone(ET)
            if 570 <= t.hour * 60 + t.minute < 960: out.append((t.date().isoformat(), t.hour * 60 + t.minute, y["h"], y["l"], y["c"]))
        tok = j.get("next_page_token")
        if not tok: return out
d0, d1 = dt.date.fromisoformat(T[0]["d"]), dt.date.fromisoformat(max(x["d"] for x in T))
M = collections.defaultdict(dict)
for d, m, h, l, c in spy("1Min", dt.datetime.combine(d0 - dt.timedelta(days=25), dt.time(9, 30), ET), dt.datetime.combine(d1, dt.time(16, 0), ET)): M[d][m] = (h, l, c)
DS = sorted(M); RG = {d: max(v[0] for v in M[d].values()) - min(v[1] for v in M[d].values()) for d in DS}
def adr_min(x):
    """minute SPY reaches the ADR level after the fill, None = never, -1 = ADR already used at the fill (rule off)"""
    i = DS.index(x["d"]); A = S.mean(RG[d] for d in DS[max(0, i - 10):i]); B = M[x["d"]]
    pre = [B[m] for m in B if m <= x["t"]]
    if not pre: return None
    hi, lo = max(b[0] for b in pre), min(b[1] for b in pre)
    if hi - lo >= A: return -1
    for m in sorted(B):
        if m <= x["t"]: continue
        hi, lo = max(hi, B[m][0]), min(lo, B[m][1])
        if m - x["t"] >= 5 and ((x["side"].startswith("C") and B[m][0] >= lo + A) or (x["side"].startswith("P") and B[m][1] <= hi - A)): return m
    return None
def go(x, adr=None, after=None):
    """Live Take: 100 back from +150, 300 back from +500, 1,000%+. adr: 'sell' = all out at the level, number = only if up this multiple, after = tighter pullback once the level is hit"""
    P, best, a = x["P"], 1, x["adr"]; hit = False
    for i, (m, o, h, l, c) in enumerate(P):
        nxt = (P[i + 1][1] if i + 1 < len(P) else c) * .97 - 1
        if h >= 31: return 30
        best = max(best, h)
        if m - x["t"] < 5: continue
        if a and a > 0 and m >= a:
            hit = True
            if adr is not None and m == min(k[0] for k in P if k[0] >= a) and c >= adr: return nxt
        if best >= 11 and (c < 11 or c <= best - 1): return nxt
        b = 3 if best >= 6 else 1 if best >= 2.5 else None
        if hit and after and best >= 1.5: b = after
        if b and c <= best - b: return nxt
    return P[-1][4] * .97 - 1
def runner(x, adr=None, after=None):
    """SPY: 1 at +50, 1 at +100, the runner to the close, -70% stop, 1,000%+"""
    P, out, best, a, hit = x["P"], [], 1, x["adr"], False
    for i, (m, o, h, l, c) in enumerate(P):
        nxt = (P[i + 1][1] if i + 1 < len(P) else c) * .97 - 1
        best = max(best, h)
        if l <= .3 and len(out) < 3: return (sum(out) + (3 - len(out)) * -.72) / 3
        if m - x["t"] >= 5:
            if not out and h >= 1.5: out.append(.5)
            if len(out) == 1 and h >= 2: out.append(1.)
        if len(out) < 2: continue
        z = None
        if a and a > 0 and m >= a:
            if adr and not hit: z = nxt
            hit = True
        if best >= 11 and (c < 11 or c <= best - 1): z = nxt
        if hit and after and c <= best - after: z = nxt
        if z is not None: return (sum(out) + z) / 3
    return (sum(out) + (3 - len(out)) * (P[-1][4] * .97 - 1)) / 3
AM = [x for x in T if x["t"] < 810]
for x in AM: x["adr"] = adr_min(x)
days = sorted({x["d"] for x in AM}); cut = days[len(days) // 2]
def show(n, g, V):
    print(f"\n== {n} n={len(g)} (avg | 1st half | since {cut} | win | w/o best 3 | best)")
    for k, fn in V:
        v = [fn(x) for x in g]; h = [[y for y, x in zip(v, g) if (x["d"] < cut) == z] or [0] for z in (True, False)]
        print(f"{S.mean(v)*100:+5.0f}% | {S.mean(h[0])*100:+5.0f}% | {S.mean(h[1])*100:+5.0f}% | {sum(y>0 for y in v)/len(v)*100:3.0f}% | {S.mean(sorted(v)[:-3] or v)*100:+5.0f}% | {max(v)*100:+5.0f}%  {k}")
X = [("ADR sale ON (live)", lambda x: go(x, 0)), ("ADR sale OFF", lambda x: go(x)), ("ADR sale only if up 100%+", lambda x: go(x, 2)), ("ADR sale only if up 50%+", lambda x: go(x, 1.5)), ("at ADR: 50% pullback", lambda x: go(x, None, .5)), ("at ADR: 100% pullback", lambda x: go(x, None, 1))]
Y = [("runner holds (live)", runner), ("runner sold at ADR", lambda x: runner(x, 1)), ("runner at ADR: 50% pullback", lambda x: runner(x, None, .5)), ("runner at ADR: 100% pullback", lambda x: runner(x, None, 1))]
for root, V in (("SPX", X), ("SPY", Y)):
    g = [x for x in AM if x["root"] == root]; hit = [x for x in g if x["adr"] and x["adr"] > 0]
    print(root, "morning", len(g), "| ADR used at fill", sum(x["adr"] == -1 for x in g), "| level hit later", len(hit), "on", len({x["d"] for x in hit}), "days")
    show(root + " all morning", g, V)
    if hit: show(root + " only trades where the ADR level was hit", hit, V)
    for x in hit:
        p = [b for b in x["P"] if b[0] >= x["adr"]]
        if p: print(" ", x["d"], f"{x['t']//60}:{x['t']%60:02d}", x["side"], f"ADR hit {x['adr']//60}:{x['adr']%60:02d} at {(p[0][4]-1)*100:+.0f}%, best after {(max(b[2] for b in p)-1)*100:+.0f}%, close {(p[-1][4]-1)*100:+.0f}%")
