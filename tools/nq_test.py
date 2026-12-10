"""15:50 algo test on real NQ futures (Titi, Dec 10). Yahoo NQ=F 5m bars (last ~60 days).
First 5m candle of the day: the 09:30 ET candle (also checked: the 18:00 ET Globex open the evening before).
Outcome: NQ's move from the 15:45 close (Esme's entry) to the 16:00 close, and from 15:50 to 16:00."""
import datetime as dt, os, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York")
r = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/NQ%3DF", params={"interval": "5m", "range": "60d"},
                 headers={"User-Agent": "Mozilla/5.0"}, timeout=30).json()["chart"]["result"][0]
q = r["indicators"]["quote"][0]
D = {}
for i, ts in enumerate(r["timestamp"]):
    if q["open"][i] is None: continue
    t = dt.datetime.fromtimestamp(ts, ET)
    D.setdefault(t.date(), {})[t.hour * 60 + t.minute] = {"o": q["open"][i], "c": q["close"][i]}
days = sorted(D); res = {"rth": [0, 0, 0], "globex": [0, 0, 0]}; lines = []
for i, day in enumerate(days):
    b = D[day]
    if day.weekday() > 4 or not all(m in b for m in (570, 945, 950, 955)): continue
    end = b[955]["c"]
    mv45, mv50 = end - b[945]["c"], end - b[950]["o"]
    rth = 1 if b[570]["c"] >= b[570]["o"] else -1
    prev = days[i - 1] if i else None
    g = D.get(prev, {}).get(1080) if prev else None
    glx = (1 if g["c"] >= g["o"] else -1) if g else 0
    for k, d in (("rth", rth), ("globex", glx)):
        if d:
            res[k][0] += 1; res[k][1] += mv45 * d > 0; res[k][2] += mv50 * d > 0
    lines.append(f"| {day} | {'green' if rth == 1 else 'red'} | {mv45:+.1f} | {mv50:+.1f} | {'yes' if mv45 * rth > 0 else 'no'} |")
n, a, b2 = res["rth"]; gn, ga, gb = res["globex"]
txt = (f"# 15:50 algo test on NQ futures\n\n"
       f"NQ 09:30 first 5m candle: **{a} of {n}** right from the 15:45 close to 16:00, **{b2} of {n}** from 15:50 to 16:00.\n\n"
       f"NQ 18:00 Globex first candle: {ga} of {gn} (15:45 to 16:00), {gb} of {gn} (15:50 to 16:00).\n\n"
       "| day | 09:30 candle | NQ 15:45-16:00 | NQ 15:50-16:00 | right |\n|---|---|---|---|---|\n" + "\n".join(lines))
os.makedirs("results", exist_ok=True); open("results/nq_test.md", "w").write(txt); print(txt[:600])

# extra: points made and a "with the day" check (15:45 close vs the 09:30 open)
pts = wd = wdn = 0; wdp = 0
for day in days:
    b = D[day]
    if day.weekday() > 4 or not all(m in b for m in (570, 945, 955)): continue
    mv = b[955]["c"] - b[945]["c"]; d = 1 if b[570]["c"] >= b[570]["o"] else -1
    pts += mv * d
    w = 1 if b[945]["c"] >= b[570]["o"] else -1
    wdn += 1; wd += mv * w > 0; wdp += mv * w
extra = f"\n\nPoints (NQ, 15:45 to 16:00): first candle rule {pts:+.0f}. With-the-day rule (15:45 above/below the 09:30 open): {wd} of {wdn} right, {wdp:+.0f} pts."
open("results/nq_test.md", "a").write(extra); print(extra)

# Dec 10 (Titi): "it worked every day this week" + "higher structure: under the EMAs at the daily open".
# 1) this week in detail: the 15:50 5m candle alone, and the best move in the trade's direction after the 15:45 close (she sells at peaks)
# 2) EMA filter: at 09:30, NQ under (over) its 1H 50 and 200 EMAs; trade only when the first candle agrees.
allm = sorted((dt.datetime.combine(d, dt.time(0), ET) + dt.timedelta(minutes=m), v) for d in D for m, v in D[d].items())
hc, hrs, cur = [], [], None
for t, v in allm:
    h = t.replace(minute=0)
    if h != cur:
        if cur is not None: hc.append(last); hrs.append(cur)
        cur = h
    last = v["c"]
