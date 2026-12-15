"""Open vs day test (Titi, Dec 14): does the first 30 minutes predict a range day vs a big day? ~2 years of SPY 5m (Alpaca IEX).
Same measures as the 54-day SPX check: first 30 min range (09:30-10:00), ADR = average range of the 10 days before,
open inside/outside yesterday's RTH range, gap vs yesterday's close; trend day = close >= 60% of the range from the open.
SPY points x10 ~ SPX points."""
import os, datetime as dt, requests, collections
import pandas as pd
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York")
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"], "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"]}
start = dt.datetime(2024, 12, 1, tzinfo=dt.timezone.utc); end = dt.datetime(2026, 12, 12, tzinfo=dt.timezone.utc)
out, tok = [], None
while True:
    p = {"timeframe": "5Min", "start": start.isoformat(), "end": end.isoformat(), "feed": "iex", "limit": 10000, "adjustment": "raw"}
    if tok: p["page_token"] = tok
    j = requests.get("https://data.alpaca.markets/v2/stocks/SPY/bars", headers=H, params=p, timeout=60).json()
    out += j.get("bars") or []; tok = j.get("next_page_token")
    if not tok: break
g = pd.DataFrame(out); g["t"] = pd.to_datetime(g.t, utc=True).dt.tz_convert(ET); g = g.set_index("t")
g = g[(g.index.time >= dt.time(9, 30)) & (g.index.time < dt.time(16, 0))]
days = sorted(set(g.index.date)); rows = []
for i in range(1, len(days)):
    x = g[g.index.date == days[i]]; p = g[g.index.date == days[i - 1]]
    if len(x) < 70 or len(p) < 70: continue
    o, hi, lo, c = x.o.iloc[0], x.h.max(), x.l.min(), x.c.iloc[-1]
    orr = x[x.index.time < dt.time(10, 0)]
    rows.append(dict(d=days[i], wd=pd.Timestamp(days[i]).day_name()[:3], rng=(hi - lo) * 10, net=(c - o) * 10,
                     orng=(orr.h.max() - orr.l.min()) * 10, gap=(o - p.c.iloc[-1]) * 10, inside=p.l.min() < o < p.h.max(),
                     am=(x[x.index.time < dt.time(12, 0)].h.max() - x[x.index.time < dt.time(12, 0)].l.min()) * 10,
                     pm=(x[x.index.time >= dt.time(13, 30)].h.max() - x[x.index.time >= dt.time(13, 30)].l.min()) * 10))
df = pd.DataFrame(rows); df["adr"] = df.rng.rolling(10).mean().shift(1); df = df.dropna()
df["orp"] = df.orng / df.adr; df["trend"] = (df.net.abs() >= 0.6 * df.rng) & (df.rng >= 50)
def grp(name, m):
    s = df[m]
    return f"| {name} | {len(s)} | {s.rng.mean():.0f} | {s.pm.mean():.0f} | {100 * s.trend.mean():.0f}% |"
L = [f"# Open vs day: SPY 5m (IEX), {df.d.min()} to {df.d.max()}, {len(df)} days (SPX pts = SPY x10)", "",
     "| Opening evidence by 10:00 ET | Days | Avg day range | Avg afternoon range (13:30+) | Trend days |", "|---|---|---|---|---|",
     grp("All days", df.rng > 0),
     grp("Inside yesterday's range + first 30 min < 30% ADR (RANGE DAY)", df.inside & (df.orp < 0.30)),
     grp("Outside yesterday's range or first 30 min >= 40% ADR (BIG DAY)", (~df.inside) | (df.orp >= 0.40)),
     grp("Neither (WAIT FOR PROOF)", ~(df.inside & (df.orp < 0.30)) & ~((~df.inside) | (df.orp >= 0.40))),
     grp("Gap >= 25 pts", df.gap.abs() >= 25), grp("First 30 min >= 50% ADR", df.orp >= 0.5), grp("First 30 min < 25% ADR", df.orp < 0.25), ""]
L += ["## By weekday", "", "| Day | Days | Avg range | Avg afternoon | Trend days |", "|---|---|---|---|---|"]
for w in ("Mon", "Tue", "Wed", "Thu", "Fri"):
    L.append(grp(w, df.wd == w))
def third_fri(d):
    f = dt.date(d.year, d.month, 15); return f + dt.timedelta(days=(4 - f.weekday()) % 7)
df["opexwk"] = df.d.apply(lambda d: 0 <= (third_fri(d) - d).days <= 4); df["opex"] = df.d.apply(lambda d: d == third_fri(d))
df["tw"] = df.d.apply(lambda d: d == third_fri(d) and d.month in (3, 6, 9, 12))
L += ["", "## Opex", "", "| Group | Days | Avg range | Avg afternoon | Trend days |", "|---|---|---|---|---|",
      grp("Opex week", df.opexwk), grp("Other weeks", ~df.opexwk), grp("Opex day (3rd Fri)", df.opex), grp("Triple witching day", df.tw),
      "", "## Tuesdays by opening evidence", "", "| Group | Days | Avg range | Avg afternoon | Trend days |", "|---|---|---|---|---|",
      grp("Tue RANGE DAY open", (df.wd == "Tue") & df.inside & (df.orp < 0.30)), grp("Tue BIG DAY open", (df.wd == "Tue") & ((~df.inside) | (df.orp >= 0.40)))]
open("results/open_vs_day.md", "w").write("\n".join(L) + "\n"); print("\n".join(L))
