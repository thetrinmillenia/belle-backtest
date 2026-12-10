"""5m 14 EMA / 50 EMA rejection entries (Titi, Dec 10: price respected the 14 EMA all day; is that the 10:45 trade?).
SPY 5m, about 6 months, EMAs run over all sessions' RTH bars. Rejection (puts): a 5m candle's high reaches the EMA
(within 0.05) from below and it closes back under it, red. Entry at that close, 09:45 to 12:00 ET, first one of the day.
Stop: just over that candle's high. Calls mirror it.
Sets: A = after a PDC tap + reversal the same way; B = every day, direction from the EMA stack (14 under 50 = puts).
Rules: 14 EMA alone; 14 EMA with the 14 under the 50 (stacked the trade's way); 50 EMA alone."""
import datetime as dt, os, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York")
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"], "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"]}
out, tok = [], None
while True:
    p = {"timeframe": "5Min", "start": (dt.date.today() - dt.timedelta(days=200)).isoformat(), "feed": "iex", "limit": 10000}
    if tok: p["page_token"] = tok
    j = requests.get("https://data.alpaca.markets/v2/stocks/SPY/bars", headers=H, params=p, timeout=30).json()
    out += j.get("bars") or []; tok = j.get("next_page_token")
    if not tok: break
D = {}; e14 = e50 = None
for x in out:
    t = dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00")).astimezone(ET); m = t.hour * 60 + t.minute
    if not 570 <= m < 960: continue
    p14, p50 = e14, e50
    e14 = x["c"] if e14 is None else x["c"] * 2 / 15 + e14 * 13 / 15
    e50 = x["c"] if e50 is None else x["c"] * 2 / 51 + e50 * 49 / 51
    D.setdefault(t.date(), []).append({"m": m, "o": x["o"], "h": x["h"], "l": x["l"], "c": x["c"], "e14": e14, "e50": e50})
fmt = lambda m: f"{m // 60}:{m % 60:02d}"
def run(B, k0, d, entry, stop):
    risk = abs(entry - stop); best = 0.0
    for b in B[k0 + 1:]:
        if b["m"] >= 959: break
        adv = (b["h"] - entry) if d == -1 else (entry - b["l"]); fav = (entry - b["l"]) if d == -1 else (b["h"] - entry)
        if adv >= risk: return risk, best, "stop"
        best = max(best, fav)
    return risk, best, "held"
def pdc_dir(B, pdc):
    side = 1 if B[0]["o"] < pdc else -1; d = -side
    hit = next((k for k, b in enumerate(B) if b["m"] <= 630 and b["l"] - 0.05 <= pdc <= b["h"] + 0.05), None)
    if hit is None: return 0, None
    for k in range(hit, len(B)):
        b = B[k]; away = (pdc - b["l"]) if d == -1 else (b["h"] - pdc); thru = (b["h"] - pdc) if d == -1 else (pdc - b["l"])
        if thru >= 1.0 and away < 1.0: return 0, None
        if away >= 1.0: return d, k
    return 0, None
def reject(B, start, d, key, stack):
    for k in range(max(start, 1), len(B)):
        b = B[k]
        if b["m"] < 585: continue
        if b["m"] > 720: return None
        e = b[key]
        if stack and (b["e14"] - b["e50"]) * d <= 0: continue
        if d == -1 and b["h"] >= e - 0.05 and b["c"] < e and b["c"] < b["o"] and b["o"] < e + 0.30: return k
        if d == 1 and b["l"] <= e + 0.05 and b["c"] > e and b["c"] > b["o"] and b["o"] > e - 0.30: return k
    return None
RULES = (("14 EMA alone", "e14", False), ("14 EMA, 14 stacked past the 50", "e14", True), ("50 EMA alone", "e50", False))
res = {(s, r[0]): [] for s in ("A", "B") for r in RULES}; rows = []
days = sorted(D)
for i in range(1, len(days)):
    B, P = D[days[i]], D[days[i - 1]]
    if len(B) < 70 or len(P) < 70: continue
    pd, pk = pdc_dir(B, P[-1]["c"])
    cells = []
    for sname, d, start in (("A", pd, (pk or 0) + 1), ("B", -1 if B[2]["e14"] < B[2]["e50"] else 1, 3)):
        for name, key, stack in RULES:
            if not d: cells.append(""); continue
            k = reject(B, start, d, key, stack)
            if k is None: cells.append(""); continue
            e = B[k]["c"]; s = B[k]["h"] + 0.05 if d == -1 else B[k]["l"] - 0.05
            r, bst, x = run(B, k, d, e, s); res[(sname, name)].append((bst / r, bst))
            cells.append(f"{'P' if d == -1 else 'C'} {fmt(B[k]['m'])} {bst / r:.1f}R {x}")
    if any(cells[:3]): rows.append(f"| {days[i]} | " + " | ".join(cells[:3]) + " |")
def summ(k):
    L = res[k]
    if not L: return f"| {k[0]} | {k[1]} | 0 | | | | |"
    n = len(L); return (f"| {'after PDC reversal' if k[0] == 'A' else 'every day (EMA stack)'} | {k[1]} | {n} | {sum(a >= 1 for a, b in L) * 100 // n}% | "
                        f"{sum(a >= 2 for a, b in L) * 100 // n}% | {sum(a >= 3 for a, b in L) * 100 // n}% | {sorted(b for a, b in L)[n // 2]:.2f} |")
txt = ("# 5m EMA rejection entries (SPY, ~6 months)\n\n| set | rule | trades | reached 1R | 2R | 3R | median best move (SPY pts) |\n|---|---|---|---|---|---|---|\n"
       + "\n".join(summ(k) for k in res) +
       "\n\n## After a PDC reversal\n\n| day | 14 EMA alone | 14 EMA stacked past the 50 | 50 EMA alone |\n|---|---|---|---|\n" + "\n".join(rows))
os.makedirs("results", exist_ok=True); open("results/ema_reject_test.md", "w").write(txt); print(txt[:4000])
