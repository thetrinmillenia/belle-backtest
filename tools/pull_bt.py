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
PL = {"live now AM (30% drop + stall)": dict(pct=.7, stall=True), "30% drop, no stall": dict(pct=.7), "actual": None,
      "100 back from +100": {}, "100 back from +150": dict(arm=2.5), "100 back from +200": dict(arm=3), "100 back from +300": dict(arm=4),
      "100 back from +150, live at 500": dict(arm=2.5, live=6), "100 back from +100, live at 500": dict(live=6),
      "100 back +150, quick push at 500 -> 50 back": dict(arm=2.5, spk=(6, 1.5, 5, .5)), "100 back +150, quick push at 500 -> 75 back": dict(arm=2.5, spk=(6, 1.5, 5, .75)),
      "150 back from +150": dict(arm=2.5, back=1.5), "200 back from +200": dict(arm=3, back=2), "100 back +150 + stall": dict(arm=2.5, stall=True)}
days = sorted({x["d"] for x in T}); cut = days[len(days) // 2]
for n, q in (("SPX MORNING", lambda x: x["root"] == "SPX" and x["t"] < 750), ("SPX 14:00 on", lambda x: x["root"] == "SPX" and x["t"] >= 840), ("SPX 13:30-13:59", lambda x: x["root"] == "SPX" and 810 <= x["t"] < 840), ("SPY ALL (info)", lambda x: x["root"] == "SPY")):
    g = [x for x in T if q(x)]; O = []
    for k, a in PL.items():
        v = [x["act"] if a is None else go(x, **a) for x in g]; h = [[y for y, x in zip(v, g) if (x["d"] < cut) == z] or [0] for z in (True, False)]
        up = [(y, max(b[2] for b in x["P"])) for y, x in zip(v, g)]
        O.append((S.mean(v), k, S.mean(h[0]), S.mean(h[1]), sum(y > 0 for y in v) / len(v), S.mean(sorted(v)[:-3]), sum(p >= 2.5 and y < 0 for y, p in up), sum(p >= 2.5 for _, p in up), max(v), sum(y >= 5 for y in v)))
    print(f"\n== {n} n={len(g)} (avg | 1st half | since {cut} | win | w/o best 3 | was +150 and lost | best | sold at 500+)")
    for o in sorted(O, reverse=True): print(f"{o[0]*100:+5.0f}% | {o[2]*100:+5.0f}% | {o[3]*100:+5.0f}% | {o[4]*100:3.0f}% | {o[5]*100:+5.0f}% | {o[6]}/{o[7]} | {o[8]*100:+5.0f}% | {o[9]}  {o[1]}")
