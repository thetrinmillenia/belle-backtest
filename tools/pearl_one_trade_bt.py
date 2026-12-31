"""Research only: no orders, no Discord. One SPX 0DTE trade a day after the 30 minute opening range breaks and holds.
Prices are option TRADES on 1-minute bars. Buys pay 0.05 more and market sales get 0.05 less. No fees.
N = how many of the latest days (default 250). Reads are slowed down so the live bots keep their share of the data limit."""
import datetime as dt, os, sys, time
from collections import defaultdict
from statistics import median
from zoneinfo import ZoneInfo
import requests
ET = ZoneInfo("America/New_York"); N = int(os.environ.get("N", "250")); GAP = 0.65
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
B = "https://data.alpaca.markets"; last = [0.0]
def at(d, m): return dt.datetime.combine(d, dt.time(m // 60, m % 60), ET)
def fetch(url, syms, a, b, tf="1Min", **k):
    out, tok = defaultdict(list), None
    while True:
        p = dict(symbols=",".join(syms), timeframe=tf, start=a.isoformat(), end=b.isoformat(), limit=10000, **k)
        if tok: p["page_token"] = tok
        for tr in range(5):
            time.sleep(max(0, GAP - (time.time() - last[0]))); last[0] = time.time()
            r = requests.get(B + url, headers=H, params=p, timeout=30)
            if r.status_code != 429: break
            time.sleep(20)
        r.raise_for_status(); j = r.json()
        for s, v in (j.get("bars") or {}).items():
            for x in v:
                t = dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00")).astimezone(ET); lo_, hi_ = min(x["o"], x["c"]), max(x["o"], x["c"])
                out[s].append((t.date(), t.hour * 60 + t.minute, x["o"], min(x["h"], 2 * hi_), max(x["l"], lo_ / 2), x["c"]))   # bad prints capped, same rule as Raven
        tok = j.get("next_page_token")
        if not tok: return out
def yd(sym):
    j = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}", params={"interval": "1d", "range": "2y"}, headers={"User-Agent": "Mozilla/5.0"}, timeout=20).json()["chart"]["result"][0]
    return {dt.datetime.fromtimestamp(t, ET).date(): c for t, c in zip(j["timestamp"], j["indicators"]["quote"][0]["close"]) if c}
spx, v1, v3 = yd("%5EGSPC"), yd("%5EVIX1D"), yd("%5EVIX")
end = dt.date(2026, 12, 30); start = end - dt.timedelta(days=int(N * 1.5) + 6)
S = defaultdict(dict)
for d, m, o, h, l, c in fetch("/v2/stocks/bars", ["SPY"], at(start, 0), at(end, 1200), feed="sip")["SPY"]: S[d][m] = (o, h, l, c)
alld = [d for d in sorted(S) if sum(570 <= m < 960 for m in S[d]) > 380 and d in spx]
def agg(x, a, n):
    v = [x[m] for m in range(a, a + n) if m in x]
    return (v[0][0], max(q[1] for q in v), min(q[2] for q in v), v[-1][3]) if v else None
def signals(d):
    """{'hold': (minute, side), 'retest': (minute, side)}: minute = first minute after the signal candle closed."""
    x = S[d]; o = agg(x, 570, 30); hi, lo = o[1], o[2]; out, first = {}, None
    side = lambda c: 1 if c > hi else -1 if c < lo else 0
    c15 = {a: side(agg(x, a, 15)[3]) for a in range(600, 750, 15) if agg(x, a, 15)}
    for a in sorted(c15):
        if c15[a] and first is None: first = (a + 15, c15[a])
        if c15[a] and c15.get(a - 15) == c15[a]: out["hold"] = (a + 15, c15[a]); break
    if first:
        t, D = first; edge = hi if D > 0 else lo; touched = False
        for a in range(t, 750, 5):
            b = agg(x, a, 5)
            if not b: continue
            if (b[2] <= edge if D > 0 else b[1] >= edge): touched = True
            if touched and (b[3] - edge) * D > 0: out["retest"] = (a + 5, D); break
            if (b[3] - (lo if D > 0 else hi)) * D < 0: break
    return out
T = []
for i, d in enumerate(alld):
    if i == 0 or d not in alld[-N:]: continue
    p = alld[i - 1]
    if p not in v1 or p not in v3: continue
    for kind, (m, D) in signals(d).items():
        px = S[d].get(m, S[d].get(m - 1))[0]; ratio = spx[p] / S[p][959][3] if 959 in S[p] else 10.04; at_ = px * ratio
        off = 35 if m < 720 else 10          # Belle's and Penny's strike rule by time of day, then one strike at a time to fit $0.70 to $2.00
        base = int(round((at_ + D * off) / 5)) * 5; ks = [base + D * 5 * j for j in range(-10, 21)]
        occ = lambda k: f"SPXW{d:%y%m%d}{'C' if D > 0 else 'P'}{k * 1000:08d}"
        q = fetch("/v1beta1/options/bars", [occ(k) for k in ks], at(d, m), at(d, m + 4))
        pr = {k: q[occ(k)][0][2] + .05 for k in ks if q.get(occ(k))}
        main = next((k for k in ks[10:] if pr.get(k, 9) <= 2.0), None)
        if main is None or pr[main] < .7: main = next((k for k in reversed(ks[:11]) if .7 <= pr.get(k, 0) <= 2.0), None)
        if main is None: continue
        near, far = main - 5 * D, main + 5 * D
        mate = near if pr.get(near, 9) <= 2.0 else far
        c1 = next((k for k in ks[:-1] if k in pr and k + 5 * D in pr and pr[k] + pr[k + 5 * D] <= 2.5), None)
        names = {"main": main, "mate": mate, **({"p1": c1, "p2": c1 + 5 * D} if c1 else {})}
        o = fetch("/v1beta1/options/bars", sorted({occ(k) for k in names.values()}), at(d, m), at(d, 960))
        legs = {n: [b for b in o.get(occ(names[n]), []) if b[1] < 960] if n in names else [] for n in ("main", "mate", "p1", "p2")}
        if not legs["main"] or not legs["mate"]: continue
        pre = [S[d][z] for z in S[d] if 240 <= z < 570]; ph, pl = max(z[1] for z in pre), min(z[2] for z in pre)
        tg = [("premkt", ph if D > 0 else pl)] + [(n, S[p][959 if 959 in S[p] else max(S[p])][3] * (1 + D * v[p] / 1587)) for n, v in (("v1", v1), ("v3", v3))]
        T.append(dict(d=d, kind=kind, m=m, D=D, px=px, legs=legs, k=main, tg=tg, ahead=(tg[0][1] - px) * D > 0))
        if N < 20: print("T", d, kind, f"{m//60}:{m%60:02d}", "C" if D > 0 else "P", main, {n: (v[0][2] if v else None) for n, v in legs.items()}, "premkt ahead" if T[-1]["ahead"] else "premkt passed")
def leg(t, name, stop, plan, tp=10.0):
    """P/L in dollars of one contract."""
    b = t["legs"][name]
    if not b: return None
    e = b[0][2] + .05; m0 = t["m"]; x = S[t["d"]]; D = t["D"]; prev = None
    lim = {"noon": max(720, m0 + 30), "4h": m0 + 240, "2h": 959, "close": 959}[plan]; checked = False
    for _, m, o, h, l, c in b:
        if m >= lim: return (max(c - .05, 0) - e) * 100
        if plan == "2h" and not checked and m >= m0 + 120:
            checked = True; ex = [x[z] for z in range(m0, m) if z in x]
            left = any((lv - t["px"]) * D > 0 and not any((q[1] >= lv if D > 0 else q[2] <= lv) for q in ex) for _, lv in t["tg"])
            if c <= e or not left: return (max(c - .05, 0) - e) * 100
        if m > m0:
            if stop and l <= e * stop: return (max(min(o, e * stop) - .05, 0) - e) * 100
            if h >= e * (1 + tp): return e * tp * 100
        prev = c
    return (max(prev - .05, 0) - e) * 100
STRUCT = {"1 contract": ("main",), "2 same strike": ("main", "main"), "2 neighbors": ("mate", "main"), "2 neighbors, $250 total": ("p1", "p2")}
def rep(tag, A, names, stop, plan, tps=(10.0, 10.0)):
    pl, wk, cost = {}, defaultdict(float), []
    for t in A:
        v = [leg(t, n, stop, plan, tps[i]) for i, n in enumerate(names)]
        if None in v: continue
        pl[t["d"]] = sum(v); wk[t["d"].isocalendar()[:2]] += sum(v); cost.append(sum(t["legs"][n][0][2] for n in names) * 100)
    p = sorted(pl.values())
    if not p: return
    half = sorted(pl)[len(pl) // 2]
    print(f"R {tag}: days {len(p)} total {sum(p):+.0f} without best 3 {sum(p[:-3]):+.0f} | 1st half {sum(v for d, v in pl.items() if d < half):+.0f} 2nd {sum(v for d, v in pl.items() if d >= half):+.0f} | win days {sum(x > 0 for x in p)/len(p):.0%} worst day {p[0]:+.0f} days under -200: {sum(x < -200 for x in p)} | losing weeks {sum(w < 0 for w in wk.values())} of {len(wk)} worst week {min(wk.values()):+.0f} | typical cost {median(cost):.0f}")
def peak(t, name):
    b = t["legs"][name]; e = b[0][2] + .05; z = [(q[1], q[3] / e - 1) for q in b if q[1] > t["m"]]
    return (max(v for _, v in z) if z else -1, {n: next((m - t["m"] for m, v in z if v >= n), None) for n in (1, 2, 5, 10)}, min([q[4] / e - 1 for q in b if q[1] > t["m"]] or [0]))
for kind in ("hold", "retest"):
    A = [t for t in T if t["kind"] == kind]
    if not A: continue
    print("==", kind, len(A), "days", A[0]["d"], A[-1]["d"], "calls", sum(t["D"] > 0 for t in A))
    for n in ("main", "mate"):
        P = [peak(t, n) for t in A]; f = lambda L, k: f"{sum(p[1][k] is not None for p in L)}/{len(L)}"
        print("H", kind, n, {f"+{k*100}%": f(P, k) for k in (1, 2, 5, 10)}, "dipped 50% first before +100%", sum(p[1][1] is not None and leg(t, n, .5, "close", 1.0) < 0 for p, t in zip(P, A)))
        for lab, g in (("premkt target ahead", [p for p, t in zip(P, A) if t["ahead"]]), ("premkt target passed", [p for p, t in zip(P, A) if not t["ahead"]]), ("calls", [p for p, t in zip(P, A) if t["D"] > 0]), ("puts", [p for p, t in zip(P, A) if t["D"] < 0])):
            if g: print("H  ", lab, {f"+{k*100}%": f(g, k) for k in (1, 2, 5, 10)})
    hit = [(t, peak(t, "main")) for t in A]; hit = [h for h in hit if h[1][1][1] is not None]
    for lab, g in (("+100% within 30 min", [h for h in hit if h[1][1][1] <= 30]), ("31 to 120 min", [h for h in hit if 30 < h[1][1][1] <= 120]), ("after 2 hours", [h for h in hit if h[1][1][1] > 120])):
        if g: print("F", kind, lab, len(g), "then +200%", sum(h[1][1][2] is not None for h in g), "+500%", sum(h[1][1][5] is not None for h in g), "+1000%", sum(h[1][1][10] is not None for h in g))
    for sn, names in STRUCT.items():
        for stop in (None, .5):
            for plan in ("noon", "2h", "4h", "close"): rep(f"{kind} | {sn} | {'no stop' if stop is None else '-50% stop'} | {plan}", A, names, stop, plan)
    for sn in STRUCT:
        for stop in (None, .5):
            for tn, tp in (("all at +100%", (1.0, 1.0)), ("all at +200%", (2.0, 2.0)), ("first +100%, second to +1000%", (1.0, 10.0)), ("first +200%, second to +1000%", (2.0, 10.0))):
                if sn == "1 contract" and "first" in tn: continue
                rep(f"{kind} | {sn} | {'no stop' if stop is None else '-50% stop'} | {tn}", A, STRUCT[sn], stop, "close", tp)
    for lab, g in (("in by 11:00 ET", [t for t in A if t["m"] <= 660]), ("in after 11:00 ET", [t for t in A if t["m"] > 660]), ("calls", [t for t in A if t["D"] > 0]), ("puts", [t for t in A if t["D"] < 0])):
        for sn in ("1 contract", "2 neighbors, $250 total"):
            for plan in ("noon", "close"): rep(f"{kind} | {lab} | {sn} | -50% stop | {plan}", g, STRUCT[sn], .5, plan)
            rep(f"{kind} | {lab} | {sn} | -50% stop | all at +200%", g, STRUCT[sn], .5, "close", (2.0, 2.0))
    for lab, g in (("premkt target ahead", [t for t in A if t["ahead"]]), ("premkt target passed", [t for t in A if not t["ahead"]])):
        for plan in ("2h", "close"): rep(f"{kind} | {lab} | 2 neighbors | -50% stop | {plan}", g, STRUCT["2 neighbors"], .5, plan)
