"""All-history test (Titi, Dec 14): every Penny trade since Oct 16 replayed with the Dec 14 rules.
MORNING (before 13:30), Belle trades on trend days: out only on a SPY 5m close past Belle's stop, -70% emergency,
  breakeven at Target 1, all out at Target 2, else 15:57. Other morning trades: what Penny actually did.
EOD (13:30+), Belle and the EOD bots: hold 30 min on the day's first EOD trade (15 before 15:00, 5 after) with only the
  -70% emergency stop, then -60% SPX / -50% SPY, breakeven once +100%, NO +200% sale, NO trail; SPX out 15:59, SPY 15:44.
Real 1m option bars and SPY 5m IEX. Also: how long the exit problem has been going on (week by week), and first vs
middle vs last trade of the day."""
import csv, datetime as dt, os, requests, collections
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); UTC = dt.timezone.utc
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"], "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"]}
D, T = "https://data.alpaca.markets", "https://paper-api.alpaca.markets"
def et(s): return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(ET)
def bars(path, p, key=None):
    out, tok = [], None
    while True:
        q = dict(p)
        if tok: q["page_token"] = tok
        j = requests.get(D + path, headers=H, params=q, timeout=30).json(); b = j.get("bars") or []
        out += (b.get(key) or []) if isinstance(b, dict) else b
        tok = j.get("next_page_token")
        if not tok: return out
peaks = {(r["date"], r["contract"]): r for r in csv.DictReader(open("results/peaks.csv")) if r["source"] == "penny"}
runs = [r for r in csv.DictReader(open("data/penny_targets_all.csv")) if r["order_id"] and r["symbol"]]
trend_by = {}
for r in runs:
    if r["trend"]: trend_by[(r["created"][:10], r["created"][11:16], r["side"])] = r["trend"] == "True"
def trend_of(r):
    t0 = dt.datetime.fromisoformat(r["created"].replace("Z", "+00:00"))
    for k in range(-2, 3):
        x = (t0 + dt.timedelta(minutes=k)).isoformat()
        v = trend_by.get((x[:10], x[11:16], r["side"]))
        if v is not None: return v
    return False
rows = []
# Dec 14: the paper account was reset on Dec 8, so older orders are gone. Trades come from results/peaks.csv
# (every Penny entry and exit since Oct 16); Belle's stop / targets / trend flag come from the matching Penny run.
tg = collections.defaultdict(list)
for r in runs:
    c = dt.datetime.fromisoformat(r["created"].replace("Z", "+00:00")).astimezone(ET)
    tg[(c.date(), r["symbol"])].append((c, r))
for p in csv.DictReader(open("results/peaks.csv")):
    if p["source"] != "penny" or not p["sold"] or not p["entry"]: continue
    day = dt.date.fromisoformat(p["date"])
    if day >= dt.date(2026, 12, 14): continue
    hh, mm = map(int, p["time_et"].split(":")); tf = dt.datetime.combine(day, dt.time(hh, mm), ET)
    cand = sorted(tg.get((day, p["contract"]), []), key=lambda z: abs((z[0] - tf).total_seconds()))
    r = cand[0][1] if cand and abs((cand[0][0] - tf).total_seconds()) <= 600 else None
    lab = (r["label"] if r else "").upper()
    who = next((b for b in ("ELLA", "EDEN", "ESME", "EVIE", "ORB") if b in lab), "BELLE")
    e = float(p["entry"]); q = int(p["qty"] or 1)
    actual = (float(p["sold"]) - e) * 100 * q
    side = p["side"]
    rows.append(dict(day=day, m0=hh * 60 + mm, tf=tf, sym=p["contract"], who=who, q=q, e=e, actual=actual, new=actual, how="same",
                     stop=float(r["spy_stop"]) if r and r["spy_stop"] else None, t1=float(r["spy_t1"]) if r and r["spy_t1"] else None,
                     t2=float(r["spy_t2"]) if r and r["spy_t2"] else None, d=-1 if side == "PUTS" else 1, trend=(trend_of(r) if r else False)))
first_eod = {}
for x in sorted(rows, key=lambda x: x["tf"]):
    if x["m0"] >= 810 and x["who"] != "ORB": first_eod.setdefault(x["day"], x["m0"])
