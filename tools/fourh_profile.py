"""4H profile check (Titi, Dec 14): ICT 4H profiles on ES. Day = Globex 18:00 ET to 17:00 ET, 4H candles open at
18:00, 22:00, 02:00, 06:00, 10:00 and 14:00 ET. Her read: the 02:00, 06:00 or 10:00 candle makes the reversal (a high
or low of the day), and the later 4H candles continue away from it. 1h ES bars (Yahoo ES=F), last ~60 trading days."""
import datetime as dt, requests, collections
import pandas as pd
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York")
j = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/ES=F", params={"interval": "1h", "range": "100d", "includePrePost": "true"},
                 headers={"User-Agent": "Mozilla/5.0"}, timeout=30).json()["chart"]["result"][0]
q = j["indicators"]["quote"][0]
df = pd.DataFrame({"o": q["open"], "h": q["high"], "l": q["low"], "c": q["close"]}, index=pd.to_datetime(j["timestamp"], unit="s", utc=True).tz_convert(ET)).dropna()
def sess(t):   # Globex day the bar belongs to (18:00 starts the next day)
    d = t.date() + dt.timedelta(days=1) if t.hour >= 18 else t.date()
    return d
df["day"] = [sess(t) for t in df.index]
slot = lambda t: {18: "18", 19: "18", 20: "18", 21: "18", 22: "22", 23: "22", 0: "22", 1: "22", 2: "02", 3: "02", 4: "02", 5: "02",
                  6: "06", 7: "06", 8: "06", 9: "06", 10: "10", 11: "10", 12: "10", 13: "10", 14: "14", 15: "14", 16: "14"}.get(t.hour)
df["slot"] = [slot(t) for t in df.index]
df = df[df.slot.notna()]
order = ["18", "22", "02", "06", "10", "14"]
rows = []
for d, g in df.groupby("day"):
    if d.weekday() >= 5 or len(g) < 20: continue
    c4 = g.groupby("slot").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")).reindex(order)
    if c4.isna().any().any(): continue
    hs, ls = c4.h.idxmax(), c4.l.idxmin()
    # the reversal candle: whichever extreme came later in the day is "the turn" only if price then moved away;
    # the earlier extreme is the reversal point of the day
    first = hs if order.index(hs) < order.index(ls) else ls
    kind = "high" if first == hs else "low"
    after = order[order.index(first) + 1:]
    cont = None
    if after:
        cont = (c4.loc["14", "c"] < c4.loc[first, "c"]) if kind == "high" else (c4.loc["14", "c"] > c4.loc[first, "c"])
    # did the 10:00 candle reverse the 02-06 direction and the 14:00 continue the 10:00?
    dir_am = c4.loc["06", "c"] - c4.loc["02", "o"]
    dir_10 = c4.loc["10", "c"] - c4.loc["10", "o"]
    dir_14 = c4.loc["14", "c"] - c4.loc["14", "o"]
    rows.append(dict(day=d, wd=pd.Timestamp(d).day_name()[:3], high=hs, low=ls, first=first, kind=kind, cont=cont,
                     rev10=(dir_am * dir_10 < 0), cont14=(dir_10 * dir_14 > 0)))
r = pd.DataFrame(rows)
L = [f"# 4H profiles on ES: {r.day.min()} to {r.day.max()}, {len(r)} days", "",
     "## Which 4H candle made the day's high / low", "", "| 4H candle (ET) | Day high | Day low |", "|---|---|---|"]
for s in order:
    L.append(f"| {s}:00 | {(r.high == s).sum()} ({100 * (r.high == s).mean():.0f}%) | {(r.low == s).sum()} ({100 * (r.low == s).mean():.0f}%) |")
turn = r[r["first"].isin(["02", "06", "10"])]
L += ["", "## Her profile: the first extreme (the reversal) is in the 02:00, 06:00 or 10:00 candle",
      f"- Days it happened: **{len(turn)} of {len(r)} ({100 * len(turn) / len(r):.0f}%)**",
      f"- On those days, the 14:00 candle closed further away from the reversal (continuation): **{100 * turn['cont'].mean():.0f}%**"]
for s in ("02", "06", "10"):
    t = r[r["first"] == s]
    if len(t): L.append(f"  - {s}:00 reversal: {len(t)} days, continued {100 * t['cont'].mean():.0f}%")
L += ["", "## 10:00 candle", f"- 10:00 4H candle closed against the 02:00-10:00 move (reversal): {100 * r.rev10.mean():.0f}% of days",
      f"- 14:00 candle closed the same way as the 10:00 candle: {100 * r.cont14.mean():.0f}% of days",
      f"- When the 10:00 reversed the morning: 14:00 continued the 10:00 {100 * r[r.rev10].cont14.mean():.0f}% ({r.rev10.sum()} days)", "",
      "## Last 3 weeks, day by day", "", "| Day | High in | Low in | First extreme (turn) | Continued after |", "|---|---|---|---|---|"]
for _, x in r[r.day >= r.day.max() - dt.timedelta(days=21)].iterrows():
    L.append(f"| {x.day} {x.wd} | {x.high}:00 | {x.low}:00 | {x['first']}:00 {x.kind} | {'yes' if x.cont else 'no'} |")
open("results/fourh_profile.md", "w").write("\n".join(L) + "\n"); print("\n".join(L))
