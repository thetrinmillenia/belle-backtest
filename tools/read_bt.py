"""Titi, Dec 17: is Belle's morning read right, the 4H profiles, VIX and our trades, and the last 10 minutes on the SPX 1m. No orders."""
import csv, os, time, collections, statistics as S, datetime as dt, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
def yh(s, iv, rg):
    for i in range(6):
        r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}", params={"interval": iv, "range": rg}, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
        if r.status_code == 200: break
        time.sleep(5)
    q = r.json()["chart"]["result"][0]; b = q["indicators"]["quote"][0]
    return [(dt.datetime.fromtimestamp(t, ET), o, h, l, c) for t, o, h, l, c in zip(q["timestamp"], b["open"], b["high"], b["low"], b["close"]) if None not in (o, h, l, c)]
ES = yh("ES%3DF", "1h", "730d"); GX = {t.date(): (o, h, l, c) for t, o, h, l, c in yh("%5EGSPC", "1d", "3y")}; VX = {t.date(): c for t, o, h, l, c in yh("%5EVIX", "1d", "3y")}
SL = {**{h: 18 for h in (18, 19, 20, 21)}, **{h: 22 for h in (22, 23, 0, 1)}, **{h: 2 for h in (2, 3, 4, 5)}, **{h: 6 for h in (6, 7, 8, 9)}, **{h: 10 for h in (10, 11, 12, 13)}, **{h: 14 for h in (14, 15, 16)}}
F = collections.defaultdict(dict); HR = {}
for t, o, h, l, c in ES:
    if t.hour not in SL: continue
    d = t.date() + dt.timedelta(days=1) if t.hour >= 18 else t.date(); s = SL[t.hour]; HR[d, t.hour] = (o, h, l, c)
    x = F[d].get(s); F[d][s] = [o, h, l, c] if x is None else [x[0], max(x[1], h), min(x[2], l), c]
days = [d for d in sorted(F) if len(F[d]) == 6 and d in GX and d.weekday() < 5]; GD = sorted(GX); prev = {d: GD[i - 1] for i, d in enumerate(GD) if i}
def rd(p, r):   # Belle's 4H words: p = prior 4H candle, r = this one
    if r[1] > p[1] and r[3] < p[1]: return -1, "rev"
    if r[2] < p[2] and r[3] > p[2]: return 1, "rev"
    if r[3] > p[1]: return 1, "cont"
    if r[3] < p[2]: return -1, "cont"
    return 0, "inside"
sg = lambda o, c: 1 if c >= o else -1
Q = {}
for d in days:
    f = F[d]; pg = GX.get(prev.get(d)); h1 = HR.get((d, 6))
    if not pg or not h1: continue
    c4, c1, dd = sg(f[2][0], f[2][3]), sg(h1[0], h1[3]), sg(pg[0], pg[3]); bias = c4 if c4 == c1 else dd
    o16 = f[14][3]; e10, e14 = f[10][0], f[14][0]
    Q[d] = dict(bias=bias, agree=c4 == c1, all3=c4 == c1 == dd, day=GX[d][3] - GX[d][0], mv10=o16 - e10, mv14=o16 - e14, r2=rd(f[22], f[2]), r6=rd(f[2], f[6]), r10=rd(f[6], f[10]), vix=VX.get(prev[d], 0),
                st=[sg(f[k][0], f[k][3]) for k in (18, 22, 2, 6, 10, 14)], f=f)
rec = [d for d in Q if d >= dt.date(2026, 10, 20)]
def sc(n, L, key, side):
    v = [(Q[d][key] * side(Q[d]), d) for d in L if side(Q[d])]
    if len(v) < 5: return f"{n}: {len(v)} days"
    w = [x for x, d in v if d >= dt.date(2026, 10, 20)]
    return f"{n}: {len(v)} days, right {sum(x > 0 for x, _ in v)/len(v)*100:.0f}%, avg {S.mean(x for x, _ in v):+.1f} pts | since Oct 20: {len(w)} days, right {sum(x > 0 for x in w)/max(1,len(w))*100:.0f}%, avg {(S.mean(w) if w else 0):+.1f}"
