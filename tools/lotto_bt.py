"""Titi, Dec 17: Esme's lotto. In at 15:49:30 or 15:51, no stop, only +1,000% or the end. Real SPXW 1m option prices. No orders."""
import csv, os, time, collections, statistics as S, datetime as dt, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
def get(u, p):
    for i in range(40):
        r = requests.get(u, headers=H, params=p, timeout=60)
        if r.status_code == 200: return r.json()
        if r.status_code not in (429, 500, 502, 503, 504): return {}
        time.sleep(5)
    return {}
q = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/%5EGSPC", params={"interval": "1d", "range": "2y"}, headers={"User-Agent": "Mozilla/5.0"}, timeout=30).json()["chart"]["result"][0]
GX = {dt.datetime.fromtimestamp(t, ET).date(): c for t, c in zip(q["timestamp"], q["indicators"]["quote"][0]["close"]) if c}
A, tok = collections.defaultdict(dict), None
while True:
    p = dict(timeframe="1Min", feed="sip", start="2025-12-01T14:30:00Z", end="2026-12-16T21:00:00Z", limit=10000)
    if tok: p["page_token"] = tok
    j = get("https://data.alpaca.markets/v2/stocks/SPY/bars", p)
    for y in j.get("bars") or []:
        t = dt.datetime.fromisoformat(y["t"].replace("Z", "+00:00")).astimezone(ET); m = t.hour * 60 + t.minute
        if 570 <= m < 960: A[t.date()][m] = (y["o"], y["h"], y["l"], y["c"])
    tok = j.get("next_page_token")
    if not tok: break
side = {}
for r in csv.DictReader(open("results/peaks.csv")):
    if int(r["qty"] or 0) and r["time_et"] < "15:49" and "eod" not in r["source"].lower() and r["side"]: side.setdefault(r["date"], []).append((r["time_et"], 1 if r["side"].startswith("C") else -1))
side = {dt.date.fromisoformat(d): max(v)[1] for d, v in side.items()}
occ = lambda d, cp, k: f"SPXW{d:%y%m%d}{cp}{int(k*1000):08d}"
OUT = []
for d in sorted(A):
    if d not in GX or 959 not in A[d] or 949 not in A[d]: continue
    ratio = GX[d] / A[d][959][3]; px = A[d][949][3] * ratio; base = round(px / 5) * 5; syms = {}
    for i in range(-4, 13): syms[occ(d, "C", base + 5 * i)] = (1, base + 5 * i); syms[occ(d, "P", base - 5 * i)] = (-1, base - 5 * i)
    B, tk = collections.defaultdict(dict), None
    while True:
        p = dict(symbols=",".join(syms), timeframe="1Min", start=dt.datetime.combine(d, dt.time(15, 48), ET).isoformat(), end=dt.datetime.combine(d, dt.time(16, 0), ET).isoformat(), limit=10000)
        if tk: p["page_token"] = tk
        j = get("https://data.alpaca.markets/v1beta1/options/bars", p)
        for s, b in (j.get("bars") or {}).items():
            for y in b:
                t = dt.datetime.fromisoformat(y["t"].replace("Z", "+00:00")).astimezone(ET); B[s][t.hour * 60 + t.minute] = (y["o"], y["h"], y["l"], y["c"])
        tk = j.get("next_page_token")
        if not tk: break
    for nm, m0, pr in (("15:49:30", 949, lambda b: b[3]), ("15:51", 951, lambda b: b[0]), ("15:52", 952, lambda b: b[0])):
        for s in (1, -1):
            c = sorted((abs(k - px), sy, k) for sy, (z, k) in syms.items() if z == s and m0 in B[sy] and 1.0 <= pr(B[sy][m0]) <= 2.0)
            if not c: continue
            _, sy, k = c[0]; e = pr(B[sy][m0]); P = [(m, *[v / e for v in B[sy][m]]) for m in sorted(B[sy]) if (m > m0 if nm == "15:49:30" else m >= m0)]
            if not P: continue
            def live(P=P):
                best = 1
                for i, (m, o, h, l, c_) in enumerate(P):
                    if h >= 31: return 30
                    best = max(best, h); nx = (P[i + 1][1] if i + 1 < len(P) else c_) * .97 - 1
                    if m >= 959: return o * .97 - 1
                    if best >= 11 and (c_ < 11 or c_ <= best - 1): return nx
                    if best >= 2 and c_ <= best - (3 if best >= 6 else 1): return nx
                return P[-1][4] * .97 - 1
            def only(P=P, lim=False):
                best = 1
                for i, (m, o, h, l, c_) in enumerate(P):
                    if lim and h >= 11: return 10
                    if h >= 31: return 30
                    best = max(best, h); nx = (P[i + 1][1] if i + 1 < len(P) else c_) * .97 - 1
                    if best >= 11 and (c_ < 11 or c_ <= best - 1): return nx
                    if m >= 959: return o * .97 - 1
                return P[-1][4] * .97 - 1
            st = max(0, (GX[d] - k) * s) / e; mx = max(x[2] for x in P)
            hit = next((i for i, x in enumerate(P) if x[2] >= 11), None)
            OUT.append(dict(d=d, t=nm, s=s, e=e, live=live(), only=only(), lim=only(lim=True), settle=(10 if hit is not None else st - 1), mx=max(mx, st)))
