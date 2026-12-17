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

def go(x, drop=None, floor=None, now_=False, red=False, t0=950):
    Z = [b for b in x["P"] if b[0] >= t0]; on = False; best = 0
    for i, (m, o, h, l, c) in enumerate(Z):
        nxt = (Z[i + 1][1] if i + 1 < len(Z) else c) * .97 - 1
        if h >= 2:
            if now_: return max(2, o) * .97 - 1 if not on else 0
            on = True
        if on:
            best = max(best, h)
            if drop and c <= best * drop: return nxt
            if floor and c < floor: return nxt
            if red and c < o: return nxt
    return x["P"][-1][4] * .97 - 1
L = [x for x in T if x["P"][-1][0] >= 955]
for nm, g in (("SPX any entry", [x for x in L if x["root"] == "SPX"]), ("SPX entered 14:30 on", [x for x in L if x["root"] == "SPX" and x["t"] >= 870]), ("SPX entered 15:45 on", [x for x in L if x["root"] == "SPX" and x["t"] >= 945]), ("SPY any", [x for x in L if x["root"] == "SPY"])):
    g = [x for x in g if any(b[0] >= 950 and b[2] >= 2 for b in x["P"])]
    if len(g) < 3: continue
    P = {"sell at +100 at once": dict(now_=True), "hold 15:59": {}, "first red minute": dict(red=True)}
    for d in (.95, .9, .85, .8, .7, .6, .5): P[f"{round((1-d)*100)}% off best"] = dict(drop=d); P[f"{round((1-d)*100)}% off best or under +100"] = dict(drop=d, floor=2)
    P["only under +100"] = dict(floor=2)
    print(f"\n== {nm}: {len(g)} at +100% or more after 15:50, best reached avg {S.mean(max(b[2] for b in x['P'] if b[0]>=950)-1 for x in g)*100:+.0f}%")
    for a, k, w, md in sorted(((S.mean(v), k, min(v), S.median(v)) for k, p in P.items() for v in [[go(x, **p) for x in g]]), reverse=True): print(f"avg {a*100:+5.0f}%  median {md*100:+5.0f}%  worst {w*100:+5.0f}%  {k}")
# SPX buys that never filled
print("\nSPX BUY ORDERS"); B, until = [], "2026-12-17T13:00:00Z"
while True:
    j = requests.get("https://paper-api.alpaca.markets/v2/orders", headers=H, params={"status": "closed", "limit": 500, "until": until, "after": "2026-11-16T00:00:00Z", "direction": "desc"}, timeout=40).json()
    if not j: break
    B += j; until = j[-1]["submitted_at"]
    if len(j) < 500: break
seen = set(); N = collections.defaultdict(lambda: [0, 0]); miss = []
for o in B:
    if o["id"] in seen or o["side"] != "buy" or len(o["symbol"]) < 15: continue
    seen.add(o["id"]); t = dt.datetime.fromisoformat(o["submitted_at"].replace("Z", "+00:00")).astimezone(ET); r = "SPX" if o["symbol"].startswith("SPXW") else "SPY"
    k = (r, (t.hour * 60 + t.minute) // 30 * 30); ok = float(o["filled_qty"]) > 0; N[k][0] += 1; N[k][1] += not ok
    if not ok and r == "SPX":
        e = o.get("canceled_at") or o.get("expired_at") or o.get("failed_at") or o.get("replaced_at"); w = (dt.datetime.fromisoformat(e.replace("Z", "+00:00")).astimezone(ET) - t).total_seconds() if e else 0
        miss.append((str(t)[5:16], o["symbol"][-9:], o["limit_price"], o["status"], f"{w:.0f}s", o["client_order_id"][:24]))
for k, v in sorted(N.items()): print(k[0], f"{k[1]//60}:{k[1]%60:02d}", f"orders {v[0]} unfilled {v[1]}")
for m in sorted(miss): print(*m)
