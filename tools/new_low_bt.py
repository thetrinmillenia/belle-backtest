"""Titi, Dec 16: new low of day, then a 5m close back above the old low (+PDC/PDL, +HVL). SPY 5m, about 700 days. No orders."""
import sys, os, time, datetime as dt, bisect, statistics as S
sys.path.insert(0, 'bots')
import requests
_g = requests.get
def get(*a, **k):
    for i in range(8):
        try:
            r = _g(*a, **k)
            if r.status_code == 200: return r
        except Exception: pass
        time.sleep(5 + 5 * i)
    return r
requests.get = get
import gex_dash as G
ET = G.ET
t0, t1 = dt.date(2024, 2, 20), dt.date(2026, 12, 16)
B, tok = {}, None
while True:
    p = {"timeframe": "5Min", "feed": "sip", "start": "2024-01-15", "end": "2026-12-16T20:59:00Z", "limit": 10000, "adjustment": "raw"}
    if tok: p["page_token"] = tok
    j = get(G.DATA + "/v2/stocks/SPY/bars", headers=G.H, params=p, timeout=60).json()
    for x in j.get("bars") or []:
        t = dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00")).astimezone(ET)
        m = t.hour * 60 + t.minute
        if 570 <= m < 960: B.setdefault(t.date(), []).append((m, x["o"], x["h"], x["l"], x["c"]))
    tok = j.get("next_page_token")
    if not tok: break
D = sorted(B)
print("days", len(D), D[0], D[-1], "bars today", len(B.get(t1, [])))
def sess(day, n):
    i = bisect.bisect_left(D, day)
    nx = D[i + 1] if i + 1 < len(D) else day + dt.timedelta(days=1)
    return D[max(0, i - n):i], True, nx
G.sessions = sess
G.stock_close = lambda s, d: B[d][-1][4]
def events(b, d):
    lo = lambda x: x[3] if d == 1 else -x[2]
    ext, et, pend, out = lo(b[0]), b[0][0], None, []
    for x in b[1:]:
        if lo(x) < ext:
            if pend is None and x[0] - et >= 15: pend = [ext, x[0], lo(x)]
            ext, et = lo(x), x[0]
        if pend:
            pend[2] = min(pend[2], lo(x))
            if x[4] * d > pend[0]:
                out.append((x[0] + 5, pend[0] * d, pend[2] * d, x[4])); pend = None
            elif x[0] + 5 - pend[1] >= 15: pend = None
    return out
def run(b, t, c, stop, d):
    best = 0; r = abs(c - stop); two = None
    for x in b:
        if x[0] < t: continue
        if ((x[3] if d == 1 else x[2]) - stop) * d < 0:
            return best, r, (two or 0), False
        best = max(best, ((x[2] if d == 1 else x[3]) - c) * d)
        if two is None and best >= 2 * r: two = 1
    return best, r, (two or 0), True
R = []; miss = 0
for day in D:
    if day < t0: continue
    i = D.index(day); pv = B[D[i - 1]]; b = B[day]
    if len(b) < 40: continue
    pdh, pdl, pdc = max(x[2] for x in pv), min(x[3] for x in pv), pv[-1][4]
    try:
        lv = G.levels("SPY", day); hvl = lv["hvl"] or None
    except BaseException as e:
        lv, hvl = None, None
    if hvl is None: miss += 1
    for d in (1, -1):
        for t, old, sw, c in events(b, d):
            if not 600 <= t <= 900: continue
            lev = [v for v in ((pdl, pdc) if d == 1 else (pdh, pdc)) if (sw - v) * d < 0 < (c - v) * d]
            h = None
            if hvl and (sw - hvl) * d < 0:      # swept on the wrong side of HVL: wait up to 60 min for the 5m close back through it
                for x in b:
                    if x[0] + 5 < t: continue
                    if x[0] + 5 > t + 60 or ((x[3] if d == 1 else x[2]) - sw) * d < 0: break
                    if (x[4] - hvl) * d > 0: h = (x[0] + 5, x[4]); break
            R.append((day, d, t, bool(lev), h, run(b, t, c, sw, d), run(b, h[0], h[1], sw, d) if h else None, hvl))
            if day >= dt.date(2026, 12, 10): print(day, "CALLS" if d == 1 else "PUTS", f"{t//60}:{t%60:02d}", "old %.2f sweep %.2f close %.2f" % (old, sw, c), "PDlevel" if lev else "", "HVL", hvl, h, R[-1][5])
print("no HVL days", miss)
def show(n, g, k):
    if len(g) < 1: print(n, 0); return
    v = [r[k] for r in g]
    print(f"{n:44s} n={len(v):4d} held {100*sum(x[3] for x in v)/len(v):3.0f}%  +$1 {100*sum(x[0]>=1 for x in v)/len(v):3.0f}%  +$2 {100*sum(x[0]>=2 for x in v)/len(v):3.0f}%  +$4 {100*sum(x[0]>=4 for x in v)/len(v):3.0f}%  2R first {100*sum(x[2] for x in v)/len(v):3.0f}%  risk {S.median(x[1] for x in v):.2f}")
for d, s in ((1, "CALLS"), (-1, "PUTS")):
    for w, a, z in (("am", 600, 750), ("pm", 751, 900)):
        g = [r for r in R if r[1] == d and a <= r[2] <= z]
        show(f"{s} {w} new extreme + close back", g, 5)
        show(f"{s} {w}  + PDC/PDL(PDH) swept and reclaimed", [r for r in g if r[3]], 5)
        show(f"{s} {w}  + HVL reclaimed in 60m (entry there)", [r for r in g if r[4]], 6)
        show(f"{s} {w}  + both (entry at HVL)", [r for r in g if r[3] and r[4]], 6)
        show(f"{s} {w}  + both (entry at first close back)", [r for r in g if r[3] and r[4]], 5)
        show(f"{s} {w}  no PD level", [r for r in g if not r[3]], 5)
