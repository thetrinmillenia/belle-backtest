"""Titi, Dec 17: VIX against the SPX daily range, this week (triple witching) vs October. And today's 1m EMA taps on SPY. No orders."""
import requests, os, time, datetime as dt, statistics as S, collections
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York")
def y(sym):
    for i in range(5):
        r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}", params={"interval": "1d", "range": "5y"}, headers={"User-Agent": "Mozilla/5.0"}, timeout=20)
        if r.status_code == 200: break
        time.sleep(4)
    q = r.json()["chart"]["result"][0]; b = q["indicators"]["quote"][0]
    return {dt.datetime.fromtimestamp(t, ET).date(): (o, h, l, c) for t, o, h, l, c in zip(q["timestamp"], b["open"], b["high"], b["low"], b["close"]) if None not in (o, h, l, c)}
V, X = y("%5EVIX"), y("%5EGSPC"); D = sorted(set(V) & set(X)); P = {d: D[i - 1] for i, d in enumerate(D) if i}
def st(d):
    o, h, l, c = X[d]; pc = X[P[d]][3]; tr = max(h, pc) - min(l, pc)
    return dict(d=d, vo=V[d][0], vh=V[d][1], vl=V[d][2], vc=V[d][3], rng=h - l, rp=(h - l) / pc * 100, oc=c - o, chg=c - pc, exp=V[P[d]][3] / 15.87 / 100 * pc, tr=tr)
A = [st(d) for d in D if d in P]
def show(n, g):
    if g: print(f"{n}: {len(g)} days | VIX close avg {S.mean(x['vc'] for x in g):.1f} (low {min(x['vl'] for x in g):.1f}, high {max(x['vh'] for x in g):.1f}) | SPX high to low avg {S.mean(x['rng'] for x in g):.0f} pts ({S.mean(x['rp'] for x in g):.2f}%) | VIX expected move avg {S.mean(x['exp'] for x in g):.0f} | 100+ pt days {sum(x['rng'] >= 100 for x in g)} | day moved past the VIX move {sum(x['rng'] > x['exp'] for x in g)/len(g)*100:.0f}%")
w = [x for x in A if dt.date(2026, 12, 14) <= x["d"] <= dt.date(2026, 12, 18)]
print("last date", D[-1]); 
for x in w: print(f"  {x['d']:%a %b %d} VIX open {x['vo']:.2f} high {x['vh']:.2f} low {x['vl']:.2f} close {x['vc']:.2f} | SPX range {x['rng']:.0f} pts ({x['rp']:.2f}%), open to close {x['oc']:+.0f}, change {x['chg']:+.0f} | VIX expected {x['exp']:.0f}")
show("This week", w); show("October 2026", [x for x in A if (x["d"].year, x["d"].month) == (2026, 10)]); show("November 2026", [x for x in A if (x["d"].year, x["d"].month) == (2026, 11)]); show("December before this week", [x for x in A if dt.date(2026, 12, 1) <= x["d"] < dt.date(2026, 12, 14)])
print("October 2026 days with 80+ pts:"); 
for x in A:
    if (x["d"].year, x["d"].month) == (2026, 10) and x["rng"] >= 80: print(f"  {x['d']:%a %b %d} VIX open {x['vo']:.1f} close {x['vc']:.1f} | range {x['rng']:.0f}, open to close {x['oc']:+.0f}")
tw = set()
for yr in range(2021, 2027):
    for mo in (3, 6, 9, 12):
        f = dt.date(yr, mo, 1); f += dt.timedelta(days=(4 - f.weekday()) % 7 + 14); tw |= {f - dt.timedelta(days=i) for i in range(5)}
o = [x for x in A if x["d"] >= dt.date(2022, 1, 1)]
print("\nsince 2022:"); show("triple witching weeks", [x for x in o if x["d"] in tw]); show("all other weeks", [x for x in o if x["d"] not in tw])
for a, b in ((0, 15), (15, 18), (18, 22), (22, 30), (30, 99)):
    g = [x for x in o if a <= V[P[x["d"]]][3] < b]; show(f"VIX {a} to {b} the day before", g); show(f"   of those, triple witching weeks", [x for x in g if x["d"] in tw])
# today's 1m taps
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
r = requests.get("https://data.alpaca.markets/v2/stocks/SPY/bars", headers=H, params=dict(timeframe="1Min", feed="sip", start="2026-12-15T09:00:00Z", end="2026-12-17T21:00:00Z", limit=10000), timeout=60).json()["bars"]
e = {13: None, 50: None, 200: None}; R = []
for b in r:
    t = dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(ET)
    for n in e: e[n] = b["c"] if e[n] is None else e[n] + (b["c"] - e[n]) * 2 / (n + 1)
    R.append((t, b["o"], b["h"], b["l"], b["c"], dict(e)))
print("\nSPY 1m today, 50 and 200 EMA taps (SPX points):"); last = {}
for i in range(1, len(R)):
    t, o_, h, l, c, q = R[i]; m = t.hour * 60 + t.minute
    if t.date() != dt.date(2026, 12, 17) or not 575 <= m < 957: continue
    for n in (50, 200):
        for s in (1, -1):
            if (R[i-1][4] - R[i-1][5][n]) * s > 0 and (l <= q[n] + .05 if s > 0 else h >= q[n] - .05) and (c - q[n]) * s >= 0 and i - last.get((n, s), -99) > 10:
                last[n, s] = i; post = [z for z in R[i+1:] if z[0].date() == t.date() and z[0].hour * 60 + z[0].minute < 960]
                if not post: continue
                px = post[0][1]; f = lambda k: (max((z[2]-px) if s > 0 else (px-z[3]) for z in post[:k]) * 10, max((px-z[3]) if s > 0 else (z[2]-px) for z in post[:k]) * 10)
                a, zz = f(30), f(999); print(f"  {m//60}:{m%60:02d} {n} EMA {q[n]:.2f} {'CALLS' if s > 0 else 'PUTS'} | 30 min best +{a[0]:.0f} against -{a[1]:.0f} | to 15:59 best +{zz[0]:.0f} against -{zz[1]:.0f}, ended {(post[-1][4]-px)*s*10:+.0f}")
