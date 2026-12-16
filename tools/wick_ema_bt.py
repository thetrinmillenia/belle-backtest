"""Entries off 5m wick rejections of the 14 / 50 EMA, with the trend (read only: no orders, no Discord). Paced slowly, the live bots share the limit.
D = one day of SPY 5m bars with the EMAs (04:00 ET on, like the overnight chart). G = one SPX contract ($0.70 to $2.50, nearest the money) bought at the open after
a signal (W, the first wick rejection of the window) or at the control time (N, first with-trend candle without a tag)."""
import datetime as dt, os, time, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); D = "https://data.alpaca.markets"
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
def get(path, p, multi=False):
    out, tok = {} if multi else [], None
    while True:
        for _ in range(12):
            time.sleep(.6); r = requests.get(D + path, headers=H, params=dict(p, limit=10000, **({"page_token": tok} if tok else {})), timeout=60)
            if r.status_code == 200: break
            time.sleep(8)
        j = r.json()
        if multi:
            for k, v in (j.get("bars") or {}).items(): out.setdefault(k, []).extend(v)
        else: out += j.get("bars") or []
        tok = j.get("next_page_token")
        if not tok: return out
et = lambda s: dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(ET)
days, e14, e50 = {}, None, None
for b in get("/v2/stocks/SPY/bars", {"timeframe": "5Min", "feed": "sip", "start": "2024-01-29T00:00:00Z", "end": "2026-12-16T00:00:00Z"}):
    t = et(b["t"]); m = t.hour * 60 + t.minute; c = b["c"]
    e14 = c if e14 is None else e14 + (c - e14) * 2 / 15; e50 = c if e50 is None else e50 + (c - e50) * 2 / 51
    if 570 <= m < 960: days.setdefault(t.date(), []).append((m, b["o"], b["h"], b["l"], c, e14, e50))
def signal(g, i):
    """(dir, ema) when bar i wicks the 14 or 50 EMA (as it stood before the bar) and closes back with the trend."""
    m, o, h, l, c, *_ = g[i]; a, z = g[i - 1][5], g[i - 1][6]; pc = g[i - 1][4]; d = 1 if a > z else -1; rg = h - l
    if rg <= 0: return None
    w = (min(o, c) - l if d == 1 else h - max(o, c)) / rg
    for nm, e in (("50", z), ("14", a)):
        if (pc - e) * d > 0 and ((l if d == 1 else h) - e) * d <= 0 < (c - e) * d and w >= .5: return d, nm
    return None
def control(g, i):
    m, o, h, l, c, *_ = g[i]; a, z = g[i - 1][5], g[i - 1][6]; d = 1 if a > z else -1
    return (d, "0") if ((l if d == 1 else h) - a) * d > 0 and (c - a) * d > 0 else None
for day, g in sorted(days.items(), reverse=True):
    if day < dt.date(2024, 2, 5) or len(g) < 78: continue
    print(f"D,{day}," + " ".join(f"{m}:{o:g}:{h:g}:{l:g}:{c:g}:{a:.3f}:{z:.3f}" for m, o, h, l, c, a, z in g), flush=True)
    if day < dt.date(2025, 3, 1): continue
    for win, lo, hi in (("AM", 600, 745), ("EOD", 865, 940)):
        for kind, f in (("W", signal), ("N", control)):
            s = next(((i, *x) for i in range(1, len(g)) if lo <= g[i][0] <= hi for x in [f(g, i)] if x), None)
            if not s: continue
            i, d, nm = s; m0 = g[i][0] + 5; k0 = round(g[i][4] * 10.03 / 5) * 5; cp = "C" if d == 1 else "P"
            at = lambda m: dt.datetime.combine(day, dt.time(m // 60, m % 60), ET).isoformat()
            B = get("/v1beta1/options/bars", {"symbols": ",".join(f"SPXW{day:%y%m%d}{cp}{int((k0 + d * j * 5) * 1000):08d}" for j in range(-2, 26)), "timeframe": "1Min", "start": at(m0), "end": at(958)}, True)
            c = [(b[0]["o"] + .05, k) for k, b in B.items() if et(b[0]["t"]).hour * 60 + et(b[0]["t"]).minute <= m0 + 1 and .7 <= b[0]["o"] + .05 <= 2.5]
            if c:
                e, k = max(c); print(f"G,{day},{win},{kind},{nm},{m0},{k[-9:]},{e:.2f}," + " ".join(f"{et(b['t']).hour * 60 + et(b['t']).minute}:{b['o']:g}:{b['h']:g}:{b['l']:g}:{b['c']:g}" for b in B[k]), flush=True)
