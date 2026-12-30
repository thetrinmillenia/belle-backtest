"""Ella entry-time test (read only: no orders, no Discord). Every day since START, Ella's side = the 2 PM candle so far
(SPY 5m bars from 14:00 that closed before the entry; green = calls, red = puts). Entry at 14:30, 14:35, 14:40, 14:45,
14:50, 14:55, 15:00 ET: the SPX 0DTE contract on that side nearest the money costing $0.70 to $2.00 (minute open + 5c),
replayed on 1-minute bars to 15:59. Prints hold-to-close, +100% take-profit, peak, and whether the side was right."""
import datetime as dt, os, time, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); D = "https://data.alpaca.markets"
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
def et(s): return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(ET)
def get(path, p):
    out, multi, tok = [], {}, None
    while True:
        q = dict(p, limit=10000)
        if tok: q["page_token"] = tok
        for _ in range(8):
            time.sleep(0.31); r = requests.get(D + path, headers=H, params=q, timeout=60)
            if r.status_code == 200: break
            print("RETRY", r.status_code, r.text[:100]); time.sleep(10)
        j = r.json(); b = j.get("bars") or []
        if isinstance(b, dict):
            for k, v in b.items(): multi.setdefault(k, []).extend(v)
        else: out += b
        tok = j.get("next_page_token")
        if not tok: return multi if multi or isinstance(b, dict) else out
START = os.environ.get("START", "2026-06-01")
END = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=20)).strftime("%Y-%m-%dT%H:%M:%SZ")
S = [dict(b, T=et(b["t"])) for b in get("/v2/stocks/SPY/bars", {"timeframe": "5Min", "feed": "sip", "start": f"{START}T00:00:00Z", "end": END})]
days = sorted({b["T"].date() for b in S})
SLOTS = ("14:30", "14:35", "14:40", "14:45", "14:50", "14:55", "15:00")
agg = {s: [] for s in SLOTS}
print("ROW,date,slot,side,sym,entry,hold,tp100,peak,dip,close_right")
for day in days:
    R = [b for b in S if b["T"].date() == day and dt.time(9, 30) <= b["T"].time() < dt.time(16)]
    if len(R) < 78: continue
    pm = [b for b in R if dt.time(14) <= b["T"].time() < dt.time(15)]
    if not pm: continue
    spy_close = R[-1]["c"]
    for slot in SLOTS:
        te = dt.datetime.combine(day, dt.time.fromisoformat(slot), ET)
        c = [b for b in pm if b["T"] + dt.timedelta(minutes=5) <= te]
        if not c: continue
        d = 1 if c[-1]["c"] >= c[0]["o"] else -1; cp = "C" if d == 1 else "P"
        done = [b for b in R if b["T"] + dt.timedelta(minutes=5) <= te]; px = done[-1]["c"]
        k0 = round(px * 10.03 / 5) * 5
        syms = [f"SPXW{day:%y%m%d}{cp}{int((k0 + d * i * 5) * 1000):08d}" for i in range(-4, 25)]
        q = get("/v1beta1/options/bars", {"symbols": ",".join(syms), "timeframe": "1Min", "start": te.isoformat(), "end": (te + dt.timedelta(minutes=2)).isoformat()})
        best = None
        for s, bb in (q or {}).items():
            p = bb[0]["o"] + 0.05
            if 0.70 <= p <= 2.00 and (best is None or p > best[0]): best = (p, s, et(bb[0]["t"]))
        if not best: continue
        e, s, t0 = best
        ob = [dict(b, T=et(b["t"])) for b in get("/v1beta1/options/bars", {"symbols": s, "timeframe": "1Min", "start": te.isoformat(), "end": dt.datetime.combine(day, dt.time(16), ET).isoformat()}).get(s, [])]
        ob = [b for b in ob if t0 <= b["T"] and b["T"].time() <= dt.time(15, 59)]
        if not ob: continue
        clean = lambda b: (b["l"] if b["l"] >= min(b["o"], b["c"]) * .5 else min(b["o"], b["c"]), b["h"] if b["h"] <= max(b["o"], b["c"]) * 2 else max(b["o"], b["c"]))
        hold = ob[-1]["c"]; tp = hold
        for b in ob:
            if clean(b)[1] >= 2 * e: tp = 2 * e; break
        peak = max(clean(b)[1] for b in ob); dip = min(clean(b)[0] for b in ob)
        right = int((spy_close - px) * d > 0)
        pc = lambda v: round((v / e - 1) * 100)
        agg[slot].append((pc(hold), pc(tp), pc(peak), pc(dip), right, e))
        print(",".join(map(str, ["ROW", day, slot, cp, s, f"{e:.2f}", pc(hold), pc(tp), pc(peak), pc(dip), right])), flush=True)
print("\nSUMMARY slot | days | side right at close | avg hold | won hold | avg +100%TP | hit +100% | avg dip | $ hold 1 lot | $ TP 1 lot")
for s in SLOTS:
    a = agg[s]
    if not a: continue
    n = len(a)
    print(f"SUM {s} | {n} | {sum(x[4] for x in a)/n:.0%} | {sum(x[0] for x in a)/n:+.0f}% | {sum(x[0]>0 for x in a)/n:.0%} | {sum(x[1] for x in a)/n:+.0f}% | {sum(x[2]>=100 for x in a)/n:.0%} | {sum(x[3] for x in a)/n:+.0f}% | ${sum(x[0]*x[5] for x in a):+.0f} | ${sum(x[1]*x[5] for x in a):+.0f}")
