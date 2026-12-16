"""Max's EOD SPY plan and engulfing exits (read only: no orders, no Discord). 3 SPY contracts per entry, $0.19 to $0.60, plus the
$1 to $2 SPX contract, calls and puts at 13:30, 14:00 and 15:00 ET since Jul 1."""
import datetime as dt, sys, time, requests
sys.path.insert(0, "bots"); _g = requests.get
def slow(*a, **k):
    for _ in range(8):
        time.sleep(0.31); r = _g(*a, **k)
        if r.status_code != 429: return r
        time.sleep(10)
    return r
requests.get = slow
import gex_dash as G
ET, D, H = G.ET, G.DATA, G.H
et = lambda s: dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(ET)
def bars(path, p, multi=False):
    out, tok = {} if multi else [], None
    while True:
        j = requests.get(D + path, headers=H, params=dict(p, limit=10000, **({"page_token": tok} if tok else {})), timeout=60).json()
        if multi:
            for k, v in (j.get("bars") or {}).items(): out.setdefault(k, []).extend(v)
        else: out += j.get("bars") or []
        tok = j.get("next_page_token")
        if not tok: return out
days = [dt.date.fromisoformat(b["t"][:10]) for b in bars("/v2/stocks/SPY/bars", {"timeframe": "1Day", "feed": "sip", "start": "2026-07-01", "end": "2026-12-14"})] + [dt.date(2026, 12, 15)]
print("ROW,date,slot,root,side,hold,plan2,r_hold,r_g10,r_g100,r_eng,r_g10eng,r_g100eng,eng100,tp100,peak")
for day in sorted(set(days)):
    at = lambda h, m: dt.datetime.combine(day, dt.time(h, m), ET)
    try: g = G.levels("SPY", day)
    except BaseException: continue
    W = [float(g[k]) for k in ("C1", "C2", "C3", "P1", "P2", "P3", "hvl") if g.get(k) not in (None, "")]
    s1 = [dict(b, T=et(b["t"])) for b in bars("/v2/stocks/SPY/bars", {"timeframe": "1Min", "feed": "sip", "start": at(9, 30).isoformat(), "end": at(15, 59).isoformat()})]
    if len(s1) < 350: continue
    F = {}
    for b in s1:
        k = b["T"].replace(minute=b["T"].minute // 5 * 5, second=0); x = F.get(k)
        F[k] = [b["o"], b["h"], b["l"], b["c"]] if x is None else [x[0], max(x[1], b["h"]), min(x[2], b["l"]), b["c"]]
    ks = sorted(F); eng = {}
    for a, b in zip(ks, ks[1:]):
        (o0, _, _, c0), (o1, _, _, c1) = F[a], F[b]
        if c0 < o0 and c1 > o1 and c1 >= o0 and o1 <= c0 + .02: eng[b + dt.timedelta(minutes=5)] = 1
        if c0 > o0 and c1 < o1 and c1 <= o0 and o1 >= c0 - .02: eng[b + dt.timedelta(minutes=5)] = -1
    spy = {b["T"]: b for b in s1}
    for h, m in ((13, 30), (14, 0), (15, 0)):
        te = at(h, m); px = [b for b in s1 if b["T"] < te][-1]["c"]
        syms = [f"SPY{day:%y%m%d}{cp}{int((round(px) + d * i) * 1000):08d}" for cp, d in (("C", 1), ("P", -1)) for i in range(-1, 14)] + \
               [f"SPXW{day:%y%m%d}{cp}{int((round(px * 10.03 / 5) * 5 + d * i * 5) * 1000):08d}" for cp, d in (("C", 1), ("P", -1)) for i in range(-3, 26)]
        q = bars("/v1beta1/options/bars", {"symbols": ",".join(syms), "timeframe": "1Min", "start": te.isoformat(), "end": (te + dt.timedelta(minutes=2)).isoformat()}, True)
        best = {}
        for s, b in q.items():
            r = "SPX" if s.startswith("SPXW") else "SPY"; p = b[0]["o"] + (.05 if r == "SPX" else .01); lo, hi = (1, 2) if r == "SPX" else (.19, .60)
            if lo <= p <= hi and p > best.get((r, s[-9]), (0,))[0]: best[(r, s[-9])] = (p, s)
        if not best: continue
        ob = bars("/v1beta1/options/bars", {"symbols": ",".join(v[1] for v in best.values()), "timeframe": "1Min", "start": te.isoformat(), "end": at(16, 0).isoformat()}, True)
        for (root, cp), (e, s) in best.items():
            d = 1 if cp == "C" else -1; o = [dict(b, T=et(b["t"])) for b in ob.get(s, [])]; o = [b for b in o if b["T"] > te and b["T"].time() <= dt.time(15, 59)]
            if not o: continue
            hi = lambda b: b["h"] if b["h"] <= max(b["o"], b["c"]) * 2 else max(b["o"], b["c"])
            ahead = [w for w in W if (w - px) * d >= .30]; last = o[-1]["c"]
            def wall(b, z):
                x = spy.get(b["T"]); return x and any((( x["h"] if d == 1 else x["l"]) - (w - d * z)) * d >= 0 and ((x["l"] if d == 1 else x["h"]) - w) * d <= .15 for w in ahead)
            def plan(z, en):
                """1 at +50%, 1 at +100%, runner: gamma wall (zone z) and / or an engulfing 5m against the trade"""
                got, left = [], 3
                for b in o:
                    if left == 3 and hi(b) >= 1.5 * e: got.append(1.5 * e); left = 2
                    if left == 2 and hi(b) >= 2 * e: got.append(2 * e); left = 1; continue
                    if left == 1 and ((z is not None and wall(b, z)) or (en and eng.get(b["T"]) == -d)): return (sum(got) + b["c"]) / 3
                return (sum(got) + last * left) / 3
            def plan2():
                for b in o:
                    if b["c"] >= 2 * e and wall(b, .10): return (2 * b["c"] + last) / 3
                return last
            def eng100():
                on = False
                for b in o:
                    if on and eng.get(b["T"]) == -d: return b["o"]
                    on = on or hi(b) >= 2 * e
                return last
            tp = 2 * e if any(hi(b) >= 2 * e for b in o) else last
            pc = lambda v: f"{(v / e - 1) * 100:.0f}"
            print(",".join(["ROW", str(day), f"{h}:{m:02d}", root, cp] + [pc(v) for v in (last, plan2(), plan(None, 0), plan(.10, 0), plan(1.0, 0), plan(None, 1), plan(.10, 1), plan(1.0, 1), eng100(), tp, max(map(hi, o)))]), flush=True)