print("START", len({x["d"] for x in OUT}), "days", min(x["d"] for x in OUT), max(x["d"] for x in OUT))
def row(n, g):
    if len(g) < 5: print(f"  {n}: {len(g)}"); return
    f = lambda k: f"{S.mean(x[k] for x in g)*100:+.0f}% (won {sum(x[k]>0 for x in g)/len(g)*100:.0f}%, ${sum(x[k]*x['e']*100 for x in g):+,.0f})"
    print(f"  {n}: n={len(g)}, paid avg ${S.mean(x['e'] for x in g)*100:.0f} | now {f('live')} | only 1,000%+ or 15:59 {f('only')} | sell right at +1,000% or 15:59 {f('lim')} | +1,000% or held to cash settlement {f('settle')} | reached +100% {sum(x['mx']>=2 for x in g)/len(g)*100:.0f}%, +500% {sum(x['mx']>=6 for x in g)}, +1,000% {sum(x['mx']>=11 for x in g)}")
for t in ("15:49:30", "15:51", "15:52"):
    print(t); g = [x for x in OUT if x["t"] == t]
    row("Belle's last side (what Esme does), since Oct 20", [x for x in g if side.get(x["d"]) == x["s"]]); row("the other side", [x for x in g if side.get(x["d"]) == -x["s"]]); row("every day, calls and puts, 1 year", g); row("calls", [x for x in g if x["s"] > 0]); row("puts", [x for x in g if x["s"] < 0])
    big = [x for x in g if x["mx"] >= 11]; print("   +1,000% days:", ", ".join(f"{x['d']:%b %d} {'C' if x['s']>0 else 'P'} {x['mx']*100-100:.0f}%" for x in big)[:500])
# 15:51: go against a big 15:50 candle
def mv(d): b = A[d].get(950); return (b[3] - b[0]) / b[0] * 7000 if b else 0
g = [x for x in OUT if x["t"] == "15:51"]
for th in (3, 5): row(f"15:51, against a 15:50 candle of {th}+ pts", [x for x in g if abs(mv(x["d"])) >= th and mv(x["d"]) * x["s"] < 0]); row(f"15:51, with a 15:50 candle of {th}+ pts", [x for x in g if abs(mv(x["d"])) >= th and mv(x["d"]) * x["s"] > 0])
row("15:51, Belle's side and the 15:50 candle went against it 3+ (like today)", [x for x in g if side.get(x["d"]) == x["s"] and mv(x["d"]) * x["s"] <= -3])
