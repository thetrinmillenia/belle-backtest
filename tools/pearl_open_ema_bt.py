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

def run(tr, edge, stop=.6, onclose=False, bad=None):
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
        if stop and (b[4] if onclose else b[3]) <= e * stop: cash += left * (b[4] if onclose else e * stop); why.append(f"{t:%H:%M} stop"); left = 0; break
        if ct and b[2] >= 2 * e: cash += left * 2 * e; why.append(f"{t:%H:%M} +100%"); left = 0; break
        s = sp.get(t)
        if s:
            fav = s[2] if D > 0 else s[3]
            while left == 2 and tps and (fav - tps[0]) * D >= 0 and b[4] >= e: tps.pop(0); cash += b[4]; left = 1; why.append(f"{t:%H:%M} TP1 {b[4]:.2f}")
            if left == 1 and edge and (fav - edge) * D >= 0: cash += b[4]; left = 0; why.append(f"{t:%H:%M} edge {b[4]:.2f}"); break
        if bad and t in bad and t - t0 >= dt.timedelta(minutes=5):
            cash += left * b[4]; why.append(f"{t:%H:%M} 13 EMA {b[4]:.2f}"); left = 0; break
        if st and not bad and t in five_c and t - t0 >= dt.timedelta(minutes=5) and (five_c[t] - st) * D <= 0:
            cash += left * b[4]; why.append(f"{t:%H:%M} chart {b[4]:.2f}"); left = 0; break
    if left: cash += left * last; why.append(f"15:59 {last:.2f}")
    return (cash - 2 * e) * 100, " / ".join(why)




from concurrent.futures import ThreadPoolExecutor
def emas(seq, step):
    out, a, b = {}, None, None
    for t, c in seq:
        a = c if a is None else c * 2 / 14 + a * 12 / 14; b = c if b is None else c * 2 / 51 + b * 49 / 51
        out[t + dt.timedelta(minutes=step)] = (c, a, b)
    return out
def load(f, rth):
    r = [(dt.datetime.fromisoformat(x["Datetime"]).astimezone(ET), float(x["Close"])) for x in csv.DictReader(open(f))]
    return emas([x for x in r if not rth or dt.time(9, 30) <= x[0].time() < dt.time(16, 0)], 5)
