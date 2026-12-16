"""The 15:50 ET ten minute candle, minute by minute (read only: no orders, no Discord). S = SPY 1 minute bars 15:30 to 15:59,
O = every SPXW contract near the money, 1 minute bars 15:50 to 15:59. Analysis is done on the log."""
import datetime as dt, os, time, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); D = "https://data.alpaca.markets"
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
et = lambda s: dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(ET)
mn = lambda b: et(b["t"]).hour * 60 + et(b["t"]).minute
def get(path, p, multi=False):
    out, tok = {} if multi else [], None
    while True:
        for _ in range(10):
            time.sleep(.45); r = requests.get(D + path, headers=H, params=dict(p, limit=10000, **({"page_token": tok} if tok else {})), timeout=60)
            if r.status_code == 200: break
            time.sleep(6)
        j = r.json()
        if multi:
            for k, v in (j.get("bars") or {}).items(): out.setdefault(k, []).extend(v)
        else: out += j.get("bars") or []
        tok = j.get("next_page_token")
        if not tok: return out
f = lambda bs: " ".join(f"{mn(b)}:{b['o']:g}:{b['h']:g}:{b['l']:g}:{b['c']:g}" for b in bs)
days = [dt.date.fromisoformat(b["t"][:10]) for b in get("/v2/stocks/SPY/bars", {"timeframe": "1Day", "feed": "iex", "start": "2026-02-02T00:00:00Z", "end": "2026-12-16T00:00:00Z"})]
for day in days:
    at = lambda h, m: dt.datetime.combine(day, dt.time(h, m), ET).isoformat()
    s = get("/v2/stocks/SPY/bars", {"timeframe": "1Min", "feed": "sip", "start": at(15, 30), "end": at(15, 59)})
    m = {mn(b): b for b in s}
    if any(i not in m for i in range(945, 960)): continue
    print(f"S,{day},{f(s)}", flush=True)
    k0 = round(m[950]["o"] * 10.03 / 5) * 5
    syms = [f"SPXW{day:%y%m%d}{cp}{int((k0 + x * i * 5) * 1000):08d}" for cp, x in (("C", 1), ("P", -1)) for i in range(-8, 16)]
    for k, b in get("/v1beta1/options/bars", {"symbols": ",".join(syms), "timeframe": "1Min", "start": at(15, 50), "end": at(15, 59)}, True).items():
        if b[0]["o"] >= .5: print(f"O,{day},{k[-9:]},{f(b)}", flush=True)
