"""PDC at the open (Titi, Dec 10): how often does SPY tap the prior day close (PDC) in the first hour and reverse?
SPY 5m, about 6 months. Tap = a 5m candle from 09:30 to 10:30 ET reaches the PDC (within 0.05) coming from one side.
Reversal = after the tap price moves 1.00 SPY (about 10 SPX points) back the way it came before it moves 1.00 through the PDC.
Also logs how far the reversal ran by 12:00 ET."""
import datetime as dt, os, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York")
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"], "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"]}
out, tok = [], None
while True:
    p = {"timeframe": "5Min", "start": (dt.date.today() - dt.timedelta(days=185)).isoformat(), "feed": "iex", "limit": 10000}
    if tok: p["page_token"] = tok
    j = requests.get("https://data.alpaca.markets/v2/stocks/SPY/bars", headers=H, params=p, timeout=30).json()
    out += j.get("bars") or []; tok = j.get("next_page_token")
    if not tok: break
D = {}
for x in out:
    t = dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00")).astimezone(ET); m = t.hour * 60 + t.minute
    if 570 <= m < 960: D.setdefault(t.date(), []).append({"m": m, "o": x["o"], "h": x["h"], "l": x["l"], "c": x["c"]})
days = sorted(D); rows = []; n = tap = rev = 0; runs = []
for i in range(1, len(days)):
    B, P = D[days[i]], D[days[i - 1]]
    if len(B) < 60 or len(P) < 60: continue
    n += 1; pdc = P[-1]["c"]; o = B[0]["o"]
    side = 1 if o < pdc else -1          # 1 = opened under the PDC (tap from below, reversal = down)
    hit = next((k for k, b in enumerate(B) if b["m"] <= 630 and b["l"] - 0.05 <= pdc <= b["h"] + 0.05), None)
    if hit is None: continue
    tap += 1; res, best = "neither", 0.0
    for b in B[hit:]:
        away = (pdc - b["l"]) if side == 1 else (b["h"] - pdc)       # back the way it came
        thru = (b["h"] - pdc) if side == 1 else (pdc - b["l"])       # through the PDC
        if b["m"] <= 720: best = max(best, away)
        if thru >= 1.0 and away < 1.0 and res == "neither": res = "broke through"
        if away >= 1.0 and res == "neither": res = "reversed"
    rev += res == "reversed"
    if res == "reversed": runs.append(best)
    tm = B[hit]["m"]
    rows.append(f"| {days[i]} | {'under' if side == 1 else 'over'} | {tm // 60}:{tm % 60:02d} | {pdc:.2f} | {res} | {best:.2f} |")
txt = (f"# PDC tap at the open (SPY, {days[0]} to {days[-1]})\n\n{n} days. PDC tapped 09:30 to 10:30 ET on **{tap}** days. "
       f"Reversed (1.00 SPY back the way it came first) on **{rev} of {tap}** ({rev * 100 // max(tap, 1)}%).\n"
       f"Average reversal by 12:00 ET: {sum(runs) / max(len(runs), 1):.2f} SPY (about {10 * sum(runs) / max(len(runs), 1):.0f} SPX pts).\n\n"
       "| day | opened vs PDC | tap ET | PDC | result | best move back by 12:00 |\n|---|---|---|---|---|---|\n" + "\n".join(rows))
os.makedirs("results", exist_ok=True); open("results/pdc_open_test.md", "w").write(txt); print(txt[:700])
