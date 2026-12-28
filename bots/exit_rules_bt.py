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

end = dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=20)
rows, tok = [], None
while True:
    p = {"timeframe": "5Min", "feed": "sip", "adjustment": "raw", "start": "2024-07-01T00:00:00Z", "end": end.isoformat().replace("+00:00", "Z"), "limit": 10000}
    if tok: p["page_token"] = tok
    j = get(f"{D}/v2/stocks/SPY/bars", p)
    for b in j.get("bars") or []:
        t = et(b["t"])
        if 570 <= t.hour * 60 + t.minute < 960:
            rows.append(f"{t:%Y-%m-%d %H:%M},{b['o']},{b['h']},{b['l']},{b['c']},{b['v']}")
    tok = j.get("next_page_token")
    if not tok: break
dump("spy5", rows)

by = {}
for r in csv.DictReader(open("results/peaks.csv")):
    by.setdefault(r["date"], set()).add(r["contract"])
rows = []
for day, syms in sorted(by.items()):
    d0 = dt.date.fromisoformat(day); tok = None
    while True:
        p = {"symbols": ",".join(sorted(syms)), "timeframe": "1Min", "start": dt.datetime.combine(d0, dt.time(9, 30), ET).isoformat(),
             "end": dt.datetime.combine(d0, dt.time(16, 0), ET).isoformat(), "limit": 10000}
        if tok: p["page_token"] = tok
        j = get(f"{D}/v1beta1/options/bars", p)
        for s, bs in (j.get("bars") or {}).items():
            for b in bs:
                t = et(b["t"]); rows.append(f"{day},{s},{t.hour*60+t.minute},{b['o']},{b['h']},{b['l']},{b['c']},{b['v']}")
        tok = j.get("next_page_token")
        if not tok: break
dump("opt1", rows)

rows, after = [], "2026-12-15T00:00:00Z"
while True:
    j = get(f"{T}/v2/orders", {"status": "all", "direction": "asc", "limit": 500, "after": after})
    for o in j:
        if o.get("filled_at"):
            rows.append(",".join([o["filled_at"], o["side"], o["symbol"], o["filled_qty"], o["filled_avg_price"], (o.get("client_order_id") or "")[:20], o["type"]]))
    if len(j) < 500: break
    after = j[-1]["submitted_at"]
dump("orders", rows)