D = list(Q); print("START", len(D), "days", D[0], D[-1])
print("MORNING READ (7:00 ET, Belle's formula) vs SPX open to close"); print(" ", sc("every day", D, "day", lambda q: q["bias"])); print(" ", sc("4H and 1H agree", D, "day", lambda q: q["bias"] if q["agree"] else 0)); print(" ", sc("split, the daily decides", D, "day", lambda q: 0 if q["agree"] else q["bias"])); print(" ", sc("4H, 1H and daily all agree", D, "day", lambda q: q["bias"] if q["all3"] else 0)); print(" ", sc("from 10:00 to 16:00", D, "mv10", lambda q: q["bias"])); print(" ", sc("always calls", D, "day", lambda q: 1))
print("4H PROFILES known at 10:00, ES 10:00 to 16:00")
P = (("6AM closed past the 2AM high/low (continuation)", lambda q: q["r6"][0] if q["r6"][1] == "cont" else 0), ("6AM swept the 2AM high/low and closed back (reversal)", lambda q: q["r6"][0] if q["r6"][1] == "rev" else 0),
     ("2AM reversal, then 6AM same way", lambda q: q["r2"][0] if q["r2"][1] == "rev" and q["st"][3] == q["r2"][0] else 0), ("2AM and 6AM both continuation same way", lambda q: q["r6"][0] if q["r6"] == q["r2"] and q["r6"][1] == "cont" else 0),
     ("all four 4H candles same color", lambda q: q["st"][0] if len(set(q["st"][:4])) == 1 else 0), ("three of them (10PM, 2AM, 6AM) same color", lambda q: q["st"][1] if len(set(q["st"][1:4])) == 1 else 0), ("6AM color", lambda q: q["st"][3]))
for n, f in P: print(" ", sc(n, D, "mv10", f))
print("known at 14:00, ES 14:00 to 16:00")
P2 = (("10AM continuation", lambda q: q["r10"][0] if q["r10"][1] == "cont" else 0), ("10AM reversal (swept the 6AM and closed back)", lambda q: q["r10"][0] if q["r10"][1] == "rev" else 0), ("6AM and 10AM both continuation same way", lambda q: q["r10"][0] if q["r10"] == q["r6"] and q["r10"][1] == "cont" else 0), ("10AM color", lambda q: q["st"][4]), ("every 4H candle same color", lambda q: q["st"][0] if len(set(q["st"][:5])) == 1 else 0))
for n, f in P2: print(" ", sc(n, D, "mv14", f))
t = dt.date(2026, 12, 17)
if t in Q: print("TODAY 4H:", {k: [round(x, 2) for x in Q[t]["f"][k]] for k in (18, 22, 2, 6, 10, 14)}, "| 2AM", Q[t]["r2"], "6AM", Q[t]["r6"], "10AM", Q[t]["r10"], "| read", Q[t]["bias"], "day", round(Q[t]["day"], 1))
T = []
for r in csv.DictReader(open("results/peaks.csv")):
    d = dt.date.fromisoformat(r["date"])
    if d in Q and r["entry"] and r["peak"] and int(r["qty"] or 0):
        s = r["sold"] or r["close_1559"] or 0; T.append(dict(d=d, m=int(r["time_et"][:2]) * 60 + int(r["time_et"][3:5]), s=1 if r["side"].startswith("C") else -1, g=float(s) / float(r["entry"]) - 1, p=float(r["peak"]) / float(r["entry"]), c=r["contract"][:3]))
def tr(n, g):
    print(f"  {n}: n={len(g)}" + (f" on {len({x['d'] for x in g})} days | won {sum(x['g']>0 for x in g)/len(g)*100:.0f}% | kept avg {S.mean(x['g'] for x in g)*100:+.0f}% | reached +100% {sum(x['p']>=2 for x in g)/len(g)*100:.0f}% | +500% {sum(x['p']>=6 for x in g)/len(g)*100:.0f}%" if g else ""))
print("OUR TRADES", len(T)); M_ = [x for x in T if x["m"] < 810]
tr("morning, WITH the morning read", [x for x in M_ if x["s"] == Q[x["d"]]["bias"]]); tr("morning, AGAINST the morning read", [x for x in M_ if x["s"] != Q[x["d"]]["bias"]])
for n, f in P[:6]: tr("10:00 to 13:59 WITH " + n, [x for x in T if 600 <= x["m"] < 840 and f(Q[x["d"]]) == x["s"]]); tr("   AGAINST it", [x for x in T if 600 <= x["m"] < 840 and f(Q[x["d"]]) == -x["s"]])
for n, f in P2[:4]: tr("14:00 on WITH " + n, [x for x in T if x["m"] >= 840 and f(Q[x["d"]]) == x["s"]]); tr("   AGAINST it", [x for x in T if x["m"] >= 840 and f(Q[x["d"]]) == -x["s"]])
print("VIX the day before and our trades")
for a, b in ((0, 18), (18, 22), (22, 26), (26, 99)): tr(f"VIX {a} to {b}", [x for x in T if a <= Q[x["d"]]["vix"] < b])
# ---- last ten minutes
G1, E1, S1 = [collections.defaultdict(dict) for _ in range(3)]
for s, o_ in (("%5EGSPC", G1), ("ES%3DF", E1), ("SPY", S1)):
    for tt, o, h, l, c in yh(s, "1m", "7d"): o_[tt.date()][tt.hour * 60 + tt.minute] = (o, h, l, c)
