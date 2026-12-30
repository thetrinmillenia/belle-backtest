"""1m Strat reversal entries at highs and lows, SPY (Titi, Dec 29). Read only: no orders, no Discord."""
import datetime as dt, os, sys
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import requests
import gex_dash as G
ET, H, DATA = G.ET, G.H, G.DATA
END, TWO = dt.date(2026, 12, 29), dt.date(2026, 12, 15)
cal = requests.get("https://paper-api.alpaca.markets/v2/calendar", headers=H, params={"start": "2026-06-25", "end": str(END)}, timeout=20).json()
close = {dt.date.fromisoformat(c["date"]): int(c["close"][:2]) * 60 + int(c["close"][3:5]) for c in cal}
days = sorted(close); bars, tok = [], None
while True:
    p = {"timeframe": "1Min", "start": f"{days[0]}T13:00:00Z", "end": f"{END}T21:30:00Z", "feed": "sip", "limit": 10000, "adjustment": "raw"}
    if tok: p["page_token"] = tok
    j = requests.get(f"{DATA}/v2/stocks/SPY/bars", headers=H, params=p, timeout=60).json()
    bars += j.get("bars") or []; tok = j.get("next_page_token")
    if not tok: break
M = defaultdict(list)
for b in bars:
    t = dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(ET); m = t.hour * 60 + t.minute
    if 570 <= m < close.get(t.date(), 0): M[t.date()].append({**{k: b[k] for k in "ohlc"}, "m": m})
def agg(X, n):
    o = {}
    for b in X:
        k = 570 + (b["m"] - 570) // n * n; a = o.get(k)
        if a is None: o[k] = {**b, "m": k}
        else: a["h"] = max(a["h"], b["h"]); a["l"] = min(a["l"], b["l"]); a["c"] = b["c"]
    return [o[k] for k in sorted(o)]
def typ(p, b):
    u, d = b["h"] > p["h"], b["l"] < p["l"]
    return "3" if u and d else "2u" if u else "2d" if d else "1"
def res(X, i, e, s, T, look):   # 1m bars from i on
    for b in X[i:]:
        if b["m"] > X[i - 1]["m"] + look: break
        f, a = (b["h"] - e, e - b["l"]) if s == 1 else (e - b["l"], b["h"] - e)
        if a >= T: return -1
        if f >= T: return 1
    return 0



use = days[1:]; R = []
def obs15(S):
    out, hi, lo = [], None, None
    for k in range(2, len(S)):
        if k >= 4:
            w = S[k - 4:k + 1]; m = w[2]
            if all(m["h"] > x["h"] for x in w if x is not m): hi = m["h"]
            if all(m["l"] < x["l"] for x in w if x is not m): lo = m["l"]
        for s, lv in ((1, hi), (-1, lo)):
            if lv is not None and (S[k]["c"] - lv) * s > 0:
                j = next((q for q in range(k - 1, max(-1, k - 9), -1) if (S[q]["c"] - S[q]["o"]) * s < 0), None)
                if j is not None: out.append((S[k]["m"] + 15, s, S[j]["o"], S[j]["l"] if s == 1 else S[j]["h"]))
                if s == 1: hi = None
                else: lo = None
    return out
