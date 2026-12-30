"""2 PM exit test (Titi, Dec 30). Pearl's SPX trades entered 13:30 to 14:59 ET on a trend day, with the trend, right side of the 200 EMA.
Sell once the 2 PM low (puts; high for calls) is set, or hold to 15:59? Penny's contracts and fills, Alpaca 1m option bars. No orders."""
import csv, datetime as dt, os, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); UTC = dt.timezone.utc
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"], "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"]}
D = "https://data.alpaca.markets"

def pages(url, **p):
    while True:
        j = requests.get(url, headers=H, params=p, timeout=30).json()
        if 'bars' not in j: print('API:', str(j)[:200])
        yield j
        if not j.get("next_page_token"): return
        p["page_token"] = j["next_page_token"]

P = []
for j in pages(f"{D}/v2/stocks/SPY/bars", timeframe="5Min", start="2026-10-05", end="2026-12-30", feed="iex", limit=10000):
    for b in j.get("bars") or []:
        t = dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(ET)
        if dt.time(9, 30) <= t.time() < dt.time(16): P.append((t, b["h"], b["l"], b["c"], b["o"]))
print('SPY bars', len(P), P[:1], P[-1:])
src = open("bots/pearl.py").read()
exec(src[src.index("def ema(vals"):src.index("def mss(g)")])

def opt(sym, day, m0):
    s = dt.datetime.combine(day, dt.time(m0 // 60, m0 % 60), ET).astimezone(UTC); e = dt.datetime.combine(day, dt.time(16), ET).astimezone(UTC)
    out = {}
    for j in pages(f"{D}/v1beta1/options/bars", symbols=sym, timeframe="1Min", start=s.isoformat(), end=e.isoformat(), limit=10000):
        for b in (j.get("bars") or {}).get(sym, []):
            t = dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(ET); out[t.hour * 60 + t.minute] = b
    return out

def at(bb, m):   # first price traded at or after minute m, else the last one before it
    k = [x for x in sorted(bb) if x >= m]
    return bb[k[0]]["o"] if k else bb[max(bb)]["c"]

NAMES = ["hold 15:59", "15:00 sharp", "no new low 15 min", "back over 2 PM open"]
L = ["# 2 PM exit test", "", "| Entry | Contract | Fill | " + " | ".join(NAMES) + " |", "|---" * (3 + len(NAMES)) + "|"]
T = {}
for r in csv.DictReader(open("results/peaks.csv")):
    if r["source"] != "penny" or not r["contract"].startswith("SPXW") or not "13:30" <= r["time_et"] <= "14:59": continue
    day = dt.date.fromisoformat(r["date"]); m0 = int(r["time_et"][:2]) * 60 + int(r["time_et"][3:])
    n0 = dt.datetime.combine(day, dt.time(m0 // 60, m0 % 60), ET); now = lambda: n0
    rth5 = lambda d: [x[:4] for x in P if n0 - dt.timedelta(days=d) <= x[0] and x[0] + dt.timedelta(minutes=5) <= n0]
    s = 1 if r["contract"][10] == "C" else -1
    print(r['date'], r['time_et'], s, ema200_side(), ema_trend())
    if ema200_side() != s or ema_trend()[0] != s: continue
    bb = opt(r["contract"], day, m0); e = float(r["entry"])
    td = [x for x in P if x[0].date() == day and x[0].hour >= 14]
    if not bb or not td: print("no data", r["date"], r["time_et"], r["contract"]); continue
    cap = next((m for m in sorted(bb) if bb[m]["h"] >= 2 * e), None) if m0 < 840 else None   # 13:30 trades take +100%
    ex = {"hold 15:59": 959, "15:00 sharp": 900}
    best = o2 = None; bi = 0
    for i, x in enumerate(td):
        end = x[0].hour * 60 + x[0].minute + 5; o2 = td[0][4]; v = x[1] if s == 1 else -x[2]
        if best is None or v > best: best, bi = v, i
        if end <= m0: continue
        if i - bi >= 3: ex.setdefault("no new low 15 min", end)
        if (x[3] - o2) * s < 0 and i > 0: ex.setdefault("back over 2 PM open", end)
    c = []
    for n in NAMES:
        m = min(ex.get(n, 959), 959)
        px, why = (2 * e, f"+100% {cap//60}:{cap%60:02d}") if cap is not None and cap < m else (at(bb, m), f"{m//60}:{m%60:02d}")
        T.setdefault((r["side"], n), []).append((r["date"], (px - e) * 100)); c.append(f"{(px-e)*100:+.0f} ({why})")
    L.append(f"| {r['date']} {r['time_et']} | {r['contract'][10:]} | {e:.2f} | " + " | ".join(c) + " |")
L += ["", "| Side | Exit | Trades | Days | Winners | Total $ | Without best day $ |", "|---|---|---|---|---|---|---|"]
for (sd, n), v in T.items():
    by = {}
    for d, x in v: by[d] = by.get(d, 0) + x
    tot = sum(x for _, x in v)
    L.append(f"| {sd} | {n} | {len(v)} | {len(by)} | {sum(x > 0 for _, x in v)} | {tot:+.0f} | {tot - max(by.values()):+.0f} |")
open("results/two_pm_exit_bt.md", "w").write("\n".join(L) + "\n"); print("\n".join(L))