for x in rows:
    morning_rule = x["m0"] < 810 and x["who"] == "BELLE" and x["trend"] and x["stop"]
    eod_rule = x["m0"] >= 810 and x["who"] != "ORB"
    if not (morning_rule or eod_rule): continue
    day, tf, e, d = x["day"], x["tf"], x["e"], x["d"]
    spx = x["sym"].startswith("SPXW")
    out_m = 957 if morning_rule else (959 if spx else 944)
    end = dt.datetime.combine(day, dt.time(16, 0), ET)
    ob = bars("/v1beta1/options/bars", {"symbols": x["sym"], "timeframe": "1Min", "start": (tf + dt.timedelta(minutes=1)).astimezone(UTC).isoformat(), "end": end.astimezone(UTC).isoformat(), "limit": 10000}, x["sym"])
    if not ob: continue
    if morning_rule:
        sb = bars("/v2/stocks/SPY/bars", {"timeframe": "1Min", "start": tf.astimezone(UTC).isoformat(), "end": end.astimezone(UTC).isoformat(), "feed": "iex", "limit": 10000})
        s5 = bars("/v2/stocks/SPY/bars", {"timeframe": "5Min", "start": (tf - dt.timedelta(minutes=5)).astimezone(UTC).isoformat(), "end": end.astimezone(UTC).isoformat(), "feed": "iex", "limit": 1000})
        spy = {et(b["t"]): b for b in sb}; c5 = {et(b["t"]) + dt.timedelta(minutes=5): b["c"] for b in s5}
    hold = 30 if (eod_rule and abs(x["m0"] - first_eod.get(day, -99)) <= 3) else (15 if x["m0"] < 900 else 5)
    peak, hit1, px, how = e, False, None, ""
    for b in ob:
        t = et(b["t"]); mm = t.hour * 60 + t.minute
        if mm >= out_m: px, how = b["o"], f"{out_m // 60}:{out_m % 60:02d}"; break
        if morning_rule:
            if t in c5 and (c5[t] - x["stop"]) * d <= 0: px, how = b["o"], "5m close past stop"; break
            st = e if hit1 else e * 0.30
            if b["l"] <= st: px, how = st, ("breakeven" if hit1 else "-70%"); break
            sp = spy.get(t)
            if sp and x["t1"] and not hit1 and ((sp["l"] if d == -1 else sp["h"]) - x["t1"]) * d >= 0: hit1 = True
            if sp and x["t2"] and hit1 and ((sp["l"] if d == -1 else sp["h"]) - x["t2"]) * d >= 0: px, how = b["c"], "Target 2"; break
        else:
            inhold = mm - x["m0"] < hold and peak < 2 * e
            st = e * 0.30 if inhold else e * (0.40 if spx else 0.50)
            if peak >= 2 * e: st = max(st, e)
            if b["l"] <= st: px, how = st, ("-70%" if inhold else ("breakeven" if peak >= 2 * e else ("-60%" if spx else "-50%"))); break
            peak = max(peak, b["h"])
    if px is None: px, how = ob[-1]["c"], "end"
    x["new"], x["how"] = (px - e) * 100 * x["q"], how
# reports
L = ["# All trades since Oct 16 with the Dec 14 rules", "",
     "Morning Belle trades on trend days: chart stop (5m close), -70% emergency, BE at T1, out at T2. EOD (Belle + EOD bots): loss stops kept, no +200% sale, no trail, SPX to 15:59, SPY to 15:44. Everything else as Penny did it.", ""]
wk = collections.defaultdict(lambda: [0.0, 0.0, 0])
for x in rows:
    w = x["day"] - dt.timedelta(days=x["day"].weekday()); wk[w][0] += x["actual"]; wk[w][1] += x["new"]; wk[w][2] += 1
L += ["## Week by week (how long the exit problem has been going on)", "", "| Week of | Trades | Penny actual | Dec 14 rules | Difference |", "|---|---|---|---|---|"]
for w in sorted(wk):
    a, n, c = wk[w]; L.append(f"| {w} | {c} | {a:+,.0f} | {n:+,.0f} | {n - a:+,.0f} |")
A = sum(v[0] for v in wk.values()); N = sum(v[1] for v in wk.values())
L += [f"| **All** | {len(rows)} | **{A:+,.0f}** | **{N:+,.0f}** | **{N - A:+,.0f}** |", ""]
for name, f in (("Morning (before 13:30)", lambda x: x["m0"] < 810), ("EOD (13:30+)", lambda x: x["m0"] >= 810)):
    g = [x for x in rows if f(x)]
    L.append(f"- {name}: {len(g)} trades, actual {sum(x['actual'] for x in g):+,.0f}, Dec 14 rules {sum(x['new'] for x in g):+,.0f}")
L.append("")
# first / middle / last Belle trade of the day (alerts = SPX+SPY within 2 min)
bel = sorted([x for x in rows if x["who"] == "BELLE"], key=lambda x: x["tf"])
byday = collections.defaultdict(list)
for x in bel: byday[x["day"]].append(x)
pos = collections.defaultdict(lambda: [0, 0.0, 0.0])
for dday, g in byday.items():
    alerts = []
    for x in g:
        if alerts and (x["tf"] - alerts[-1][0]["tf"]).total_seconds() <= 120: alerts[-1].append(x)
        else: alerts.append([x])
    for i, a in enumerate(alerts):
        k = "first" if i == 0 else ("last" if i == len(alerts) - 1 else "middle")
        pos[k][0] += 1; pos[k][1] += sum(x["actual"] for x in a); pos[k][2] += sum(x["new"] for x in a)
L += ["## Belle's first, middle and last alert of the day", "", "| Alert | Count | Actual | Dec 14 rules | Per alert (rules) |", "|---|---|---|---|---|"]
for k in ("first", "middle", "last"):
    c, a, n = pos[k]
    if c: L.append(f"| {k} | {c} | {a:+,.0f} | {n:+,.0f} | {n / c:+,.0f} |")
L += ["", "## By time of entry (Dec 14 rules)", "", "| Block ET | Trades | Actual | Dec 14 rules |", "|---|---|---|---|"]
blk = collections.defaultdict(lambda: [0, 0.0, 0.0])
for x in rows:
    b = f"{x['m0'] // 60:02d}:{'00' if x['m0'] % 60 < 30 else '30'}"; blk[b][0] += 1; blk[b][1] += x["actual"]; blk[b][2] += x["new"]
for b in sorted(blk):
    c, a, n = blk[b]; L.append(f"| {b} | {c} | {a:+,.0f} | {n:+,.0f} |")
with open("results/history_trades.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["date", "min", "who", "sym", "trend", "actual", "new", "how"])
    for x in rows: w.writerow([x["day"], x["m0"], x["who"], x["sym"], x["trend"], round(x["actual"], 2), round(x["new"], 2), x["how"]])
open("results/history_bt.md", "w").write("\n".join(L) + "\n"); print("\n".join(L))
