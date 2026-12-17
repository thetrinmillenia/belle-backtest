"""Titi, Dec 17: last hour, price in premium and the highs not getting broken = puts (mirror: discount, lows hold = calls). SPY 1m sip, ~2.9 years. No orders."""
import os, time, collections, datetime as dt, statistics as S, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York")
H = {"APCA-API-KEY-ID": os.environ.get("ALPACA_KEY_ID") or os.environ.get("ALPACA_KEY", ""), "APCA-API-SECRET-KEY": os.environ.get("ALPACA_SECRET_KEY") or os.environ.get("ALPACA_SECRET", "")}
D = collections.defaultdict(dict); tok = None
while True:
    p = dict(timeframe="1Min", feed="sip", start="2024-01-02T14:30:00Z", end="2026-12-16T21:00:00Z", limit=10000)
    if tok: p["page_token"] = tok
    for i in range(30):
        r = requests.get("https://data.alpaca.markets/v2/stocks/SPY/bars", headers=H, params=p, timeout=60)
        if r.status_code == 200: break
        time.sleep(6)
    r.raise_for_status(); j = r.json()
    for y in j.get("bars") or []:
        t = dt.datetime.fromisoformat(y["t"].replace("Z", "+00:00")).astimezone(ET); m = t.hour * 60 + t.minute
        if 240 <= m < 1200: D[t.date().isoformat()][m] = (y["h"], y["l"], y["c"], y["o"])
    tok = j.get("next_page_token")
    if not tok: break
    time.sleep(.4)
E, _e = {}, {13: None, 50: None}
for _d in sorted(D):
    for _m in sorted(D[_d]):
        if (_m + 1) % 5 == 0:
            c = D[_d][_m][2]
            for n_ in _e: _e[n_] = c if _e[n_] is None else _e[n_] + (c - _e[n_]) * 2 / (n_ + 1)
            E[_d, _m] = (_e[13], _e[50])
D = {d: {m: b for m, b in v.items() if 570 <= m < 960} for d, v in D.items()}
days = [d for d in sorted(D) if len(D[d]) > 380 and 959 in D[d]]
print("DAYS", len(days), days[0], days[-1]); cut = days[len(days) * 2 // 3]
def feats(d, m):
    B = D[d]; pre = [(k, B[k]) for k in sorted(B) if k < m]
    hi, lo = max(b[0] for _, b in pre), min(b[1] for _, b in pre); px = pre[-1][1][2]
    pos = (px - lo) / (hi - lo) if hi > lo else .5
    tol = px * .0005   # about 0.35 on SPY, 3.5 SPX
    hk = min(k for k, b in pre if b[0] >= hi - 1e-9); lk = min(k for k, b in pre if b[1] <= lo + 1e-9)
    def taps(side):
        g, last = 0, -99
        for k, b in pre:
            if k < m - 90: continue
            if (b[0] >= hi - tol) if side > 0 else (b[1] <= lo + tol):
                if k - last >= 5: g += 1
                last = k
        return g
    e13, e50 = E.get((d, m - 1), (px, px))
    return dict(e13=e13, e50=e50, px=px, pos=pos, ha=m - hk, la=m - lk, ht=taps(1), lt=taps(-1), hi=hi, lo=lo)
def res(d, m, s):
    """s=-1 puts, 1 calls: (points SPY at 15:59, best points on the way)"""
    B = D[d]; px = B[m][3] if m in B else None
    if px is None: return None
    post = [B[k] for k in sorted(B) if k >= m]
    return (post[-1][2] - px) * s / px * 700, max(((b[1] if s < 0 else b[0]) - px) * s for b in post) / px * 700
def row(n, v):
    v = [x for x in v if x[1]]
    if len(v) < 5: print(f"  n={len(v):3d}  {n}"); return
    f = lambda q: f"{sum(x[1][0] > 0 for x in q)/len(q)*100:3.0f}% {S.mean(x[1][0] for x in q):+.2f}" if q else "-"
    print(f"  n={len(v):3d} right {f(v)} | older {f([x for x in v if x[0] < cut])} | newer {f([x for x in v if x[0] >= cut])} | ran 1.0+ {sum(x[1][1] >= 1 for x in v)/len(v)*100:3.0f}%  2.0+ {sum(x[1][1] >= 2 for x in v)/len(v)*100:3.0f}%  {n}")
for m in (900, 930, 945, 950):
    F = {d: feats(d, m) for d in days}
    print(f"\n{m//60}:{m%60:02d} ET  (SPY at 700, held to 15:59; newer since {cut})")
    for nm, c in (("highs hold 2+ taps, top 30%", lambda f: f["pos"] >= .7 and f["ht"] >= 2), ("highs hold, premium, UNDER 13 EMA", lambda f: f["pos"] >= .5 and f["ht"] >= 2 and f["px"] < f["e13"]),
                  ("highs hold, premium, above 13 EMA", lambda f: f["pos"] >= .5 and f["ht"] >= 2 and f["px"] >= f["e13"]),
                  ("highs hold, premium, UNDER 13 and 50", lambda f: f["pos"] >= .5 and f["ht"] >= 2 and f["px"] < min(f["e13"], f["e50"])),
                  ("premium, UNDER 13", lambda f: f["pos"] >= .5 and f["px"] < f["e13"]), ("premium, UNDER 13 and 50", lambda f: f["pos"] >= .5 and f["px"] < min(f["e13"], f["e50"])), ("under 13 and 50, any", lambda f: f["px"] < min(f["e13"], f["e50"]))):
        row("PUTS " + nm, [(d, res(d, m, -1)) for d in days if c(F[d])])
