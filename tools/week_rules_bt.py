"""Week test (Titi, Dec 14): last week (Dec 7-11) with the new morning rules for Belle's trades.
New rule (entries before 13:30 ET): out only on a SPY 5m CLOSE past Belle's stop, -70% emergency, Target 1 -> stop to
breakeven, Target 2 -> all out, else 15:57. EOD (13:30+) and bot trades keep what Penny actually did.
Belle's stop/targets come from each Penny run (data/penny_targets_wk.csv). Real 1m option bars, SPY 5m IEX."""
import csv, datetime as dt, os, requests, collections
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); UTC = dt.timezone.utc
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"], "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"]}
D, T = "https://data.alpaca.markets", "https://paper-api.alpaca.markets"
BE = os.environ.get("BE", "1") == "1"
STALL = int(os.environ.get("STALL", "0"))   # minutes with no new SPY extreme after +100% = stall, sell
BOTS = ("ELLA", "EDEN", "ESME", "EVIE", "ORB")
def et(s): return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(ET)
def get(url, p): return requests.get(url, headers=H, params=p, timeout=30).json()
def bars(path, p):
    out, tok = [], None
    while True:
        q = dict(p); 
        if tok: q["page_token"] = tok
        j = get(D + path, q); b = j.get("bars") or []
        out += (b.get(p.get("symbols")) or []) if isinstance(b, dict) else b
        tok = j.get("next_page_token")
        if not tok: return out
peaks = {}
for r in csv.DictReader(open("results/peaks.csv")):
    if r["source"] == "penny": peaks[(r["date"], r["contract"])] = r
rows = []
for r in csv.DictReader(open("data/penny_targets_wk.csv")):
    if not r["order_id"] or not r["symbol"]: continue
    o = requests.get(f"{T}/v2/orders/{r['order_id']}", headers=H, timeout=15).json()
    if not o.get("filled_at"): continue
    e = float(o["filled_avg_price"]); q = int(float(o["filled_qty"])); tf = et(o["filled_at"]); day = tf.date()
    m0 = tf.hour * 60 + tf.minute
    bot = any(b in r["label"].upper() for b in BOTS)
    pk = peaks.get((str(day), r["symbol"]))
    actual = (float(pk["sold"]) - e) * 100 * q if pk and pk["sold"] else None
    new, why = actual, "same (EOD/bot)"
    if not bot and m0 < 810 and r["spy_stop"]:
        stop, t1 = float(r["spy_stop"]), float(r["spy_t1"]) if r["spy_t1"] else None
        t2 = float(r["spy_t2"]) if r["spy_t2"] else None
        d = -1 if r["side"] == "PUTS" else 1
        end = dt.datetime.combine(day, dt.time(16, 0), ET)
        ob = bars("/v1beta1/options/bars", {"symbols": r["symbol"], "timeframe": "1Min", "start": tf.astimezone(UTC).isoformat(), "end": end.astimezone(UTC).isoformat(), "limit": 10000})
        sb = bars("/v2/stocks/SPY/bars", {"timeframe": "1Min", "start": tf.astimezone(UTC).isoformat(), "end": end.astimezone(UTC).isoformat(), "feed": "iex", "limit": 10000})
        s5 = bars("/v2/stocks/SPY/bars", {"timeframe": "5Min", "start": (tf - dt.timedelta(minutes=5)).astimezone(UTC).isoformat(), "end": end.astimezone(UTC).isoformat(), "feed": "iex", "limit": 1000})
        spy = {et(b["t"]).replace(second=0): b for b in sb}
        c5 = {et(b["t"]) + dt.timedelta(minutes=5): b["c"] for b in s5}
        hit1 = False; x = None; armed = False; best_x = None; best_t = tf
        for b in ob:
            t = et(b["t"]); mm = t.hour * 60 + t.minute
            if mm >= 957: x, why = b["o"], "15:57"; break
            if t in c5 and t > tf and (c5[t] - stop) * d <= 0: x, why = b["o"], "5m close past stop"; break
            st = e if (hit1 and BE) else e * 0.30
            if b["l"] <= st: x, why = st, ("breakeven" if (hit1 and BE) else "-70%"); break
            sp = spy.get(t)
            if STALL and sp:
                ext = (sp["l"] if d == -1 else sp["h"])
                if b["h"] >= 2 * e: armed = True
                if best_x is None or (ext - best_x) * d > 0: best_x, best_t = ext, t
                if armed and (t - best_t).total_seconds() >= STALL * 60: x, why = b["c"], f"stall {STALL}m"; break
            if sp and t1 and not hit1 and ((sp["l"] if d == -1 else sp["h"]) - t1) * d >= 0: hit1 = True
            if sp and t2 and hit1 and ((sp["l"] if d == -1 else sp["h"]) - t2) * d >= 0: x, why = b["c"], "Target 2"; break
        if x is None and ob: x, why = ob[-1]["c"], "end"
        if x is not None: new = (x - e) * 100 * q
    rows.append((str(day), f"{tf:%H:%M}", r["label"], q, e, actual, new, why))
rows.sort()
L = ["# Last week (Dec 7-11) with the new morning rules" + ("" if BE else " (NO breakeven at Target 1)"), "",
     "Morning Belle trades: out only on a SPY 5m close past Belle's stop, -70% emergency, BE at Target 1, out at Target 2, else 15:57.",
     "EOD (13:30+) and bot trades: what Penny actually did (unchanged). Sweep hold not included.", "",
     "| Day | Penny actual | New rules | Difference |", "|---|---|---|---|"]
tot = collections.defaultdict(lambda: [0, 0])
for d_, t, lab, q, e, a, n, w in rows:
    if a is None or n is None: continue
    tot[d_][0] += a; tot[d_][1] += n
for d_ in sorted(tot):
    a, n = tot[d_]; L.append(f"| {d_} | {a:+,.0f} | {n:+,.0f} | {n - a:+,.0f} |")
A = sum(v[0] for v in tot.values()); N = sum(v[1] for v in tot.values())
L += [f"| **Week** | **{A:+,.0f}** | **{N:+,.0f}** | **{N - A:+,.0f}** |", "", "| Day | Time | Trade | Qty | Entry | Actual | New | New exit |", "|---|---|---|---|---|---|---|---|"]
for d_, t, lab, q, e, a, n, w in rows:
    L.append(f"| {d_} | {t} | {lab} | {q} | {e:.2f} | {'' if a is None else f'{a:+.0f}'} | {'' if n is None else f'{n:+.0f}'} | {w} |")
open(f"results/week_rules_bt{'' if BE else '_nobe'}{f'_stall{STALL}' if STALL else ''}.md", "w").write("\n".join(L) + "\n"); print("\n".join(L[:14]))
