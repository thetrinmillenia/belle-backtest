"""The 14:30 candle test for SPX EOD, and candle pattern exits (read only: no orders, no Discord). Since Mar 17 2026.
SPX contract nearest the money at $1.00 to $2.00, calls and puts, at five entry times, with the candles known at the entry."""
import datetime as dt, os, time, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); D = "https://data.alpaca.markets"
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
et = lambda s: dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(ET)
def get(path, p, multi=False):
    out, tok = {} if multi else [], None
    while True:
        for _ in range(10):
            time.sleep(.25); r = requests.get(D + path, headers=H, params=dict(p, limit=10000, **({"page_token": tok} if tok else {})), timeout=60)
            if r.status_code == 200: break
            time.sleep(6)
        j = r.json()
        if multi:
            for k, v in (j.get("bars") or {}).items(): out.setdefault(k, []).extend(v)
        else: out += j.get("bars") or []
        tok = j.get("next_page_token")
        if not tok: return out
S5 = [dict(b, T=et(b["t"])) for b in get("/v2/stocks/SPY/bars", {"timeframe": "5Min", "feed": "sip", "start": "2026-03-02T00:00:00Z", "end": "2026-12-16T01:00:00Z"})]
e14 = e50 = None
for b in S5:
    c = b["c"]; e14 = c if e14 is None else e14 + (c - e14) * 2 / 15; e50 = c if e50 is None else e50 + (c - e50) * 2 / 51; b["f"] = e14 - e50
by = {}
for b in S5:
    if dt.time(9, 30) <= b["T"].time() < dt.time(16): by.setdefault(b["T"].date(), []).append(b)
sg = lambda x: 1 if x > 0 else -1 if x < 0 else 0
def pats(B):
    """{candle close time: {pattern: direction it points to}}"""
    P = {}
    for i in range(2, len(B)):
        a, b, c = B[i-2], B[i-1], B[i]; body = abs(c["c"] - c["o"]); rg = c["h"] - c["l"] or .01; x = {}
        up, lo = c["h"] - max(c["o"], c["c"]), min(c["o"], c["c"]) - c["l"]
        if b["c"] < b["o"] and c["c"] > c["o"] and c["c"] >= b["o"] and c["o"] <= b["c"] + .02: x["engulf"] = 1
        if b["c"] > b["o"] and c["c"] < c["o"] and c["c"] <= b["o"] and c["o"] >= b["c"] - .02: x["engulf"] = -1
        if lo >= 2 * max(body, .02) and lo >= .6 * rg and c["l"] <= min(a["l"], b["l"]): x["pin"] = 1
        if up >= 2 * max(body, .02) and up >= .6 * rg and c["h"] >= max(a["h"], b["h"]): x["pin"] = -1
        ab, bb = abs(a["c"] - a["o"]), abs(b["c"] - b["o"])
        if ab > .1 and bb <= .35 * ab and sg(a["c"] - a["o"]) == -sg(c["c"] - c["o"]) and abs(c["c"] - a["o"]) <= .6 * ab + 1e-9 or (ab > .1 and bb <= .35 * ab and sg(a["c"] - a["o"]) == -sg(c["c"] - c["o"]) and (c["c"] - (a["o"] + a["c"]) / 2) * sg(c["c"] - c["o"]) > 0): x["star"] = sg(c["c"] - c["o"])
        ty = lambda n, p: 3 if n["h"] > p["h"] and n["l"] < p["l"] else 1 if n["h"] <= p["h"] and n["l"] >= p["l"] else 2 if n["h"] > p["h"] else -2
        t1, t2 = ty(b, a), ty(c, b)
        if abs(t2) == 2 and (t1 in (1, 3) or (abs(t1) == 2 and t1 == -t2)) and sg(c["c"] - c["o"]) == sg(t2): x["strat"] = sg(t2)
        P[c["T"] + dt.timedelta(minutes=5)] = x
    return P
