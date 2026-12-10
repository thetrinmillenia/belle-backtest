"""Big-move warning test (Titi, Dec 10). SPY 5m, about 6 months. Does this combination lead to a big trend day?
  NEWS: red news that day (CPI, jobs report, FOMC day) or the day after FOMC.
  HTF: higher timeframe lean at the open (open below / above both the daily 20 EMA and the prior day 50%).
  OPEN REJECT: the PDC is tapped in the first hour (09:30 to 10:30 ET) and price reverses 1.00 SPY back the way it came.
Big trend day = SPY moves 1.0%+ from the open to the close and closes in the last quarter of the day's range, that way."""
import datetime as dt, os, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York")
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"], "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"]}
FOMC = {"2026-06-17", "2026-07-29", "2026-09-16", "2026-10-28", "2026-12-09"}
AFTER_FOMC = {"2026-06-18", "2026-07-30", "2026-09-17", "2026-10-29", "2026-12-10"}
CPI = {"2026-06-10", "2026-07-14", "2026-08-12", "2026-09-11", "2026-10-14", "2026-11-10", "2026-12-10"}
NFP = {"2026-06-05", "2026-07-02", "2026-08-07", "2026-09-04", "2026-10-02", "2026-11-06", "2026-12-04"}
def get(tf, days):
    out, tok = [], None
    while True:
        p = {"timeframe": tf, "start": (dt.date.today() - dt.timedelta(days=days)).isoformat(), "feed": "iex" if tf == "5Min" else "sip", "limit": 10000}
        if tok: p["page_token"] = tok
        j = requests.get("https://data.alpaca.markets/v2/stocks/SPY/bars", headers=H, params=p, timeout=30).json()
        out += j.get("bars") or []; tok = j.get("next_page_token")
        if not tok: return out
D = {}
for x in get("5Min", 190):
    t = dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00")).astimezone(ET); m = t.hour * 60 + t.minute
    if 570 <= m < 960: D.setdefault(t.date(), []).append({"m": m, "o": x["o"], "h": x["h"], "l": x["l"], "c": x["c"]})
daily = sorted((dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00")).astimezone(ET).date(), x) for x in get("1Day", 260))
ema, E = None, {}
for d, x in daily:
    E[d] = ema
    ema = x["c"] if ema is None else x["c"] * 2 / 21 + ema * 19 / 21
dd = dict(daily)
rows, stats = [], {}
def add(k, big): s = stats.setdefault(k, [0, 0]); s[0] += 1; s[1] += big
days = sorted(D)
for i in range(1, len(days)):
    day, B, P = days[i], D[days[i]], D[days[i - 1]]
    if len(B) < 70 or len(P) < 70 or E.get(day) is None: continue
    o, c = B[0]["o"], B[-1]["c"]; hi, lo = max(b["h"] for b in B), min(b["l"] for b in B)
    mv = (c - o) / o * 100; rng = hi - lo
    big = 1 if mv >= 1.0 and c >= hi - rng / 4 else -1 if mv <= -1.0 and c <= lo + rng / 4 else 0
    ds = day.isoformat()
    news = ds in FOMC or ds in AFTER_FOMC or ds in CPI or ds in NFP
    pdh, pdl, pdc = max(b["h"] for b in P), min(b["l"] for b in P), P[-1]["c"]
    mid = (pdh + pdl) / 2
    htf = -1 if (o < E[day] and o < mid) else 1 if (o > E[day] and o > mid) else 0
    side = 1 if o < pdc else -1
    rej = 0
    hit = next((k for k, b in enumerate(B) if b["m"] <= 630 and b["l"] - 0.05 <= pdc <= b["h"] + 0.05), None)
    if hit is not None:
        for b in B[hit:]:
            away = (pdc - b["l"]) if side == 1 else (b["h"] - pdc); thru = (b["h"] - pdc) if side == 1 else (pdc - b["l"])
            if thru >= 1.0 and away < 1.0: break
            if away >= 1.0: rej = -side; break   # opened under the PDC and rejected = bearish (-1)
    add("all days", big != 0)
    if news: add("news day", big != 0)
    if htf: add("HTF lean", big == htf)
    if rej: add("PDC open reject", big == rej)
    if rej and htf == rej: add("PDC reject + HTF agree", big == rej)
    if news and rej: add("news + PDC reject", big == rej)
    if news and rej and htf == rej: add("news + PDC reject + HTF agree (Dec 10 setup)", big == rej)
    if big or (news and rej):
        rows.append(f"| {ds} | {'news' if news else ''} | {'bear' if htf == -1 else 'bull' if htf == 1 else '-'} | {'bear' if rej == -1 else 'bull' if rej == 1 else '-'} | {mv:+.2f}% | {'BIG ' + ('down' if big == -1 else 'up') if big else ''} |")
txt = (f"# Big-move warning test (SPY, {days[1]} to {days[-1]})\n\nBig trend day = 1.0%+ open to close, closing in the last quarter of the range that way. "
       "For the lean / reject rows, a hit means the big day went the SAME way as the signal.\n\n| signal | days | big trend day | rate |\n|---|---|---|---|\n" +
       "\n".join(f"| {k} | {v[0]} | {v[1]} | {v[1] * 100 // max(v[0], 1)}% |" for k, v in stats.items()) +
       "\n\n## Big days and news + reject days\n\n| day | news | HTF lean | PDC open reject | open to close | result |\n|---|---|---|---|---|---|\n" + "\n".join(rows))
os.makedirs("results", exist_ok=True); open("results/big_day_test.md", "w").write(txt); print(txt[:1800])
