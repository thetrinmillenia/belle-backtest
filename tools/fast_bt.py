"""Titi, Dec 16: SPX holds: sell when price moves away fast from the best price, the manual rules, and ES / NQ divergence. Real 1m option prices of every contract bought. No orders."""
import csv, os, time, collections, statistics as S, datetime as dt, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York")
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
f = lambda x: float(x) if x not in ("", None) else None
mm = lambda t: int(t[:2]) * 60 + int(t[3:5])
R = [r for r in csv.DictReader(open("results/peaks.csv")) if int(r["qty"] or 0) and r["entry"] and r["peak"]]
by = collections.defaultdict(set)
for r in R: by[r["date"]].add(r["contract"])
BARS = {}
for d, cs in sorted(by.items()):
    day = dt.date.fromisoformat(d); p = {"symbols": ",".join(cs), "timeframe": "1Min", "start": dt.datetime.combine(day, dt.time(9, 30), ET).isoformat(), "end": dt.datetime.combine(day, dt.time(16, 0), ET).isoformat(), "limit": 10000}
    while True:
        for i in range(6):
            x = requests.get("https://data.alpaca.markets/v1beta1/options/bars", headers=H, params=p, timeout=60)
            if x.status_code == 200: break
            time.sleep(6)
        if x.status_code != 200: print(d, x.text[:80]); break
        j = x.json()
        for s, b in (j.get("bars") or {}).items():
            for y in b:
                t = dt.datetime.fromisoformat(y["t"].replace("Z", "+00:00")).astimezone(ET)
                BARS.setdefault((d, s), {})[t.hour * 60 + t.minute] = (y["o"], y["h"], y["l"], y["c"])
        if not j.get("next_page_token"): break
        p["page_token"] = j["next_page_token"]
T = []
for r in R:
    B = BARS.get((r["date"], r["contract"]))
    if not B: continue
    t = mm(r["time_et"]); P = [(m, *[v / float(r["entry"]) for v in B[m]]) for m in sorted(B) if t < m < 960]
    if not P: continue
    x = f(r["sold"]) if f(r["sold"]) is not None else f(r["close_1559"]) or 0
    T.append(dict(d=r["date"], t=t, root=r["contract"][:3], side=r["side"], P=P, act=x / float(r["entry"]) - 1, cost=float(r["entry"]) * int(r["qty"]) * 100))
print("trades", len(T), T[0]["d"], T[-1]["d"])

import glob, bisect
SL = 0.97
def stock(sym, tf, start):
    out, tok = {}, None
    while True:
        p = {"timeframe": tf, "feed": "sip", "start": start, "end": "2026-12-16T21:00:00Z", "limit": 10000}
        if tok: p["page_token"] = tok
        for i in range(8):
            r = requests.get(f"https://data.alpaca.markets/v2/stocks/{sym}/bars", headers=H, params=p, timeout=60)
            if r.status_code == 200: break
            time.sleep(8)
        j = r.json()
        for x in j.get("bars") or []:
            t = dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00")).astimezone(ET); m = t.hour * 60 + t.minute
            if 570 <= m < 960: out.setdefault(str(t.date()), {})[m] = (x["o"], x["h"], x["l"], x["c"])
        tok = j.get("next_page_token")
        if not tok: return out
# ---------- 1. divergence ----------
def five(M):
    out = []
    for m in range(570, 960, 5):
        g = [M[k] for k in range(m, m + 5) if k in M]
        if g: out.append((m, g[0][0], max(x[1] for x in g), min(x[2] for x in g), g[-1][3]))
    return out