ENT = ((14, 30), (15, 0), (15, 49))
print("ROW,date,slot,side,c1400,c1430_5,c1430_10,c1430_15,c1430_30,ema,vsopen,hold,tp100,lock,engulf,pin,star,strat,anypat,peak,cost,at58,at59,at60")
for day in sorted(by)[11:]:
    B = by[day]
    if len(B) < 78: continue
    I = {b["T"].hour * 60 + b["T"].minute: b for b in B}; P = pats(B); at = lambda h, m: dt.datetime.combine(day, dt.time(h, m), ET)
    if 870 not in I or 895 not in I: continue
    picks = []
    for h, m in ENT:
        k = h * 60 + m; px = I[k // 5 * 5 - 5]["c"]; k0 = round(px * 10.03 / 5) * 5
        syms = [f"SPXW{day:%y%m%d}{cp}{int((k0 + s * i * 5) * 1000):08d}" for cp, s in (("C", 1), ("P", -1)) for i in range(-4, 27)]
        best = {}
        for s, b in get("/v1beta1/options/bars", {"symbols": ",".join(syms), "timeframe": "1Min", "start": at(h, m).isoformat(), "end": (at(h, m) + dt.timedelta(minutes=1)).isoformat()}, True).items():
            e = b[0]["o"] + .05
            if 1 <= e <= 2 and e > best.get(s[-9], (0,))[0]: best[s[-9]] = (e, s)
        picks += [(h, m, cp, *v) for cp, v in best.items()]
    if not picks: continue
    O = get("/v1beta1/options/bars", {"symbols": ",".join(sorted({p[4] for p in picks})), "timeframe": "1Min", "start": at(14, 30).isoformat(), "end": at(16, 0).isoformat()}, True)
    cd = lambda a, z: sg(I[z]["c"] - I[a]["o"])
    for h, m, cp, e, s in picks:
        d = 1 if cp == "C" else -1; k = h * 60 + m; o = [dict(b, T=et(b["t"])) for b in O.get(s, [])]; o = [b for b in o if b["T"] >= at(h, m) and b["T"].time() <= dt.time(15, 59)]
        if not o: continue
        hi = lambda b: b["h"] if b["h"] <= max(b["o"], b["c"]) * 2 else max(b["o"], b["c"])
        px_at = lambda mm: ([b for b in o if b["T"].time() <= dt.time(15, mm)] or o)[-1]["c"]   # 1m bar close = the next minute's start
        z58, z59, z60 = px_at(57), px_at(58), px_at(59)
        o = [b for b in o if b["T"].time() <= dt.time(15, 58)] or o; last = z59
        def ex(names):
            """after +100%, out at the first 5m pattern against the trade"""
            on = False
            for b in o:
                if on and any(P.get(b["T"], {}).get(n) == -d for n in names): return b["o"]
                on = on or hi(b) >= 2 * e
            return last
        def lock():
            top = False
            for b in o:
                if top and b["l"] <= 9 * e: return min(9 * e, b["o"])
                top = top or hi(b) >= 11 * e
            return last
        kn = lambda z, a, b_: d * cd(a, b_) if k >= z else ""
        pc = lambda v: f"{(v / e - 1) * 100:.0f}"
        print(",".join(map(str, ["ROW", day, f"{h}:{m:02d}", cp, d * cd(840, 865), kn(875, 870, 870), kn(880, 870, 875), kn(885, 870, 880), kn(900, 870, 895), sg(d * I[k // 5 * 5 - 5]["f"]), sg(d * (I[k // 5 * 5 - 5]["c"] - B[0]["o"])),
              pc(last), pc(2 * e if any(hi(b) >= 2 * e for b in o) else last), pc(lock()), pc(ex(["engulf"])), pc(ex(["pin"])), pc(ex(["star"])), pc(ex(["strat"])), pc(ex(["engulf", "pin", "star"])), pc(max(map(hi, o))), f"{e:.2f}", pc(z58), pc(z59), pc(z60)])), flush=True)
