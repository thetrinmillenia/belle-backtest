"""Read only: Belle's Penny buys that never filled, how fast the others filled, and what a retry would have found. No orders."""
import datetime as dt, os, re, requests, statistics as st
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); T = "https://paper-api.alpaca.markets"
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"], "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"]}
g = lambda u, **p: requests.get(u, headers=H, params=p, timeout=20).json()
D = lambda x: dt.datetime.fromisoformat(x[:19] + "+00:00")
f = lambda x: D(x).astimezone(ET).strftime("%m-%d %H:%M:%S") if x else "-"
seen = {}; day = dt.date(2026, 10, 19)
while day <= dt.date.today():
    for o in g(T + "/v2/orders", status="all", after=f"{day}T04:00:00Z", until=f"{day + dt.timedelta(days=1)}T04:00:00Z", direction="asc", limit=500):
        if o["side"] == "buy" and re.match(r"penny-\d", o["client_order_id"] or ""): seen[o["id"]] = o
    day += dt.timedelta(days=1)
O = sorted(seen.values(), key=lambda o: o["created_at"])
ok = [(D(o["filled_at"]) - D(o["created_at"])).total_seconds() for o in O if o["status"] == "filled"]
bad = [o for o in O if o["status"] != "filled"]
L = [f"{len(O)} buys, {len(ok)} filled, {len(bad)} not. Seconds to fill: " + ", ".join(f"<={k}s {sum(x <= k for x in ok)}" for k in (2, 5, 15, 30, 60, 120, 300, 700)),
     "created | canceled | contract | qty | limit | filled qty | status | next 1m opens (+1,+2 min) | day high after"]
def bars(sym, a):
    try: return g("https://data.alpaca.markets/v1beta1/options/bars", symbols=sym, timeframe="1Min", start=a.isoformat(), end=a.replace(hour=21, minute=0).isoformat(), limit=1000)["bars"].get(sym, [])
    except Exception as e: return []
for o in bad:
    s, c = o["symbol"], D(o["created_at"]); step = 1000 if s.startswith("SPY") else 5000
    itm = s[:-8] + f"{int(s[-8:]) + (step if s[-9] == 'P' else -step):08d}"
    out = []
    for y in (s, itm):
        b = [x for x in bars(y, c + dt.timedelta(seconds=30))]
        out.append(f"{y[-9:-3]} {[x['o'] for x in b[:2]]} hi {max([x['h'] for x in b], default=None)}")
    L.append(" | ".join(map(str, (f(o["created_at"]), f(o["canceled_at"]), s, o["qty"], o["limit_price"], o["filled_qty"], o["status"], *out))))
open("results/today_look.md", "w").write("\n".join(L) + "\n")