print("\nLAST 10 MINUTES TODAY, 1m")
for m in range(948, 960):
    z = [x[t].get(m) for x in (G1, S1, E1)]; print(f"  15:{m-900:02d} " + " | ".join(f"{n} {'-' if not v else f'{v[0]:.2f} > {v[3]:.2f} low {v[2]:.2f} high {v[1]:.2f}'}" for n, v in zip(("SPX", "SPY", "ES"), z)))
print("SPX 1m, each day this week and last, from 15:50:")
for d in sorted(G1):
    B = {m: v for m, v in G1[d].items() if 950 <= m < 960}
    if len(B) < 9: continue
    lo, hi = min(B, key=lambda m: B[m][2]), max(B, key=lambda m: B[m][1]); k = sorted(B)
    print(f"  {d:%a %b %d} open {B[k[0]][0]:.0f} low {B[lo][2]:.0f} at 15:{lo-900} high {B[hi][1]:.0f} at 15:{hi-900} close {B[k[-1]][3]:.0f} | range {B[hi][1]-B[lo][2]:.0f}, first 5 min {B[min(954,k[-1])][3]-B[k[0]][0]:+.0f}, last 5 {B[k[-1]][3]-B[min(954,k[-1])][3]:+.0f}")
A, tok = collections.defaultdict(dict), None
while True:
    p = dict(timeframe="1Min", feed="sip", start="2024-01-02T14:30:00Z", end="2026-12-17T21:00:00Z", limit=10000)
    if tok: p["page_token"] = tok
    for i in range(40):
        r = requests.get("https://data.alpaca.markets/v2/stocks/SPY/bars", headers=H, params=p, timeout=60)
        if r.status_code == 200: break
        time.sleep(6)
    r.raise_for_status(); j = r.json()
    for y in j["bars"]:
        tt = dt.datetime.fromisoformat(y["t"].replace("Z", "+00:00")).astimezone(ET); m = tt.hour * 60 + tt.minute
        if 940 <= m < 960: A[tt.date()][m] = (y["o"], y["h"], y["l"], y["c"])
    tok = j.get("next_page_token")
    if not tok: break
W = []
for d, B in A.items():
    if len(B) < 20: continue
    k = 7000 / B[950][0]; lo, hi = min(range(950, 960), key=lambda m: B[m][2]), max(range(950, 960), key=lambda m: B[m][1])
    W.append(dict(d=d, rng=(B[hi][1] - B[lo][2]) * k, a=(B[954][3] - B[950][0]) * k, b=(B[959][3] - B[955][0]) * k, f1=(B[950][3] - B[950][0]) * k, lo=lo, hi=hi, mb={m: (B[959][3] - B[m][0]) * k for m in range(951, 959)}, v=VX.get(prev.get(d), 0)))
print(f"\nSPY last 10 minutes, {len(W)} days (SPX points at 7000): avg range {S.mean(x['rng'] for x in W):.0f}, 15+ pts {sum(x['rng']>=15 for x in W)/len(W)*100:.0f}% of days, 20+ {sum(x['rng']>=20 for x in W)/len(W)*100:.0f}%")
for a, b in ((0, 18), (18, 22), (22, 99)): g = [x for x in W if a <= x["v"] < b]; print(f"  VIX {a} to {b}: {len(g)} days, avg range {S.mean(x['rng'] for x in g):.0f}, 20+ {sum(x['rng']>=20 for x in g)/len(g)*100:.0f}%")
e = collections.Counter(); [e.update([x["lo"], x["hi"]]) for x in W]; print("  the high or low of the last 10 was made at:", {f"15:{m-900}": f"{e[m]/len(W)/2*100:.0f}%" for m in range(950, 960)})
for th in (5, 8, 12):
    for nm, c in (("dropped", -1), ("ran up", 1)):
        g = [x for x in W if x["a"] * c >= th]; n = [x for x in g if x["d"] >= dt.date(2026, 1, 1)]
        if len(g) > 5: print(f"  15:50 to 15:54 {nm} {th}+: {len(g)} days, the last 5 min went the other way {sum(x['b']*c<0 for x in g)/len(g)*100:.0f}% (2026: {sum(x['b']*c<0 for x in n)}/{len(n)}), avg {S.mean(x['b'] for x in g):+.1f}, 10+ back {sum(-x['b']*c>=10 for x in g)/len(g)*100:.0f}%")
