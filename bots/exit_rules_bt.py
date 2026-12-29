"""EDGE TESTS data pull (Dec 28 2026, branch edge-tests only). Read only: no orders, no Discord, no commits.
Prints gzip+base64 blocks of market data so the tests can be run offline."""
import base64, csv, datetime as dt, gzip, json, os, time
from zoneinfo import ZoneInfo
import requests
ET = ZoneInfo("America/New_York")
D = "https://data.alpaca.markets"
T = "https://paper-api.alpaca.markets"
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}

def get(u, p):
    for i in range(6):
        r = requests.get(u, headers=H, params=p, timeout=60)
        if r.status_code == 200:
            return r.json()
        time.sleep(5 * (i + 1))
    raise SystemExit(f"{u} {r.status_code}")

def dump(name, rows):
    s = base64.b64encode(gzip.compress("\n".join(rows).encode(), 9)).decode()
    print(f"@@BEGIN {name} {len(rows)}")
    for i in range(0, len(s), 4000):
        print("@@D " + s[i:i + 4000])
    print(f"@@END {name}", flush=True)

def et(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(ET)

END = "2026-12-28T23:00:00Z"
# SPY 1m, regular hours, about 400 days
rows, by, tok = [], {}, None
while True:
    p = {"timeframe": "1Min", "feed": "sip", "adjustment": "raw", "start": "2025-05-15T00:00:00Z", "end": END, "limit": 10000}
    if tok: p["page_token"] = tok
    j = get(f"{D}/v2/stocks/SPY/bars", p)
    for b in j.get("bars") or []:
        t = et(b["t"]); m = t.hour * 60 + t.minute
        if 570 <= m < 960:
            rows.append(f"{t:%Y-%m-%d},{m},{b['h']},{b['l']},{b['c']}"); by.setdefault(f"{t:%Y-%m-%d}", []).append((m, b["h"], b["l"]))
    tok = j.get("next_page_token")
    if not tok: break
    time.sleep(0.7)
dump("spy1", rows)
rows = []
for day, bs in sorted(by.items()):
    w = [x for x in bs if x[0] >= 870]
    if not w: continue
    hi, lo = max(x[1] for x in w) * 10.035, min(x[2] for x in w) * 10.035
    ks = range(int((lo - 35) // 5 * 5), int((hi + 35) // 5 * 5) + 5, 5)
    d0 = dt.date.fromisoformat(day)
    al = [f"SPXW{d0:%y%m%d}{c}{k * 1000:08d}" for k in ks for c in "CP"]
    for i in range(0, len(al), 100):
        tok = None
        while True:
            p = {"symbols": ",".join(al[i:i + 100]), "timeframe": "1Min", "start": dt.datetime.combine(d0, dt.time(14, 30), ET).isoformat(),
                 "end": dt.datetime.combine(d0, dt.time(15, 59), ET).isoformat(), "limit": 10000}
            if tok: p["page_token"] = tok
            j = get(f"{D}/v1beta1/options/bars", p)
            for s, bb in (j.get("bars") or {}).items():
                for b in bb:
                    t = et(b["t"]); rows.append(f"{day},{s[-9]}{int(s[-8:]) // 1000},{t.hour * 60 + t.minute},{b['o']},{b['h']},{b['l']},{b['c']}")
            tok = j.get("next_page_token")
            time.sleep(0.7)
            if not tok: break
dump("last", rows)
