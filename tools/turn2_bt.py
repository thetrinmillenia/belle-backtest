"""Titi, Dec 17: last hour, calls in premium, equal highs not getting broken, then it turns = Max sells the calls (mirror for puts). Real 1m prices of SPX contracts bought 14:00 ET on. No orders."""
src = open("tools/tier_bt.py").read().split("\ndef go(")[0]
exec(src)
def spy(a, b):
    out, tok = [], None
    while True:
        p = dict(timeframe="1Min", feed="sip", start=a.isoformat(), end=b.isoformat(), limit=10000)
        if tok: p["page_token"] = tok
        for i in range(30):
            r = requests.get("https://data.alpaca.markets/v2/stocks/SPY/bars", headers=H, params=p, timeout=60)
            if r.status_code == 200: break
            time.sleep(6)
        r.raise_for_status(); j = r.json()
        for y in j.get("bars") or []:
            t = dt.datetime.fromisoformat(y["t"].replace("Z", "+00:00")).astimezone(ET); m = t.hour * 60 + t.minute
            if 240 <= m < 1200: out.append((t.date().isoformat(), m, y["h"], y["l"], y["c"]))
        tok = j.get("next_page_token")
        if not tok: return out
M = collections.defaultdict(dict)
for d, m, h, l, c in spy(dt.datetime.combine(dt.date.fromisoformat(T[0]["d"]), dt.time(9, 30), ET), dt.datetime.combine(dt.date.fromisoformat(max(x["d"] for x in T)), dt.time(16, 0), ET)): M[d][m] = (h, l, c)
E = {}
_e = {13: None, 50: None}
for _d in sorted(M):
    for _m in sorted(M[_d]):
        if (_m + 1) % 5 == 0 or _m == max(M[_d]):
            c = M[_d][_m][2]
            for n in _e: _e[n] = c if _e[n] is None else _e[n] + (c - _e[n]) * 2 / (n + 1)
            E[_d, _m] = (_e[13], _e[50])
M = {d: {m: b for m, b in v.items() if 570 <= m < 960} for d, v in M.items()}
def turn(x, start, taps, off, pos, ema=0):
    """first minute (a 5m close) where the highs held and price is off them, against the trade"""
    B, s = M[x["d"]], 1 if x["side"].startswith("C") else -1
    for k in range(max(start, x["t"] + 5), 959):
        if (k + 1) % 5: continue
        pre = [(q, B[q]) for q in sorted(B) if q <= k]
        hi, lo = max(b[0] for _, b in pre), min(b[1] for _, b in pre); px = pre[-1][1][2]; tol = px * .0005
        ext = hi if s > 0 else lo
        if ((px - lo) if s > 0 else (hi - px)) / (hi - lo) < pos: continue
        e13, e50 = E.get((x["d"], k), (px, px))
        if ema >= 1 and (px - e13) * s >= 0: continue
        if ema >= 2 and (px - e50) * s >= 0: continue
        g, last = 0, -99
        for q, b in pre:
            if q >= k - 90 and ((b[0] >= hi - tol) if s > 0 else (b[1] <= lo + tol)):
                if q - last >= 5: g += 1
                last = q
        if g >= taps and (ext - px) * s >= px * off: return k + 1
    return None
def go(x, tm=None, minup=None):
    P, best, lb = x["P"], 1, 0
    for i, (m, o, h, l, c) in enumerate(P):
        nxt = (P[i + 1][1] if i + 1 < len(P) else c) * .97 - 1
        if h >= 31: return 30
        best = max(best, h)
        if m - x["t"] < 5: continue
        if tm and m >= tm and (minup is None or c >= minup): return nxt
        if best >= 11 and (c < 11 or c <= best - 1): return nxt
        b = 3 if best >= 6 else 1 if best >= 2.5 else None
        if b and c <= best - b: return nxt
        if m >= 950:
            lb = max(lb, h)
            if lb >= 2 and c <= lb - (3 if lb >= 6 else 1): return nxt
    return P[-1][4] * .97 - 1
g = [x for x in T if x["root"] == "SPX" and x["t"] >= 840]; ds = sorted({x["d"] for x in g}); cut = ds[len(ds) // 2]
print("late SPX", len(g), "days", len(ds), "newer since", cut)
def line(n, v, g):
    h = [[a for a, x in zip(v, g) if (x["d"] < cut) == z] or [0] for z in (True, False)]
    print(f"{S.mean(v)*100:+5.0f}% | {S.mean(h[0])*100:+5.0f}% | {S.mean(h[1])*100:+5.0f}% | win {sum(a>0 for a in v)/len(v)*100:3.0f}% | w/o best 3 {S.mean(sorted(v)[:-3])*100:+5.0f}%  {n}")
line("Max today (live)", [go(x) for x in g], g)
for st in (900, 915):
    for nm, tp, off, pos, em in (("5 pts off the high", 2, .0007, .5, 0), ("under the 13 EMA", 2, 0, .5, 1), ("5 pts off + under the 13 EMA", 2, .0007, .5, 1), ("under 13 and 50 EMA", 2, 0, .5, 2),
                                 ("under the 13 EMA, no tap rule", 0, 0, 0, 1), ("under 13 and 50, no tap rule", 0, 0, 0, 2)):
        t = {id(x): turn(x, st, tp, off, pos, em) for x in g}; hit = [x for x in g if t[id(x)]]
        line(f"from {st//60}:{st%60:02d}: {'highs hold, ' if tp else ''}{nm}", [go(x, t[id(x)]) for x in g], g)
        if len(hit) > 2:
            a, b = [go(x) for x in hit], [go(x, t[id(x)]) for x in hit]
            print(f"      only the {len(hit)} that turned ({len({x['d'] for x in hit})} days): live {S.mean(a)*100:+.0f}% -> {S.mean(b)*100:+.0f}%, better {sum(q>p+.02 for p,q in zip(a,b))}, worse {sum(q<p-.02 for p,q in zip(a,b))}")