def emas_at(t):
    c = [x for x, h in zip(hc, hrs) if h < t]
    def e(n):
        k, z = 2 / (n + 1), None
        for x in c: z = x if z is None else x * k + z * (1 - k)
        return z
    return e(50), e(200)
wk = []; f = [0, 0, 0.0]; fa = [0, 0, 0.0]
for day in days:
    b = D[day]
    if day.weekday() > 4 or not all(m in b for m in (570, 945, 950, 955)): continue
    d = 1 if b[570]["c"] >= b[570]["o"] else -1
    e50, e200 = emas_at(dt.datetime.combine(day, dt.time(9, 30), ET))
    o = b[570]["o"]
    st = 1 if (e50 and e200 and o > e50 and o > e200) else (-1 if (e50 and e200 and o < e50 and o < e200) else 0)
    entry = b[945]["c"]
    path = [b[m] for m in (950, 955) if m in b]
    mfe = max((x["c"] - entry) * d for x in path)
    c50 = b[950]["c"] - b[950]["o"]
    mv = b[955]["c"] - entry
    if st == d:
        f[0] += 1; f[1] += mv * d > 0; f[2] += mv * d
    elif st == 0:
        pass
    else:
        fa[0] += 1; fa[1] += mv * d > 0; fa[2] += mv * d
    if day >= dt.date(2026, 12, 7):
        wk.append(f"| {day} | {'green' if d == 1 else 'red'} | {'over' if st == 1 else 'under' if st == -1 else 'mixed'} | {c50:+.1f} | {mv:+.1f} | {mfe:+.1f} |")
extra2 = ("\n\n## This week\n\n| day | 09:30 candle | open vs 1H 50/200 EMA | 15:50 candle | 15:45 close to 16:00 | best move her way |\n|---|---|---|---|---|---|\n"
          + "\n".join(wk) +
          f"\n\n## Higher structure filter\n\nFirst candle AGREES with the open vs the 1H 50/200 EMAs: **{f[1]} of {f[0]}** right, {f[2]:+.0f} NQ pts."
          f"\nFirst candle AGAINST the EMAs: {fa[1]} of {fa[0]} right, {fa[2]:+.0f} pts.")
open("results/nq_test.md", "a").write(extra2); print(extra2)

# Daily EMAs (14 / 50 / 200 on the NQ daily chart) at the daily open, and the peak measure on every day
r2 = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/NQ%3DF", params={"interval": "1d", "range": "2y"},
                  headers={"User-Agent": "Mozilla/5.0"}, timeout=30).json()["chart"]["result"][0]
dc = [(dt.datetime.fromtimestamp(t, ET).date(), c) for t, c in zip(r2["timestamp"], r2["indicators"]["quote"][0]["close"]) if c]
def dema(day, n):
    k, z = 2 / (n + 1), None
    for d0, c in dc:
        if d0 >= day: break
        z = c if z is None else c * k + z * (1 - k)
    return z
rows3 = {"agree": [0, 0, 0.0, 0], "against": [0, 0, 0.0, 0], "all": [0, 0, 0.0, 0]}
for day in days:
    b = D[day]
    if day.weekday() > 4 or not all(m in b for m in (570, 945, 950, 955)): continue
    d = 1 if b[570]["c"] >= b[570]["o"] else -1
    o = b[570]["o"]; es = [dema(day, n) for n in (14, 50, 200)]
    st = 1 if all(o > e for e in es) else (-1 if all(o < e for e in es) else 0)
    mv = b[955]["c"] - b[945]["c"]; mfe = max((b[m]["c"] - b[945]["c"]) * d for m in (950, 955))
    for k in (["all"] + (["agree"] if st == d else ["against"] if st == -d else [])):
        x = rows3[k]; x[0] += 1; x[1] += mv * d > 0; x[2] += mv * d; x[3] += mfe >= 10
extra3 = "\n\n## Daily 14/50/200 EMAs at the open\n\n" + "\n".join(
    f"- {k}: {x[1]} of {x[0]} right at the close, {x[2]:+.0f} NQ pts, best move 10+ pts her way on {x[3]} of {x[0]} days" for k, x in rows3.items())
open("results/nq_test.md", "a").write(extra3); print(extra3)
