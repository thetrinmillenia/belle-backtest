"""15:50 algo test (Titi, Dec 10): does QQQ's (NQ stand-in) first 5m candle call the 15:50 to 16:00 move? SPY and QQQ, ~60 days."""
import datetime as dt, os, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York")
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"], "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"]}
def bars(sym):
    out, tok = [], None
    while True:
        p = {"timeframe": "5Min", "start": (dt.date.today() - dt.timedelta(days=90)).isoformat(), "feed": "iex", "limit": 10000}
        if tok: p["page_token"] = tok
        j = requests.get(f"https://data.alpaca.markets/v2/stocks/{sym}/bars", headers=H, params=p, timeout=30).json()
        out += j.get("bars") or []; tok = j.get("next_page_token")
        if not tok: return out
def byday(b):
    d = {}
    for x in b:
        t = dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00")).astimezone(ET)
        d.setdefault(t.date(), {})[t.hour * 60 + t.minute] = x
    return d
Q, S = byday(bars("QQQ")), byday(bars("SPY"))
hit = n = 0; lines = []
for day in sorted(Q):
    q, s = Q[day], S.get(day, {})
    if 570 not in q or 950 not in s or 955 not in s: continue
    d = 1 if q[570]["c"] >= q[570]["o"] else -1
    mv = s[955]["c"] - s[950]["o"]
    n += 1; ok = mv * d > 0; hit += ok
    lines.append(f"| {day} | {'green' if d == 1 else 'red'} | {mv:+.2f} | {'yes' if ok else 'no'} |")
txt = f"# 15:50 algo test\n\nQQQ first 5m candle vs SPY 15:50 to 16:00 move: **{hit} of {n}** right.\n\n| day | first candle | SPY 15:50-16:00 | right |\n|---|---|---|---|\n" + "\n".join(lines[-30:])
os.makedirs("results", exist_ok=True); open("results/nq_test.md", "w").write(txt); print(txt[:300])
