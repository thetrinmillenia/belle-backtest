"""ORB dot test (Titi, Dec 10): read the opening range on ES (chart) or on SPY (the ORB bot)? Last ~55 days.
Same rules as bots/belle_or.py: 30 min range 09:30-10:00 ET, 15m closes 10:00 to 12:30, first signal of the day:
sweep (wick through, close back inside) or continuation (two 15m closes outside). Win = price moves half the range
the trade's way before half the range against, by 16:00."""
import datetime as dt, os, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York")
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"], "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"]}
def spy():
    out, tok = [], None
    while True:
        p = {"timeframe": "15Min", "start": (dt.date.today() - dt.timedelta(days=80)).isoformat(), "feed": "iex", "limit": 10000}
        if tok: p["page_token"] = tok
        j = requests.get("https://data.alpaca.markets/v2/stocks/SPY/bars", headers=H, params=p, timeout=30).json()
        out += j.get("bars") or []; tok = j.get("next_page_token")
        if not tok: break
    D = {}
    for x in out:
        t = dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00")).astimezone(ET)
        D.setdefault(t.date(), {})[t.hour * 60 + t.minute] = x
    return D
def es():
    r = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/ES%3DF", params={"interval": "15m", "range": "60d"},
                     headers={"User-Agent": "Mozilla/5.0"}, timeout=30).json()["chart"]["result"][0]
    q = r["indicators"]["quote"][0]; D = {}
    for i, ts in enumerate(r["timestamp"]):
        if q["open"][i] is None: continue
        t = dt.datetime.fromtimestamp(ts, ET)
        D.setdefault(t.date(), {})[t.hour * 60 + t.minute] = {"o": q["open"][i], "h": q["high"][i], "l": q["low"][i], "c": q["close"][i]}
    return D
def signal(b):
    if 570 not in b or 585 not in b: return None
    orh, orl = max(b[570]["h"], b[585]["h"]), min(b[570]["l"], b[585]["l"])
    prev = None
    for m in range(600, 750, 15):
        x = b.get(m)
        if not x: continue
        if x["h"] > orh and x["c"] < orh: return (-1, "sweep", m, x["c"], orh - orl)
        if x["l"] < orl and x["c"] > orl: return (1, "sweep", m, x["c"], orh - orl)
        if prev and prev["c"] > orh and x["c"] > orh: return (1, "continuation", m, x["c"], orh - orl)
        if prev and prev["c"] < orl and x["c"] < orl: return (-1, "continuation", m, x["c"], orh - orl)
        prev = x
    return None
def win(b, s):
    d, _, m, px, R = s
    for k in sorted(b):
        if k <= m or k >= 960: continue
        x = b[k]; fav = (x["h"] - px) if d == 1 else (px - x["l"]); adv = (px - x["l"]) if d == 1 else (x["h"] - px)
        if adv >= R / 2 and fav < R / 2: return False
        if fav >= R / 2: return True
    return False
S, E = spy(), es()
rows, agg = [], {"same": [0, 0], "es_only": [0, 0], "spy_only": [0, 0], "differ_es": [0, 0], "differ_spy": [0, 0]}
for day in sorted(set(S) & set(E)):
    if day.weekday() > 4: continue
    a, b = signal(E[day]), signal(S[day])
    wa = win(E[day], a) if a else None; wb = win(S[day], b) if b else None
    if a and b and a[0] == b[0]: k = "same"; agg[k][0] += 1; agg[k][1] += wb
    elif a and b: agg["differ_es"][0] += 1; agg["differ_es"][1] += wa; agg["differ_spy"][0] += 1; agg["differ_spy"][1] += wb
    elif a: agg["es_only"][0] += 1; agg["es_only"][1] += wa
    elif b: agg["spy_only"][0] += 1; agg["spy_only"][1] += wb
    f = lambda s, w: "-" if not s else f"{'calls' if s[0] == 1 else 'puts'} {s[1]} {s[2] // 60}:{s[2] % 60:02d} {'win' if w else 'loss'}"
    if not (a and b and a[0] == b[0] and a[1] == b[1]): rows.append(f"| {day} | {f(a, wa)} | {f(b, wb)} |")
txt = ("# ORB dot: ES vs SPY\n\n" + "\n".join(f"- {k}: {v[0]} days, {v[1]} wins" for k, v in agg.items()) +
       "\n\nDays where ES and SPY read it differently:\n\n| day | ES (chart) | SPY (bot) |\n|---|---|---|\n" + "\n".join(rows))
os.makedirs("results", exist_ok=True); open("results/orb_es_vs_spy.md", "w").write(txt); print(txt)
