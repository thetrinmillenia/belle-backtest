"""Esme's entry from the last candles (read only: no orders, no Discord). SPX contract $1.00 to $2.00 nearest the money, calls
and puts, bought at the 15:50:00 ET open plus 5 cents, sold at 15:59:00. Candles are SPY 1 minute bars known before 15:50."""
import datetime as dt, os, time, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); D = "https://data.alpaca.markets"
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
et = lambda s: dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(ET)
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
sg = lambda x: 1 if x > 0 else -1 if x < 0 else 0
print("ROW,date,side,cost,at59,peak,c5,c5body,c5pts,c10,c10pts,c15prev,c20,day,exit_tp100")
for day in days:
    at = lambda h, m: dt.datetime.combine(day, dt.time(h, m), ET)
    m = {b["T"].hour * 60 + b["T"].minute: b for b in (dict(b, T=et(b["t"])) for b in get("/v2/stocks/SPY/bars", {"timeframe": "1Min", "feed": "sip", "start": at(9, 30).isoformat(), "end": at(15, 49).isoformat()}))}
    if 949 not in m or len(m) < 350: continue
    def cndl(a, z):
        g = [m[i] for i in range(a, z) if i in m]; return g[0]["o"], max(x["h"] for x in g), min(x["l"] for x in g), g[-1]["c"]
    px = m[949]["c"]; k0 = round(px * 10.03 / 5) * 5
    syms = [f"SPXW{day:%y%m%d}{cp}{int((k0 + s * i * 5) * 1000):08d}" for cp, s in (("C", 1), ("P", -1)) for i in range(-6, 24)]
    O = get("/v1beta1/options/bars", {"symbols": ",".join(syms), "timeframe": "1Min", "start": at(15, 50).isoformat(), "end": at(15, 58).isoformat()}, True)
    best = {}
    for s, b in O.items():
        if et(b[0]["t"]) > at(15, 51): continue
        e = b[0]["o"] + .05
        if 1 <= e <= 2 and e > best.get(s[-9], (0,))[0]: best[s[-9]] = (e, s)
    c5, c10, c15, c20 = cndl(945, 950), cndl(940, 950), cndl(930, 945), cndl(930, 950)
    for cp, (e, s) in best.items():
        d = 1 if cp == "C" else -1; o = O[s]; hi = [b["h"] if b["h"] <= max(b["o"], b["c"]) * 2 else max(b["o"], b["c"]) for b in o]
        z = o[-1]["c"]; pc = lambda v: f"{(v / e - 1) * 100:.0f}"
        print(",".join(map(str, ["ROW", day, cp, f"{e:.2f}", pc(z), pc(max(hi)), d * sg(c5[3] - c5[0]), f"{abs(c5[3] - c5[0]) / max(c5[1] - c5[2], .01):.2f}", f"{d * (c5[3] - c5[0]):.2f}", d * sg(c10[3] - c10[0]), f"{d * (c10[3] - c10[0]):.2f}", d * sg(c15[3] - c15[0]), d * sg(c20[3] - c20[0]), d * sg(px - m[570]["o"]), pc(2 * e if max(hi) >= 2 * e else z)])), flush=True)
