import os, requests, datetime as dt
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
for sy, t0, e in (("SPXW261217C07175000", 600, 1.95), ("SPXW261217C07185000", 645, 1.80), ("SPXW261217C07180000", 630, 2.35)):
    r = requests.get("https://data.alpaca.markets/v1beta1/options/bars", headers=H, params=dict(symbols=sy, timeframe="1Min", start="2026-12-17T14:30:00Z", end="2026-12-17T21:00:00Z", limit=10000), timeout=60)
    b = (r.json().get("bars") or {}).get(sy, []) if r.status_code == 200 else []
    print("CONTRACT", sy, "status", r.status_code, "bars", len(b), r.text[:120] if not b else "")
    B = {}
    for y in b:
        t = dt.datetime.fromisoformat(y["t"].replace("Z", "+00:00")).astimezone(ET); B[t.hour * 60 + t.minute] = (y["o"], y["h"], y["l"], y["c"])
    P = [(m, *B[m]) for m in sorted(B) if m > t0]
    if not P: continue
    hm = lambda m: f"{m//60}:{m%60:02d}"; best = 0; hit = next((m for m, o, h, l, c in P if h >= 11 * e), None); top = max(P, key=lambda x: x[2])
    pre = [x for x in P if not hit or x[0] < hit]; lo = min(pre, key=lambda x: x[3]); print(f"  bought {e} | low before the top {lo[3]} at {hm(lo[0])} ({(lo[3]/e-1)*100:+.0f}%) | +1,000% ({11*e:.2f}) first at {hm(hit) if hit else 'never'} | high {top[2]} at {hm(top[0])}")
    for dr, nm in ((1, "100"), (1.5, "150"), (2, "200")):
        best = 0; prev = None; out = None
        for m, o, h, l, c in P:
            if m - t0 < 5: best = max(best, h); continue
            best = max(best, h)
            if best >= 2.5 * e and c <= best - (3 * e if best >= 6 * e else dr * e): out = (m, c, best); break
        print(f"  {nm}% drop: " + (f"sells {hm(out[0])} near {out[1]} (best {out[2]})" if out else "never sells before the end"))
    if sy.endswith("7175000"):
        for m, o, h, l, c in P:
            if m <= 660 or m % 15 == 0: print(f"   {hm(m)} o {o} h {h} l {l} c {c}")
