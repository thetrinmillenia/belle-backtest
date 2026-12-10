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
