"""Titi, Dec 17: Belle's strike vs Penny's, Dec 4 to 17. Same alert, same exits. Real 1m option prices. No orders."""
import csv, os, time, collections, statistics as S, datetime as dt, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
def get(u, p):
    for i in range(30):
        r = requests.get(u, headers=H, params=p, timeout=60)
        if r.status_code == 200: return r.json()
        time.sleep(4)
    return {}
mm = lambda t: int(t[:2]) * 60 + int(t[3:5])
AL = list(csv.DictReader(open("data/belle_alerts.csv"))); PK = [r for r in csv.DictReader(open("results/peaks.csv")) if int(r["qty"] or 0) and r["date"] >= "2026-12-04"]
occ = lambda d, root, cp, k: f"{root}{d[2:4]}{d[5:7]}{d[8:10]}{cp}{int(float(k)*1000):08d}"
pairs = []
for a in AL:
    for root, kk in (("SPXW", "belle_spx_strike"), ("SPY", "belle_spy_strike")):
        p = [r for r in PK if r["date"] == a["date"] and r["side"] == a["side"] and r["contract"].startswith(root) and 0 <= mm(r["time_et"]) - mm(a["time_et"]) <= 4 and "re" not in r["source"].lower()]
        if p: pairs.append(dict(d=a["date"], t=mm(p[0]["time_et"]), root=root[:3], s=1 if a["side"] == "CALLS" else -1, pen=p[0]["contract"], bel=occ(a["date"], root, a["side"][0], a[kk]), qty=int(p[0]["qty"])))
print("START alerts", len(AL), "matched to a Penny buy", len(pairs))
B = {}
for d in sorted({x["d"] for x in pairs}):
    syms = sorted({x["pen"] for x in pairs if x["d"] == d} | {x["bel"] for x in pairs if x["d"] == d}); tk = None
    while True:
        p = dict(symbols=",".join(syms), timeframe="1Min", start=f"{d}T14:30:00Z", end=f"{d}T21:00:00Z", limit=10000)
        if tk: p["page_token"] = tk
        j = get("https://data.alpaca.markets/v1beta1/options/bars", p)
        for s, b in (j.get("bars") or {}).items():
            for y in b:
                t = dt.datetime.fromisoformat(y["t"].replace("Z", "+00:00")).astimezone(ET); B.setdefault((d, s), {})[t.hour * 60 + t.minute] = (y["o"], y["h"], y["l"], y["c"])
        tk = j.get("next_page_token")
        if not tk: break
def run(d, s, t):
    b = B.get((d, s), {}); ks = [m for m in sorted(b) if m >= t]
    if not ks: return None
    e = b[ks[0]][0]; P = [(m, *[v / e for v in b[m]]) for m in ks]; best = 1; out = None
    for i, (m, o, h, l, c) in enumerate(P):
        nx = (P[i + 1][1] if i + 1 < len(P) else c) * .97 - 1; best = max(best, h)
        if m - t < 5: continue
        if best >= 11 and (c < 11 or c <= best - 1): out = nx; break
        if best >= 2.5 and c <= best - (3 if best >= 6 else 1): out = nx; break
    if out is None: out = P[-1][4] * .97 - 1
    return dict(e=e, g=out, mx=max(p[2] for p in P), cl=P[-1][4] - 1)
R = []
for x in pairs:
    a, b = run(x["d"], x["pen"], x["t"]), run(x["d"], x["bel"], x["t"])
    if a and b: R.append(dict(x, p=a, b=b, same=x["pen"] == x["bel"], far=(int(x["pen"][-8:]) - int(x["bel"][-8:])) / 1000 * x["s"]))
print("both priced", len(R), "| same strike", sum(r["same"] for r in R), "| Penny further out", sum(r["far"] > 0 for r in R), "| Penny closer", sum(r["far"] < 0 for r in R))
def row(n, g):
    if len(g) < 3: print(f"  {n}: {len(g)}"); return
    f = lambda k: f"paid avg ${S.mean(r[k]['e'] for r in g)*100*g[0]['qty']:.0f} | kept {S.mean(r[k]['g'] for r in g)*100:+.0f}% (${sum(r[k]['g']*r[k]['e']*100*r['qty'] for r in g):+,.0f}) won {sum(r[k]['g']>0 for r in g)/len(g)*100:.0f}% | best avg +{(S.mean(r[k]['mx'] for r in g)-1)*100:.0f}%, hit +100% {sum(r[k]['mx']>=2 for r in g)}, +500% {sum(r[k]['mx']>=6 for r in g)} | held to close {S.mean(r[k]['cl'] for r in g)*100:+.0f}%"
    print(f"  {n} n={len(g)}\n     PENNY: {f('p')}\n     BELLE: {f('b')}")
W = (("before 11:00", 0, 660), ("11:00 to 12:29", 660, 750), ("12:30 to 13:59", 750, 840), ("14:00 to 14:59", 840, 900), ("15:00 on", 900, 960))
print("days", sorted({r["d"] for r in R}))
for root in ("SPX", "SPY"):
    for wn, a0, a1 in W:
        g = [r for r in R if r["root"] == root and a0 <= r["t"] < a1]
        if not g: continue
        ln = lambda k: f"cost ${S.median(r[k]['e'] for r in g)*100:4.0f} | Max's rule {S.mean(r[k]['g'] for r in g)*100:+4.0f}% won {sum(r[k]['g']>0 for r in g)/len(g)*100:3.0f}% | +100% {sum(r[k]['mx']>=2 for r in g):2d} +500% {sum(r[k]['mx']>=6 for r in g):2d} | held to 15:59 {S.mean(r[k]['cl'] for r in g)*100:+4.0f}% | per $200: {S.mean(r[k]['g'] for r in g)*200:+4.0f}"
        bw = sum(r["b"]["g"] > r["p"]["g"] + .02 for r in g); pw = sum(r["p"]["g"] > r["b"]["g"] + .02 for r in g)
        print(f"== {root} {wn}: {len(g)} alerts on {len({r['d'] for r in g})} days | Penny {S.median([r['far'] for r in g]):+.0f} {'pts' if root=='SPX' else 'strikes'} further out | Penny better {pw}, Belle better {bw}\n   PENNY {ln('p')}\n   BELLE {ln('b')}")
