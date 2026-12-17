"""Titi, Dec 16: analyse the weeks, wins and losses, exits that keep the most. Real 1m option prices of every contract bought. No orders."""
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

def go(x, arm=2.0, back=1.0, live=99, cap=31, spk=None, stall=False, pct=None):
    """Sell when the gain is `back` (1.0 = 100%) under its best, once up `arm`. Read at the minute's close; from `live` up read inside the minute.
    spk=(up, gain, mins, back2): above `up`, after a quick push of `gain` in `mins` minutes, sell on a smaller pullback."""
    P, best, bt, C = x["P"], 1, x["t"], {}
    for i, (m, o, h, l, c) in enumerate(P):
        nxt = (P[i + 1][1] if i + 1 < len(P) else c) * .97 - 1
        if m - x["t"] < 5: best = max(best, h); C[m] = c; continue
        if h >= cap: return cap - 1
        if best >= live and l <= best - back: return min(o, best - back) * .97 - 1
        if h > best: best, bt = h, m
        C[m] = c; b = back
        if spk and best >= spk[0]:
            p = [C[k] for k in C if bt - spk[2] <= k < bt]
            if p and best - min(p) >= spk[1]: b = spk[3]
        if pct and best >= 4 and c <= best * pct: return nxt
        if not pct and best >= arm and c <= best - b: return nxt
        if stall and 2 <= best < 3 and m - bt >= 10: return nxt
    return P[-1][4] * .97 - 1

import sys; sys.path.insert(0, "bots"); sys.argv = ["belle.py", "none"]
src = open("bots/belle.py").read(); i = src.find('\nif __name__'); i = i if i > 0 else src.rfind("\nif len(sys.argv)")
ns = {"__name__": "belle_lib"}; exec(compile(src[:i] if i > 0 else src, "belle", "exec"), ns)
df = ns["bars"](ns["SYMS"].get("ES", "ES=F"), "1h", "3mo"); print("1h bars", len(df), df.index[0])
BI = {}
for d in sorted({x["d"] for x in T}):
    now = dt.datetime.combine(dt.date.fromisoformat(d), dt.time(6, 45), ET)
    try:
        g = df[(df.index <= now) & (df.index >= now - dt.timedelta(days=7))]; BI[d] = ns["htf_bias"](g, now)
    except Exception as e: print(d, "no read", type(e).__name__, e)
print({d: b[0] for d, b in BI.items()})
def al(x):
    b = str(BI.get(x["d"], ("",))[0]).lower(); s = 1 if "bull" in b or "call" in b or "up" == b else (-1 if "bear" in b or "put" in b or "down" == b else 0)
    return "no read / neutral" if not s else ("WITH the read" if (s == 1) == (x["side"] == "CALLS") else "AGAINST the read")
PL = {"actual": {}, "her 100 back rule (live)": dict(arm=2.5, live=6), "100 back from +300": dict(arm=4), "30% drop from +300": dict(pct=.7), "200 back from +300": dict(arm=4, back=2), "300 back from +500": dict(arm=6, back=3), "hold, 1000+ only": dict(arm=11), }
days = sorted({x["d"] for x in T}); cut = days[len(days) // 2]
for n, q in (("SPX morning", lambda x: x["root"] == "SPX" and x["t"] < 750), ("SPX 14:00 on", lambda x: x["root"] == "SPX" and x["t"] >= 840), ("SPY morning", lambda x: x["root"] == "SPY" and x["t"] < 750), ("EVERY TRADE", lambda x: True)):
    for a in ("WITH the read", "AGAINST the read", "no read / neutral"):
        g = [x for x in T if q(x) and al(x) == a]
        if not g: continue
        mx = [max(b[2] for b in x["P"]) for x in g]
        print(f"\n{n} | {a}: n={len(g)} | hit +100 {sum(m>=2 for m in mx)/len(g):.0%} | +300 {sum(m>=4 for m in mx)/len(g):.0%} | +500 {sum(m>=6 for m in mx)/len(g):.0%} | +1000 {sum(m>=11 for m in mx)} = {sum(m>=11 for m in mx)/len(g):.0%}")
        for k, p in PL.items():
            v = [x["act"] if k == "actual" else go(x, **p) for x in g]; h = [[y for y, x in zip(v, g) if (x["d"] < cut) == z] or [0] for z in (True, False)]
            print(f"   {S.mean(v)*100:+5.0f}% ({S.mean(h[0])*100:+.0f} / {S.mean(h[1])*100:+.0f}) win {sum(y>0 for y in v)/len(v):3.0%} sold 1000+: {sum(y>=9.5 for y in v)}  {k}")