hm = lambda m: f"{m//60}:{m%60:02d}"
def diverge(A, B, k, label, show=()):
    """A = ES/SPY, B = NQ/QQQ as {day: {minute: ohlc}}; k = points per unit of A."""
    ev, hind = [], collections.Counter()
    for d in sorted(set(A) & set(B)):
        a, b = five(A[d]), five(B[d])
        if len(a) < 76 or len(b) < 76: continue
        n = min(len(a), len(b)); a, b = a[:n], b[:n]
        for s in (1, -1):      # 1 = lows (calls), -1 = highs (puts)
            fa, fb = [x[3] if s == 1 else -x[2] for x in a], [x[3] if s == 1 else -x[2] for x in b]
            # hindsight: at the final low / high of one, had the other already put in its own more than 15 minutes earlier or later
            ia, ib = fa.index(min(fa)), fb.index(min(fb)); gap = abs(ia - ib) * 5
            hind["days"] += s == 1; hind[(s, "split>15m")] += gap > 15; hind[(s, "split>60m")] += gap > 60
            i = 6
            while i < n - 3:
                pa, pb = min(fa[:i]), min(fb[:i]); la = i - fa.index(pa); lb = i - fb.index(pb)
                na, nb = fa[i] < pa and la >= 3, fb[i] < pb and lb >= 3
                if not (na or nb): i += 1; continue
                e = i + 2; wa, wb = min(fa[i:e + 1]) < pa, min(fb[i:e + 1]) < pb
                both = wa and wb; ext = min(min(fa[i:e + 1]), pa); c = a[e][4]; t = a[e][0] + 5
                back = (a[e][4] * s > pa) and (b[e][4] * s > pb)
                fut = range(e + 1, n)
                held = all(fa[j] >= ext for j in fut)
                hb = all(fb[j] >= min(fb[:e + 1]) for j in fut)
                mv = lambda q: (a[min(e + q, n - 1)][4] - c) * s * k
                ev.append(dict(d=d, s=s, t=t, both=both, back=back, held=held and hb, m30=mv(6), m60=mv(12), mc=(a[-1][4] - c) * s * k,
                               fav=max([((a[j][2] if s == 1 else -a[j][3]) - c * s) * k for j in fut] or [0]), adv=max([(c * s - fa[j]) * k for j in fut] or [0]), who="" if both else ("ES" if wa else "NQ")))
                if d in show: x = ev[-1]; print("  ", d, "LOW " if s == 1 else "HIGH", hm(a[i][0]), "both broke" if both else f"DIVERGENCE only {x['who']} broke", "closed back" if back else "", f"held {x['held']} 60m {x['m60']:+.0f} best {x['fav']:+.0f} against {x['adv']:.0f}")
                i = e + 1
    nd = hind["days"]
    print(f"\n== {label}: {nd} days. Final lows more than 15m apart {hind[(1,'split>15m')]/nd:.0%} (60m {hind[(1,'split>60m')]/nd:.0%}), highs {hind[(-1,'split>15m')]/nd:.0%} (60m {hind[(-1,'split>60m')]/nd:.0%})")
    dv = {(x["d"], x["s"]) for x in ev if not x["both"]}; print(f"   days with a divergence at a new low {sum(s==1 for _,s in dv)/nd:.0%}, at a new high {sum(s==-1 for _,s in dv)/nd:.0%}, either {len({d for d,_ in dv})/nd:.0%}")
    days = sorted({x["d"] for x in ev}); cut = days[len(days) // 2]
    def sh(nm, g):
        if not g: return
        q = lambda f: 100 * sum(f(x) for x in g) / len(g)
        h = [S.mean([x["m60"] for x in g if (x["d"] < cut) == z] or [0]) for z in (True, False)]
        print(f"{nm:46s} n={len(g):4d} held to close {q(lambda x: x['held']):3.0f}% | 60m right {q(lambda x: x['m60']>0):3.0f}% avg {S.mean(x['m60'] for x in g):+5.1f} (halves {h[0]:+.1f} {h[1]:+.1f}) | close {S.mean(x['mc'] for x in g):+5.1f} | best {S.median(x['fav'] for x in g):5.1f} against {S.median(x['adv'] for x in g):5.1f} | ran 20+ {q(lambda x: x['fav']>=20):.0f}%")
    for s, nm in ((1, "LOW -> up"), (-1, "HIGH -> down")):
        for w, lo, hi in (("all day", 600, 945), ("to 12:30", 600, 750), ("13:30 on", 810, 945)):
            g = [x for x in ev if x["s"] == s and lo <= x["t"] <= hi]
            sh(f"{nm} {w} DIVERGENCE", [x for x in g if not x["both"]]); sh(f"{nm} {w} divergence + closed back", [x for x in g if not x["both"] and x["back"]]); sh(f"{nm} {w} both broke", [x for x in g if x["both"]]); sh(f"{nm} {w} both broke + closed back", [x for x in g if x["both"] and x["back"]])
    return ev
def fut(sym):
    out = {}
    for p in glob.glob(f"data/archive/{sym}_*_1m.csv"):
        d = os.path.basename(p)[len(sym) + 1:][:10]
        for r in csv.DictReader(open(p)):
            t = r["Datetime"]; m = int(t[11:13]) * 60 + int(t[14:16])
            if t[:10] == d and 570 <= m < 960: out.setdefault(d, {})[m] = tuple(float(r[k]) for k in ("open", "high", "low", "close"))
    return out
ES, NQ = fut("ES"), fut("NQ")
diverge(ES, NQ, 1, "ES vs NQ (futures)", show=[str(dt.date(2026, 12, x)) for x in (10, 11, 14, 15, 16)])
SPY, QQQ = stock("SPY", "1Min", "2024-01-02"), stock("QQQ", "1Min", "2024-01-02")
EV = diverge(SPY, QQQ, 10, "SPY vs QQQ (x10 = SPX points)")
# ---------- 2. SPX exits ----------
DIV = collections.defaultdict(list)
for x in EV:
    if not x["both"]: DIV[(x["d"], x["s"])].append(x["t"])
def sim(x, arm=None, trail=None, fast=None, pts=None, stop=None, tgt=None, cut30=None, clock=None, div=None):
    """fast=(drop, minutes): once best >= arm, sell when the close is drop% under the best and the best is at most `minutes` old.
    pts=(points, minutes): same on SPX itself. Sales fill at the next minute's open less 3%."""
    P, t0, s = x["P"], x["t"], 1 if x["side"] == "CALLS" else -1
    U = SPY.get(x["d"], {}); best, bt, hi, ht = 1, t0, None, t0
    for i, (m, o, h, l, c) in enumerate(P):
        nxt = (P[i + 1][1] if i + 1 < len(P) else c) * SL - 1
        if stop and m - t0 >= 5 and l <= stop: return min(o, stop) * SL - 1
        if tgt and h >= tgt: return tgt - 1
        if h > best: best, bt = h, m
        u = U.get(m)
        if u:
            z = (u[1] if s == 1 else -u[2])
            if hi is None or z > hi: hi, ht = z, m
        if cut30 and m - t0 >= 30 and not x.get("_c"):
            if c <= cut30 and m - t0 < 40: return nxt
        if clock and m >= clock[0] and c >= clock[1] and t0 < clock[0] - 5: return nxt
        if arm and best >= arm:
            if trail and c <= best * trail: return nxt
            if fast and m - bt <= fast[1] and c <= best * (1 - fast[0]): return nxt
            if pts and u and m - ht <= pts[1] and (hi - u[3] * s) * 10 >= pts[0]: return nxt
            if div and any(t0 < q <= m and m - q < 5 for q in DIV.get((x["d"], -s), [])): return nxt
    return P[-1][4] * SL - 1
PL = {"actual": None, "hold 15:59": {}, "cut at 30m if down 50%+": dict(cut30=.5), "stop -70%": dict(stop=.3)}
for a in (2, 3, 4, 6, 8, 11):
    A = f"from +{(a-1)*100}"
    for tr in (.5, .6, .7, .8): PL[f"{A} any {round((1-tr)*100)}% drop"] = dict(arm=a, trail=tr)
    for dr in (.2, .3, .4, .5):
        for n in (3, 5, 10, 15): PL[f"{A} FAST {round(dr*100)}% in {n}m"] = dict(arm=a, fast=(dr, n))
    for p in (8, 10, 12, 15, 20):
        for n in (5, 10, 15): PL[f"{A} FAST {p}pt in {n}m"] = dict(arm=a, pts=(p, n))
    PL[f"{A} NQ/ES divergence"] = dict(arm=a, div=True)
for a in (4, 5, 6, 8, 11): PL[f"all out +{(a-1)*100}"] = dict(tgt=a)
for c in (825, 835, 945): PL[f"sell {hm(c)} if up 100%+"] = dict(clock=(c, 2))
days = sorted({x["d"] for x in T}); cut = days[len(days) // 2]
def table(n, g, top=18):
    print(f"\n== {n} n={len(g)} (avg | 1st half | 2nd half | win | without best 3 | $)"); O = []
    for k, a in PL.items():
        v = [x["act"] if a is None else sim(x, **a) for x in g]
        hv = [[y for y, x in zip(v, g) if (x["d"] < cut) == z] or [0] for z in (True, False)]
        O.append((S.mean(v), k, S.mean(hv[0]), S.mean(hv[1]), sum(y > 0 for y in v) / len(v), S.mean(sorted(v)[:-3]), sum(y * x["cost"] for y, x in zip(v, g))))
    O.sort(reverse=True)
    keep = ("actual", "hold 15:59", "cut at 30m if down 50%+", "stop -70%", "from +300 any 30% drop")
    for i, o in enumerate(O):
        if i < top or o[1] in keep or "divergence" in o[1] or o[1].startswith("sell "): print(f"{i+1:3d} {o[0]*100:+5.0f}% | {o[2]*100:+5.0f}% | {o[3]*100:+5.0f}% | {o[4]*100:3.0f}% | {o[5]*100:+5.0f}% | {o[6]:+6.0f}  {o[1]}")
    fam = collections.defaultdict(list)
    for o in O:
        w = o[1].split()
        if o[1].startswith("from") and "div" not in o[1]: fam[(w[1], "FAST pt" if "pt" in o[1] else ("FAST %" if "FAST" in o[1] else "any drop"))].append(o)
    print("   family averages:"); [print(f"   {k[0]:6s} {k[1]:9s} avg {S.mean(o[0] for o in v)*100:+4.0f}%  halves {S.mean(o[2] for o in v)*100:+4.0f}% {S.mean(o[3] for o in v)*100:+4.0f}%") for k, v in sorted(fam.items(), key=lambda z: -S.mean(o[0] for o in z[1]))[:10]]
SP = [x for x in T if x["root"] == "SPX"]
print("\nsplit", cut)
table("SPX MORNING", [x for x in SP if x["t"] < 750]); table("SPX 13:30 to 14:29", [x for x in SP if 810 <= x["t"] < 870], 8); table("SPX 14:30 on", [x for x in SP if x["t"] >= 870], 12); table("SPX ALL", SP)
# ---------- 3. the manual rules, each root and each half ----------
print("\nMANUAL RULES, morning")
for root in ("SPX", "SPY"):
    for half in (0, 1):
        g = [x for x in T if x["root"] == root and x["t"] < 750 and (x["d"] >= cut) == bool(half)]
        def at(x, N):
            e = [b for b in x["P"] if b[0] <= x["t"] + N]; return (e[-1][4], max(b[2] for b in e), [b for b in x["P"] if b[0] > x["t"] + N]) if e else (None, 1, [])
        u = [(at(x, 15), x) for x in g]; u = [(a, x) for a, x in u if a[0] and a[2] and a[0] >= 1.5]; nw = [(a, x) for a, x in u if a[1] < 2]
        dn = [(at(x, 30), x) for x in g]; dn = [(a, x) for a, x in dn if a[0] and a[2] and a[0] <= .5]
        f5 = [x for x in g if max(b[2] for b in x["P"]) >= 6]; f3 = [x for x in g if max(b[2] for b in x["P"]) >= 4]
        mx = lambda a: max(b[2] for b in a[2])
        print(root, "since Nov 20" if half else "before Nov 20", f"up50 at 15m: {sum(mx(a)>=2 for a,_ in u)}/{len(u)} later +100 (not there yet: {sum(mx(a)>=2 for a,_ in nw)}/{len(nw)}) | down50 at 30m: {sum(mx(a)>=2 for a,_ in dn)}/{len(dn)} later +100, sell now {S.mean([a[0]*SL-1 for a,_ in dn] or [0])*100:+.0f}% vs hold {S.mean([x['P'][-1][4]*SL-1 for _,x in dn] or [0])*100:+.0f}% | +300->+500: {len(f5)}/{len(f3)} | +500->+1000: {sum(max(b[2] for b in x['P'])>=11 for x in f5)}/{len(f5)}")
