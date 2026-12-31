"""Read only: today's paper orders, open positions, watchlists and SPY 5m candles. No orders."""
import datetime as dt, os, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); T = "https://paper-api.alpaca.markets"
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"], "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"]}
g = lambda u, **p: requests.get(u, headers=H, params=p, timeout=20).json()
t = lambda x: dt.datetime.fromisoformat(x[:19] + "+00:00").astimezone(ET).strftime("%H:%M:%S") if x else "-"
s = dt.datetime.combine(dt.datetime.now(ET).date(), dt.time(9, 25), ET).isoformat()
L = ["now " + dt.datetime.now(ET).strftime("%H:%M:%S")]
for o in g(T + "/v2/orders", status="all", after=s, direction="asc", limit=500):
    L.append(" ".join(map(str, (t(o["created_at"]), t(o["filled_at"]), o["side"], o["symbol"], o["qty"], o["limit_price"], o["filled_qty"], o["filled_avg_price"], o["status"], (o["client_order_id"] or "")[:26]))))
L.append("POSITIONS")
for p in g(T + "/v2/positions"): L.append(" ".join(str(p[k]) for k in ("symbol", "qty", "avg_entry_price", "current_price", "unrealized_pl", "unrealized_plpc")))
L += ["WATCH " + w["name"] for w in g(T + "/v2/watchlists")]
for b in g("https://data.alpaca.markets/v2/stocks/SPY/bars", timeframe="5Min", feed="iex", start=s, limit=200)["bars"]: L.append(f"{t(b['t'])[:5]} {b['o']} {b['h']} {b['l']} {b['c']}")
open("results/today_look.md", "w").write("\n".join(L) + "\n")
