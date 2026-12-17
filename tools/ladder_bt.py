"""Titi, Dec 17 (ATM Method): how far out of the money to buy, by time of day. Every alert Penny took since Oct 20, the same entry bought at different strikes. Real 1m option prices. No orders."""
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
mm = lambda t: int(t[:2]) * 60 + int(t[3:5])
q = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/%5EGSPC", params={"interval": "1d", "range": "6mo"}, headers={"User-Agent": "Mozilla/5.0"}, timeout=30).json()["chart"]["result"][0]
GX = {dt.datetime.fromtimestamp(t, ET).date().isoformat(): c for t, c in zip(q["timestamp"], q["indicators"]["quote"][0]["close"]) if c}
AL = {}
for r in csv.DictReader(open("results/peaks.csv")):
    if not int(r["qty"] or 0) or "re" in r["source"].lower() or not r["side"]: continue
    t = mm(r["time_et"]); k = (r["date"], r["side"], t // 5)
    if k not in AL: AL[k] = dict(d=r["date"], t=t, s=1 if r["side"].startswith("C") else -1)
AL = sorted(AL.values(), key=lambda x: (x["d"], x["t"]))
SP = collections.defaultdict(dict)
for d in sorted({a["d"] for a in AL}):
    j = get("https://data.alpaca.markets/v2/stocks/SPY/bars", dict(timeframe="1Min", feed="sip", start=f"{d}T14:30:00Z", end=f"{d}T21:00:00Z", limit=10000))
    for y in j.get("bars") or []:
        t = dt.datetime.fromisoformat(y["t"].replace("Z", "+00:00")).astimezone(ET); SP[d][t.hour * 60 + t.minute] = (y["o"], y["h"], y["l"], y["c"])
OTM = {"SPX": (0, 10, 20, 30, 40, 50, 60, 80), "SPY": (0, 1, 2, 3, 4, 5, 6, 8)}
occ = lambda d, root, cp, k: f"{root}{d[2:4]}{d[5:7]}{d[8:10]}{cp}{int(round(k*1000)):08d}"
J = []
for a in AL:
    d = a["d"]; b = SP.get(d, {})
    if a["t"] not in b or d not in GX or 959 not in b: continue
    spy = b[a["t"]][0]; spx = spy * GX[d] / b[959][3]; cp = "C" if a["s"] > 0 else "P"
    for root, px, step in (("SPXW", spx, 5), ("SPY", spy, 1)):
        atm = round(px / step) * step
        for o in OTM[root[:3]]: J.append((a, root[:3], o, occ(d, root, cp, atm + o * a["s"]), px))
BB = {}
for d in sorted({x[0]["d"] for x in J}):
    syms = sorted({x[3] for x in J if x[0]["d"] == d})
    for i in range(0, len(syms), 90):
        tk = None
        while True:
            p = dict(symbols=",".join(syms[i:i + 90]), timeframe="1Min", start=f"{d}T14:30:00Z", end=f"{d}T21:00:00Z", limit=10000)
            if tk: p["page_token"] = tk
            j = get("https://data.alpaca.markets/v1beta1/options/bars", p)
            for s, bars in (j.get("bars") or {}).items():
                for y in bars:
                    t = dt.datetime.fromisoformat(y["t"].replace("Z", "+00:00")).astimezone(ET); BB.setdefault(s, {})[t.hour * 60 + t.minute] = (y["o"], y["h"], y["l"], y["c"])
            tk = j.get("next_page_token")
            if not tk: break
def run(s, t):
    b = BB.get(s, {}); ks = [m for m in sorted(b) if t <= m < 960]
    if not ks or ks[0] > t + 2 or b[ks[0]][0] <= 0.05: return None
    e = b[ks[0]][0]; P = [(m, *[v / e for v in b[m]]) for m in ks]; best = 1; out = None
    for i, (m, o, h, l, c) in enumerate(P):
        nx = (P[i + 1][1] if i + 1 < len(P) else c) * .97 - 1; best = max(best, h)
        if m - t < 5: continue
        if best >= 11 and (c < 11 or c <= best - 1): out = nx; break
        if best >= 2.5 and c <= best - (3 if best >= 6 else 1): out = nx; break
    if out is None: out = P[-1][4] * .97 - 1
    t2 = next((m for m, o, h, l, c in P if h >= 2), None)
    return dict(e=e, g=out, mx=max(p[2] for p in P), cl=P[-1][4] * .97 - 1, t2=t2 - t if t2 else None)
R = []
for a, root, o, s, px in J:
    x = run(s, a["t"])
    if x: R.append(dict(a, root=root, o=o, **x))
W = (("before 11:00", 0, 660), ("11:00 to 12:29", 660, 750), ("12:30 to 13:59", 750, 840), ("14:00 to 14:59", 840, 900), ("15:00 on", 900, 960))
days = sorted({x["d"] for x in R}); cut = days[len(days) // 2]
print("START", len({(x['d'], x['t']) for x in R}), "alerts on", len(days), "days,", days[0], "to", days[-1], "| newer half since", cut)
for root in ("SPX", "SPY"):
    u = "pts" if root == "SPX" else "strikes"
    for wn, a0, a1 in W:
        print(f"\n== {root} {wn}  (out of the money in {u} | cost | Max's rule: avg, older, newer, won | hit +100% | +500% | mins to +100% | held to close)")
        for o in OTM[root]:
            g = [x for x in R if x["root"] == root and x["o"] == o and a0 <= x["t"] < a1]
            if len(g) < 6: continue
            m = lambda q: f"{S.mean(x['g'] for x in q)*100:+4.0f}%" if q else "  - "
            t2 = [x["t2"] for x in g if x["t2"] is not None]
            print(f"  {o:3d} | ${S.median(x['e'] for x in g)*100:5.0f} | {m(g)} {m([x for x in g if x['d']<cut])} {m([x for x in g if x['d']>=cut])} won {sum(x['g']>0 for x in g)/len(g)*100:3.0f}% | {sum(x['mx']>=2 for x in g)/len(g)*100:3.0f}% | {sum(x['mx']>=6 for x in g)/len(g)*100:3.0f}% | {S.median(t2) if t2 else 0:4.0f} | {S.mean(x['cl'] for x in g)*100:+4.0f}%  n={len(g)}")
print("\nSPX cost band (any distance), Max's rule")
for wn, a0, a1 in W:
    for lo, hi in ((0.7, 1.5), (1.5, 2.5), (2.5, 4), (4, 8), (8, 99)):
        g = [x for x in R if x["root"] == "SPX" and a0 <= x["t"] < a1 and lo <= x["e"] < hi]
        if len(g) >= 8: print(f"  {wn:15s} ${lo*100:.0f} to ${hi*100:.0f}: n={len(g):3d} avg {S.mean(x['g'] for x in g)*100:+4.0f}% won {sum(x['g']>0 for x in g)/len(g)*100:3.0f}% +500% {sum(x['mx']>=6 for x in g)/len(g)*100:3.0f}% usual distance {S.median(x['o'] for x in g):.0f} pts")