def agg(bs, n):
    g = {}
    for b in bs: g[b[0].replace(minute=b[0].minute // n * n)] = b[4]
    return emas(sorted(g.items()), n)
allspy = bars("/v2/stocks/bars", "SPY", "1Min", at(first - dt.timedelta(days=6), 0, 0), at(rows[-1][0], 23, 0), feed="sip")
E5, S5 = load("data/ESF.csv", False), load("data/GSPC.csv", True)
E3, S3 = agg(allspy, 3), agg([b for b in allspy if dt.time(9, 30) <= b[0].time() < dt.time(16, 0)], 3)
def both(A, B, D, d, k): return {t for t in A if t.date() == d and t in B and (A[t][0] - A[t][k]) * D < 0 and (B[t][0] - B[t][k]) * D < 0} or {0}
pm = defaultdict(list)
for b in allspy:
    if dt.time(4, 0) <= b[0].time() < dt.time(9, 30): pm[b[0].date()].append(b)
V = ["now", "13 5m, -50", "13 3m, -50", "50 5m, -50", "50 3m, -50", "13 5m", "13 3m", "50 5m", "50 3m"]
work = []
for d, t0, sym, D, e in rows:
    prev = [t for t, _ in f5 if t + dt.timedelta(minutes=5) <= t0][-1]
    if side[prev] == D: work.append((d, t0, sym, D, e))
with ThreadPoolExecutor(4) as ex: ops = list(ex.map(lambda r: bars("/v1beta1/options/bars", r[2], "1Min", r[1], at(r[0], 16, 0)), work))
R, F, W, days = [], [], [], set()
for (d, t0, sym, D, e), op in zip(work, ops):
    am = [b for b in s1[d] if b[0] < at(d, 10, 0)]; hi, lo = max(b[2] for b in am), min(b[3] for b in am)
    lv = [(lo if D > 0 else hi) + D * (hi - lo) * f for f in FIBS]
    c = [x for x in stops.get((d, sym), []) if abs((x[0] - t0).total_seconds()) <= 600]
    c = min(c, key=lambda x: abs((x[0] - t0).total_seconds())) if c else (None, None, False)
    tr = (d, t0, sym, D, e, c[1], c[2], op, lv)
    sets = [both(E5, S5, D, d, 1), both(E3, S3, D, d, 1), both(E5, S5, D, d, 2), both(E3, S3, D, d, 2)]
    r = [run(tr, None)] + [run(tr, None, .5, False, x) for x in sets] + [run(tr, None, 0, False, x) for x in sets]
    px = [b for b in s1[d] if b[0] < t0][-1][4]; o = s1[d][0][1]; ph, pl = max(b[2] for b in pm[d]), min(b[3] for b in pm[d])
    W.append(((px - o) * D > 0, (px > ph) if D > 0 else (px < pl), (px < pl) if D > 0 else (px > ph)))
    R.append(r); F.append(d not in days); days.add(d)
    print("T", d, f"{t0:%H:%M}", sym[10:], "first" if F[-1] else "later", "open:" + ("right" if W[-1][0] else "WRONG"), "premkt:" + ("past my side" if W[-1][1] else "past other side" if W[-1][2] else "inside"), "|", " | ".join(f"{x[0]:+.0f}" for x in r))
def line(tag, idx, k): 
    p = [R[i][k][0] for i in idx]
    return f"{tag}: trades {len(p)} total {sum(p):+.0f} wins {sum(x > 0 for x in p)}" + (f" worst {min(p):+.0f} without best {sum(p)-max(p):+.0f}" if p else "")
for nm, idx in (("first", [i for i in range(len(R)) if F[i]]), ("all", list(range(len(R))))):
    for k, n in enumerate(V): print("S", nm, line(n, idx, k))
    for tag, fn in (("right side of 9:30 open", lambda w: w[0]), ("wrong side", lambda w: not w[0]), ("open + past premkt", lambda w: w[0] and w[1]), ("open, inside premkt", lambda w: w[0] and not w[1])):
        j = [i for i in idx if fn(W[i])]
        print("P", nm, line(tag + " now", j, 0), "||", line("13 5m -50", j, 1))
# ---- 10:30 ET read, SPY with premarket, sip
def yr(y): return bars("/v2/stocks/bars", "SPY", "5Min", at(dt.date(y, 1, 1), 0, 0), at(dt.date(y, 12, 30), 23, 0), feed="sip")
with ThreadPoolExecutor(3) as ex: big = [b for x in ex.map(yr, range(2021, 2027)) for b in x]
D5 = defaultdict(list)
for b in big: D5[b[0].date()].append(b)
Z = []
for d, x in sorted(D5.items()):
    p = [b for b in x if dt.time(4, 0) <= b[0].time() < dt.time(9, 30)]; r = [b for b in x if dt.time(9, 30) <= b[0].time() < dt.time(16, 0)]
    if len(r) < 78 or len(p) < 20: continue
    a, z = r[:12], r[12:]; px = a[-1][4]; o = r[0][1]
    Z.append(dict(d=d, px=px, o=o, c=r[-1][4], hi=max(b[2] for b in z), lo=min(b[3] for b in z), ph=max(b[2] for b in p), pl=min(b[3] for b in p)))
def st(tag, L):
    if not L: print("Z", tag, 0); return
    f = [k * (z["c"] - z["px"]) / z["px"] * 7000 for z, k in L]; back = [(z["lo"] <= z["o"]) if k > 0 else (z["hi"] >= z["o"]) for z, k in L]
    fav = [((z["hi"] - z["px"]) if k > 0 else (z["px"] - z["lo"])) > ((z["px"] - z["lo"]) if k > 0 else (z["hi"] - z["px"])) for z, k in L]
    print(f"Z {tag}: n={len(L)} right {sum(v > 0 for v in f)/len(f):.1%} avg {sum(f)/len(f):+.1f} pts fav>against {sum(fav)/len(fav):.0%} back to open {sum(back)/len(back):.0%}")
for nm, Y in (("Aug 2024 on", [z for z in Z if z["d"] >= dt.date(2024, 8, 12)]), ("2021 on", Z), ("2021 to Aug 2024", [z for z in Z if z["d"] < dt.date(2024, 8, 12)])):
    k = lambda z: 1 if z["px"] > z["o"] else -1
    G = [(z, k(z)) for z in Y if z["px"] != z["o"]]
    st(nm + " | all days closed up after 10:30", [(z, 1) for z in Y])
    st(nm + " | 9:30 open alone", G); st(nm + " | over open, calls", [g for g in G if g[1] > 0]); st(nm + " | under open, puts", [g for g in G if g[1] < 0])
    out = [g for g in G if (g[0]["px"] > g[0]["ph"] if g[1] > 0 else g[0]["px"] < g[0]["pl"])]
    st(nm + " | + past premarket level", out); st(nm + " |   calls", [g for g in out if g[1] > 0]); st(nm + " |   puts", [g for g in out if g[1] < 0])
    st(nm + " | inside premarket range", [g for g in G if g[0]["pl"] <= g[0]["px"] <= g[0]["ph"]])
