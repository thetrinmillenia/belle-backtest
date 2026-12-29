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

END = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=20)).strftime("%Y-%m-%dT%H:%M:%SZ")
rows, tok = [], None
while True:   # SPY 30m, regular hours, from 2016
    p = {"timeframe": "30Min", "feed": "sip", "adjustment": "raw", "start": "2016-01-01T00:00:00Z", "end": END, "limit": 10000}
    if tok: p["page_token"] = tok
    j = get(f"{D}/v2/stocks/SPY/bars", p)
    for b in j.get("bars") or []:
        t = et(b["t"]); m = t.hour * 60 + t.minute
        if 570 <= m < 960:
            rows.append(f"{t:%Y-%m-%d},{m},{b['o']},{b['h']},{b['l']},{b['c']},{b['v']}")
    tok = j.get("next_page_token")
    if not tok: break
    time.sleep(1)
dump("spy30", rows)