NEAR = .15
for d in use:
    X, P = M[d], M[days[days.index(d) - 1]]
    if not X or not P: continue
    PH, PL = max(b["h"] for b in P), min(b["l"] for b in P); S = agg(X, 15); O = obs15(S)
    ty = [None] + [typ(X[i - 1], X[i]) for i in range(1, len(X))]
    runh, runl = [], []
    for b in X:
        runh.append(max(b["h"], runh[-1]) if runh else b["h"]); runl.append(min(b["l"], runl[-1]) if runl else b["l"])
    hi = lo = None; tl = []
    for k in range(len(S)):
        if k >= 4:
            w = S[k - 4:k + 1]; m = w[2]
            if all(m["h"] > x["h"] for x in w if x is not m): hi = m["h"]
            if all(m["l"] < x["l"] for x in w if x is not m): lo = m["l"]
        if hi is not None and S[k]["c"] > hi: hi = None
        if lo is not None and S[k]["c"] < lo: lo = None
        tl.append((S[k]["m"] + 15, hi, lo))
    o15 = {(b["m"] - 570) // 15: b["o"] for b in S}
    last = {}
    for i in range(3, len(X) - 1):
        t, a, b = ty[i], ty[i - 1], ty[i - 2]; c = X[i]; p = X[i - 1]; s = 0; n = ""
        if t in ("2u", "2d"):
            s = 1 if t == "2u" else -1; opp = "2d" if s == 1 else "2u"
            if a == "1" and b == opp: n = "2-1-2"
            elif a == "1" and b == "3": n = "3-1-2"
            elif a == opp and b == "3": n = "3-2-2"
            elif a == opp and b == "1": n = "rev strat 1-2-2"
            elif a == opp: n = "2-2 plain"
            e = (p["h"] + .01) if s == 1 else (p["l"] - .01)
        elif t == "3" and a == "1":
            s = 1 if c["c"] > c["o"] else -1; n = "rev strat 1-3"; e = c["c"]
        if not n: continue
        g = X[max(0, i - 2):i + 1]; ex = min(x["l"] for x in g) if s == 1 else max(x["h"] for x in g)
        w = next((x for x in reversed(tl) if x[0] <= c["m"]), (0, None, None)); L15 = w[2] if s == 1 else w[1]
        at = lambda L: L is not None and (ex - L) * s <= NEAR and (e - L) * s > 0 and (L - ex) * s <= 1.0
        loc = []
        if i >= 15 and (ex <= runl[i] if s == 1 else ex >= runh[i]): loc.append("HOD/LOD")
        if at(PL if s == 1 else PH): loc.append("PDH/PDL")
        if at(L15): loc.append("15m swing")
        ob = any(o[1] == s and o[0] <= c["m"] and (ex - o[2]) * s <= 0 and (ex - o[3]) * s >= 0 for o in O)
        if loc: loc.append("ANY high/low")
        if loc and ob: loc.append("high/low + 15m OB")
        if ob: loc.append("15m OB")
        if not loc: loc = ["nowhere"]
        agree = (e - o15[(c["m"] - 570) // 15]) * s > 0
        r5, r1 = res(X, i + 1, e, s, .5, 30), res(X, i + 1, e, s, 1.0, 60)
        for q in loc:
            f = (q, s); first = c["m"] - last.get(f, -99) > 10
            if n != "2-2 plain" and first: last[f] = c["m"]
            R.append((d, n, s, q, agree, first, r5, r1))
pc = lambda x: f"{x.count(1)}/{x.count(1) + x.count(-1)}={100 * x.count(1) / max(1, x.count(1) + x.count(-1)):.0f}%"
for nm, f in (("2 weeks", lambda d: d >= TWO), ("last 61", lambda d: d in use[-61:]), ("first 68", lambda d: d not in use[-61:]), ("129 days", lambda d: True)):
    nd = len([d for d in use if f(d) and M[d]]); print(f"== 1m, {nm} ({nd})")
    for q in ("nowhere", "HOD/LOD", "PDH/PDL", "15m swing", "15m OB", "ANY high/low", "high/low + 15m OB"):
        for n in ("ALL", "2-1-2", "3-1-2", "3-2-2", "rev strat 1-2-2", "rev strat 1-3", "2-2 plain"):
            if n != "ALL" and q != "ANY high/low": continue
            x = [e for e in R if f(e[0]) and e[3] == q and (e[1] == n or (n == "ALL" and e[1] != "2-2 plain"))]
            w = lambda y, k: pc([e[k] for e in y]); fr = [e for e in x if e[5]]; ag = [e for e in x if e[4]]
            print(f"  {q:18s} {n:16s} n {len(x):5d} /day {len(x) / nd:5.1f} | $.50 {w(x, 6)} $1 {w(x, 7)} | green {w([e for e in x if e[2] == 1], 7)} red {w([e for e in x if e[2] == -1], 7)} | first in 10m /day {len(fr) / nd:.1f} {w(fr, 6)} {w(fr, 7)} | 15m color agrees n {len(ag)} {w(ag, 6)} {w(ag, 7)}")
