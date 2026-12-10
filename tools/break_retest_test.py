"""Break and retest of the opening range / PDL-PDH (Titi's 10:45 trade, Dec 10). SPY 5m, about 6 months.
Break: after 10:00 ET a 5m close beyond the level (puts: under the opening range low or PDL; calls: over the ORH or PDH),
by 11:30. Retest: price comes back to within 0.30 of the broken level without a 5m close back through it (0.15 grace),
then the entry is the first 5m close back away (red candle closing under the prior low for puts), by 12:00.
Stop: just past the retest high / low. Two sets: every day, and only after a PDC tap + reversal that same way."""
import datetime as dt, os, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York")
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"], "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"]}
out, tok = [], None
while True:
    p = {"timeframe": "5Min", "start": (dt.date.today() - dt.timedelta(days=190)).isoformat(), "feed": "iex", "limit": 10000}
    if tok: p["page_token"] = tok
    j = requests.get("https://data.alpaca.markets/v2/stocks/SPY/bars", headers=H, params=p, timeout=30).json()
    out += j.get("bars") or []; tok = j.get("next_page_token")
    if not tok: break
D = {}
for x in out:
    t = dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00")).astimezone(ET); m = t.hour * 60 + t.minute
    if 570 <= m < 960: D.setdefault(t.date(), []).append({"m": m, "o": x["o"], "h": x["h"], "l": x["l"], "c": x["c"]})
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
    if hit is None: return 0
    for b in B[hit:]:
        away = (pdc - b["l"]) if d == -1 else (b["h"] - pdc); thru = (b["h"] - pdc) if d == -1 else (pdc - b["l"])
        if thru >= 1.0 and away < 1.0: return 0
        if away >= 1.0: return d
    return 0
ALL, PDC, rows = [], [], []
days = sorted(D)
for i in range(1, len(days)):
    B, P = D[days[i]], D[days[i - 1]]
    if len(B) < 70 or len(P) < 70: continue
    orh = max(b["h"] for b in B if b["m"] < 600); orl = min(b["l"] for b in B if b["m"] < 600)
    pdh, pdl = max(b["h"] for b in P), min(b["l"] for b in P)
    pd = pdc_dir(B, P[-1]["c"])
    best_trade = None
    for d, levels in ((-1, (("ORL", orl), ("PDL", pdl))), (1, (("ORH", orh), ("PDH", pdh)))):
        for name, L in levels:
            brk = next((k for k, b in enumerate(B) if 600 <= b["m"] <= 690 and (b["c"] - L) * d > 0.05), None)
            if brk is None: continue
            ent = rt = None
            for k in range(brk + 1, len(B)):
                b = B[k]
                if b["m"] > 720: break
                if (b["c"] - L) * -d > 0.15: break                       # closed back through: failed break
                near = (L - b["h"] <= 0.30) if d == -1 else (b["l"] - L <= 0.30)
                if near and rt is None: rt = b["h"] if d == -1 else b["l"]
                if rt is not None:
                    rt = max(rt, b["h"]) if d == -1 else min(rt, b["l"])
                    if (d == -1 and b["c"] < b["o"] and b["c"] < B[k - 1]["l"]) or (d == 1 and b["c"] > b["o"] and b["c"] > B[k - 1]["h"]):
                        ent = k; break
            if ent is None: continue
            e = B[ent]["c"]; s = rt + 0.05 if d == -1 else rt - 0.05
            r, bst, x = run(B, ent, d, e, s)
            t = (B[ent]["m"], d, name, r, bst, x)
            if best_trade is None or t[0] < best_trade[0]: best_trade = t     # first retest of the day
    if best_trade:
        m, d, name, r, bst, x = best_trade
        ALL.append((bst / r, bst))
        if pd == d: PDC.append((bst / r, bst))
        rows.append(f"| {days[i]} | {'puts' if d == -1 else 'calls'} | {name} | {fmt(m)} | {'yes' if pd == d else ''} | {bst / r:.1f}R {x} ({bst:.2f} pts, risk {r:.2f}) |")
def summ(name, L):
    if not L: return f"| {name} | 0 | | | | |"
    n = len(L); return (f"| {name} | {n} | {sum(a >= 1 for a, b in L) * 100 // n}% | {sum(a >= 2 for a, b in L) * 100 // n}% | "
                        f"{sum(a >= 3 for a, b in L) * 100 // n}% | {sorted(b for a, b in L)[n // 2]:.2f} |")
txt = ("# Break and retest of the opening range / PDL-PDH (SPY 5m, ~6 months)\n\n| set | trades | reached 1R | 2R | 3R | median best move (SPY pts) |\n|---|---|---|---|---|---|\n"
       + summ("every day (first break-retest)", ALL) + "\n" + summ("after a PDC tap + reversal the same way", PDC) +
       "\n\n| day | side | level | entry ET | after PDC reversal | result |\n|---|---|---|---|---|---|\n" + "\n".join(rows))
os.makedirs("results", exist_ok=True); open("results/break_retest_test.md", "w").write(txt); print(txt[:3500])
