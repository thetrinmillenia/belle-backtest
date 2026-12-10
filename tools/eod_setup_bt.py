"""Backtest of the EOD setup scanner (bots/eod_setups.py) on SPY 5m bars, last ~45 trading days.
A setup wins when SPY reaches Target 1 before the stop by 16:00 ET."""
import datetime as dt, os, sys, requests
sys.path.insert(0, "bots")
from zoneinfo import ZoneInfo
from eod_setups import scan
ET = ZoneInfo("America/New_York")
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"], "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"]}
def get(sym, tf, start):
    out, tok = [], None
    while True:
        p = {"timeframe": tf, "start": start, "feed": "iex" if tf == "5Min" else "sip", "limit": 10000}
        if tok: p["page_token"] = tok
        j = requests.get(f"https://data.alpaca.markets/v2/stocks/{sym}/bars", headers=H, params=p, timeout=30).json()
        out += j.get("bars") or []; tok = j.get("next_page_token")
        if not tok: return out
start = (dt.date.today() - dt.timedelta(days=75)).isoformat()
D = {}
for x in get("SPY", "5Min", start):
    t = dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00")).astimezone(ET); m = t.hour * 60 + t.minute
    if 570 <= m < 960: D.setdefault(t.date(), []).append({"m": m, "o": x["o"], "h": x["h"], "l": x["l"], "c": x["c"]})
daily = {}
for x in get("SPY", "1Day", start):
    daily[dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00")).astimezone(ET).date()] = x
days = sorted(D); lines = []; tot = {}
for i, day in enumerate(days[1:], 1):
    B = D[day]; p = daily.get(days[i - 1])
    if not p or len(B) < 70: continue
    mon = day - dt.timedelta(days=day.weekday())
    wk = [daily[d]["o"] for d in sorted(daily) if mon <= d < day]
    lv = {"PDH": p["h"], "PDL": p["l"], "PDC": p["c"], "PD 50%": (p["h"] + p["l"]) / 2, "Weekly open": wk[0] if wk else B[0]["o"]}
    hist = [b["c"] for d in days[max(0, i - 3):i] for b in D[d]]
    taken, n = [], 0
    for j in range(20, len(B)):
        if n >= 2: break
        s = scan(B[:j + 1], hist, lv, None, taken)
        if not s: continue
        n += 1; taken.append(s["dir"]); d = s["dir"]; px = B[j]["c"]; t1 = s["targets"][0][0]
        res, best = "open at 16:00", 0.0
        for b in B[j + 1:]:
            best = max(best, (b["h"] - px) if d == 1 else (px - b["l"]))
            if (b["l"] <= s["stop"]) if d == 1 else (b["h"] >= s["stop"]): res = "stop"; break
            if (b["h"] >= t1) if d == 1 else (b["l"] <= t1): res = "T1"; break
        k = s["type"]; tot.setdefault(k, [0, 0, 0.0]); tot[k][0] += 1; tot[k][1] += res == "T1"; tot[k][2] += best
        lines.append(f"| {day} | {B[j]['m'] // 60:02d}:{B[j]['m'] % 60:02d} | {k} | {'calls' if d == 1 else 'puts'} | {s['targets'][0][1]} | {res} | {best:+.2f} |")
summ = "\n".join(f"- {k}: {v[0]} setups, T1 before stop {v[1]} ({v[1] * 100 // max(v[0], 1)}%), avg best move {v[2] / max(v[0], 1):.2f} SPY" for k, v in tot.items())
txt = f"# EOD setup scanner backtest\n\n{len(days) - 1} days, at most 2 setups a day, 13:30 to 15:55 ET.\n\n{summ}\n\n| day | ET | setup | side | T1 | result | best SPY move |\n|---|---|---|---|---|---|---|\n" + "\n".join(lines)
os.makedirs("results", exist_ok=True); open("results/eod_setup_bt.md", "w").write(txt); print(txt[:3000])
