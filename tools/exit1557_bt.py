"""The 15:57 candle exit over more EOD trades (read only: no orders, no Discord). SPXW $1.00 to $2.50 nearest the money, calls and puts,
bought at 14:30, 15:00, 15:30 and 15:50 ET (open plus 5 cents). Paced slowly: the live bots share the data limit."""
import datetime as dt, os, time, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); D = "https://data.alpaca.markets"
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
et = lambda s: dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(ET)
mn = lambda b: et(b["t"]).hour * 60 + et(b["t"]).minute
def get(path, p, multi=False):
    out, tok = {} if multi else [], None
    while True:
        for _ in range(12):
            time.sleep(.75); r = requests.get(D + path, headers=H, params=dict(p, limit=10000, **({"page_token": tok} if tok else {})), timeout=60)
            if r.status_code == 200: break
            time.sleep(8)
        j = r.json()
        if multi:
            for k, v in (j.get("bars") or {}).items(): out.setdefault(k, []).extend(v)
        else: out += j.get("bars") or []
        tok = j.get("next_page_token")
        if not tok: return out
f = lambda bs: " ".join(f"{mn(b)}:{b['o']:g}:{b['h']:g}:{b['l']:g}:{b['c']:g}" for b in bs)
days = [dt.date.fromisoformat(b["t"][:10]) for b in get("/v2/stocks/SPY/bars", {"timeframe": "1Day", "feed": "iex", "start": "2024-02-01T00:00:00Z", "end": "2026-12-16T00:00:00Z"})]
print("DAYS", len(days), flush=True)
for day in reversed(days):
    at = lambda h, m: dt.datetime.combine(day, dt.time(h, m), ET).isoformat()
    m = {mn(b): b for b in get("/v2/stocks/SPY/bars", {"timeframe": "1Min", "feed": "sip", "start": at(14, 30), "end": at(15, 59)})}
    if len(m) < 85 or any(i not in m for i in range(950, 960)): continue
    print(f"S,{day},{f([m[i] for i in range(950, 960)])}", flush=True)
    px = [m[i]["o"] for i in (870, 900, 930, 950) if i in m]
    lo, hi = round(min(px) * 10.03 / 5) * 5, round(max(px) * 10.03 / 5) * 5
    syms = [f"SPXW{day:%y%m%d}C{int((lo + i * 5) * 1000):08d}" for i in range(-2, int((hi - lo) / 5) + 18)] + [f"SPXW{day:%y%m%d}P{int((hi - i * 5) * 1000):08d}" for i in range(-2, int((hi - lo) / 5) + 18)]
    B = {}
    for i in range(0, len(syms), 90): B.update(get("/v1beta1/options/bars", {"symbols": ",".join(syms[i:i + 90]), "timeframe": "1Min", "start": at(14, 30), "end": at(15, 59)}, True))
    B = {k: {mn(x): x for x in v} for k, v in B.items()}
    for slot in (870, 900, 930, 950):
        for cp in "CP":
            c = []
            for k, b in B.items():
                t = next((i for i in (slot, slot + 1) if i in b), None)
                if k[-9] == cp and t and 1 <= b[t]["o"] + .05 <= 2.5: c.append((b[t]["o"] + .05, k))
            if not c: continue
            e, k = max(c); b = B[k]
            print(f"T,{day},{slot},{k[-9:]},{e:.2f},{f([b[i] for i in range(945, 960) if i in b])}", flush=True)
