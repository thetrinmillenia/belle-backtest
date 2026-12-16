"""Exit test (read only: no orders, no Discord). SPX contract $1.00 to $2.50 nearest the money, calls and puts, bought at 13:30, 14:30, 15:00
and 15:30 ET (open of the minute plus 5 cents). Price at 15:50:00 (close of the 15:49 bar) against 15:59:00 (close of the 15:58 bar).
Candles are SPY 1 minute bars known before 15:50. ROW = one contract, DAY = what SPY did from 15:50 to 15:59."""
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
            time.sleep(.2); r = requests.get(D + path, headers=H, params=dict(p, limit=10000, **({"page_token": tok} if tok else {})), timeout=60)
            if r.status_code == 200: break
            time.sleep(6)
        j = r.json()
        if multi:
            for k, v in (j.get("bars") or {}).items(): out.setdefault(k, []).extend(v)
        else: out += j.get("bars") or []
        tok = j.get("next_page_token")
        if not tok: return out
days = [dt.date.fromisoformat(b["t"][:10]) for b in get("/v2/stocks/SPY/bars", {"timeframe": "1Day", "feed": "iex", "start": "2026-02-02T00:00:00Z", "end": "2026-12-16T00:00:00Z"})]
for day in days:
    at = lambda h, m: dt.datetime.combine(day, dt.time(h, m), ET)
    m = {mn(b): b for b in get("/v2/stocks/SPY/bars", {"timeframe": "1Min", "feed": "sip", "start": at(13, 30).isoformat(), "end": at(15, 58).isoformat()})}
    if 949 not in m or 938 not in m or 958 not in m or len(m) < 140: continue
    mv = lambda a, z: m[z - 1]["c"] - m[a]["o"] if a in m and z - 1 in m else 0
    c5, c10, c15, fin = mv(945, 950), mv(940, 950), mv(935, 950), m[958]["c"] - m[949]["c"]
    print(f"DAY,{day},{c5:.2f},{c10:.2f},{c15:.2f},{fin:.2f}", flush=True)
    for slot in (810, 870, 900, 930):
        if slot not in m: continue
        k0 = round(m[slot]["o"] * 10.03 / 5) * 5
        syms = [f"SPXW{day:%y%m%d}{cp}{int((k0 + s * i * 5) * 1000):08d}" for cp, s in (("C", 1), ("P", -1)) for i in range(-3, 26)]
        a = at(slot // 60, slot % 60)
        O = get("/v1beta1/options/bars", {"symbols": ",".join(syms), "timeframe": "1Min", "start": a.isoformat(), "end": (a + dt.timedelta(minutes=1)).isoformat()}, True)
        best = {}
        for s, b in O.items():
            e = b[0]["o"] + .05
            if 1 <= e <= 2.5 and e > best.get(s[-9], (0,))[0]: best[s[-9]] = (e, s)
        if not best: continue
        P = get("/v1beta1/options/bars", {"symbols": ",".join(v[1] for v in best.values()), "timeframe": "1Min", "start": a.isoformat(), "end": at(15, 58).isoformat()}, True)
        for cp, (e, s) in best.items():
            b = {mn(x): x for x in P.get(s, [])}
            p50 = [b[i]["c"] for i in range(945, 950) if i in b]; p59 = [b[i]["c"] for i in range(950, 959) if i in b]
            if not p50 or not p59: continue
            d = 1 if cp == "C" else -1
            print(f"ROW,{day},{slot},{cp},{e:.2f},{p50[-1]:.2f},{p59[-1]:.2f},{d*c5:.2f},{d*c10:.2f},{d*c15:.2f}", flush=True)
