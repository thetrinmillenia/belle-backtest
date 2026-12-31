"""Research only, no orders, no Discord. Pearl-style SPX morning trades: her current runner exit vs selling the runner
at the VIX1D range edge or the VIX range edge. Uses 1-minute option and SPY bars. Prints to the log."""
import csv, datetime as dt, os
from collections import defaultdict
from zoneinfo import ZoneInfo
import requests
ET = ZoneInfo("America/New_York")
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
B = "https://data.alpaca.markets"
FIBS = (1.0, 1.272, 1.618, 2.0, 2.618)

def bars(url, sym, tf, a, b, **k):
    out, tok = [], None
    while True:
        p = dict(symbols=sym, timeframe=tf, start=a.isoformat(), end=b.isoformat(), limit=10000, **k)
        if tok: p["page_token"] = tok
        r = requests.get(B + url, headers=H, params=p, timeout=30); r.raise_for_status(); j = r.json()
        out += (j.get("bars") or {}).get(sym, []); tok = j.get("next_page_token")
        if not tok: break
    return [(dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00")).astimezone(ET), x["o"], x["h"], x["l"], x["c"]) for x in out]

def daily(sym):
    j = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}", params={"interval": "1d", "range": "6mo"}, headers={"User-Agent": "Mozilla/5.0"}, timeout=20).json()["chart"]["result"][0]
    return {dt.datetime.fromtimestamp(t, ET).date(): c for t, c in zip(j["timestamp"], j["indicators"]["quote"][0]["close"]) if c}

def at(d, h, m): return dt.datetime.combine(d, dt.time(h, m), ET)

stops = defaultdict(list)
for r in csv.DictReader(open("results/alert_targets.csv")):
    d = dt.date.fromisoformat(r["date"]); h, m = map(int, r["time_et"].split(":"))
    if r["spy_stop"]: stops[(d, r["contract"])].append((at(d, h, m), float(r["spy_stop"]), " CT" in r["label"]))
for r in csv.DictReader(open("data/penny_targets_all.csv")):
    t = dt.datetime.fromisoformat(r["created"].replace("Z", "+00:00")).astimezone(ET)
    if r["spy_stop"]: stops[(t.date(), r["symbol"])].append((t, float(r["spy_stop"]), " CT" in r["label"]))

rows, seen = [], set()
for r in csv.DictReader(open("results/peaks.csv")):
    h, m = map(int, r["time_et"].split(":")); k = (r["date"], r["time_et"], r["contract"])
    if r["contract"].startswith("SPXW") and 600 <= h * 60 + m <= 690 and 0.7 <= float(r["entry"]) <= 2.0 and k not in seen:
        seen.add(k); d = dt.date.fromisoformat(r["date"]); rows.append((d, at(d, h, m), r["contract"], 1 if r["side"] == "CALLS" else -1, float(r["entry"])))
rows.sort()
first = min(r[0] for r in rows)
s1 = defaultdict(list)
for b in bars("/v2/stocks/bars", "SPY", "1Min", at(first - dt.timedelta(days=12), 0, 0), at(rows[-1][0], 23, 0), feed="sip"):
    if dt.time(9, 30) <= b[0].time() < dt.time(16, 0): s1[b[0].date()].append(b)
def five(bs):
    g = {}
    for t, o, h, l, c in bs:
        k = t.replace(minute=t.minute // 5 * 5)
        g[k] = (o, h, l, c) if k not in g else (g[k][0], max(g[k][1], h), min(g[k][2], l), c)
    return sorted(g.items())
f5 = [x for d in sorted(s1) for x in five(s1[d])]
v1, v3 = daily("%5EVIX1D"), daily("%5EVIX")
em, side = None, {}
for t, x in f5:
    em = x[3] if em is None else x[3] * 2 / 201 + em * 199 / 201
    side[t] = 1 if x[3] > em else -1

def run(tr, edge):
    d, t0, sym, D, e, st, ct, op, levels = tr
    sp = {b[0]: b for b in s1[d]}; s0 = sp[t0][1]; five_c = {t + dt.timedelta(minutes=5): x[3] for t, x in five(s1[d])}
    tps = [x for x in levels if (x - s0) * D > 0]
    edge = edge if edge and (edge - s0) * D > 0 else None
    left, cash, why, last = 2, 0.0, [], e
    for b in op:
        t = b[0]
        if t <= t0: continue
        if t >= at(d, 15, 59): break
        last = b[4]
        if b[3] <= e * .6: cash += left * e * .6; why.append(f"{t:%H:%M} stop"); left = 0; break
        if ct and b[2] >= 2 * e: cash += left * 2 * e; why.append(f"{t:%H:%M} +100%"); left = 0; break
        s = sp.get(t)
        if s:
            fav = s[2] if D > 0 else s[3]
            while left == 2 and tps and (fav - tps[0]) * D >= 0 and b[4] >= e: tps.pop(0); cash += b[4]; left = 1; why.append(f"{t:%H:%M} TP1 {b[4]:.2f}")
            if left == 1 and edge and (fav - edge) * D >= 0: cash += b[4]; left = 0; why.append(f"{t:%H:%M} edge {b[4]:.2f}"); break
        if st and t in five_c and t - t0 >= dt.timedelta(minutes=5) and (five_c[t] - st) * D <= 0:
            cash += left * b[4]; why.append(f"{t:%H:%M} chart {b[4]:.2f}"); left = 0; break
    if left: cash += left * last; why.append(f"15:59 {last:.2f}")
    return (cash - 2 * e) * 100, " / ".join(why)

res, days, skip = [], set(), defaultdict(int)
for d, t0, sym, D, e in rows:
    prev = [t for t, _ in f5 if t + dt.timedelta(minutes=5) <= t0][-1]
    if side[prev] != D: skip["200 EMA"] += 1; continue
    ps = max(x for x in s1 if x < d); pc = s1[ps][-1][4]
    vv = [v[max(x for x in v if x < d)] for v in (v1, v3)]
    ed = [pc * (1 + D * v / 1587) for v in vv]
    am = [b for b in s1[d] if b[0] < at(d, 10, 0)]; hi, lo = max(b[2] for b in am), min(b[3] for b in am)
    lv = [(lo if D > 0 else hi) + D * (hi - lo) * f for f in FIBS]
    c = [x for x in stops.get((d, sym), []) if abs((x[0] - t0).total_seconds()) <= 600]
    c = min(c, key=lambda x: abs((x[0] - t0).total_seconds())) if c else (None, None, False)
    op = bars("/v1beta1/options/bars", sym, "1Min", t0, at(d, 16, 0))
    if t0 not in {b[0] for b in s1[d]} or not op: skip["no data"] += 1; continue
    tr = (d, t0, sym, D, e, c[1], c[2], op, lv)
    out = [run(tr, x) for x in (None, ed[0], ed[1])]
    s0 = [b for b in s1[d] if b[0] == t0][0][1]
    res.append((d, d not in days, out)); days.add(d)
    print(f"{d} {t0:%H:%M} {sym[10:]} e={e} stop={c[1]} ct={c[2]} first={res[-1][1]} edge1_left={(ed[0]-s0)*D*10.04:.0f} edge2_left={(ed[1]-s0)*D*10.04:.0f} | now {out[0][0]:+.0f} [{out[0][1]}] | VIX1D {out[1][0]:+.0f} [{out[1][1]}] | VIX {out[2][0]:+.0f} [{out[2][1]}]")
print("skipped", dict(skip))
for nm, x in (("first of day", [r for r in res if r[1]]), ("all", res)):
    for i, n in enumerate(("current", "VIX1D edge", "VIX edge")):
        p = [r[2][i][0] for r in x]
        print(f"{nm} | {n}: trades {len(p)} total {sum(p):+.0f} wins {sum(q > 0 for q in p)} without best {sum(p) - max(p):+.0f} | changed {sum(r[2][i][0] != r[2][0][0] for r in x)}")
