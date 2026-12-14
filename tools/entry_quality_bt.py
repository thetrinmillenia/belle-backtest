"""Entry quality test (Titi, Dec 14): "we need better entries and patience". For every SPX trade Penny took, what did the
SPY 5m chart look like at the entry, and does it split clean winners (+100% without dipping past -50%) from
shakeouts (dipped past -50%, then +100%) and losers (never +100%)? Outcomes from results/peaks.csv.
Features: stretch from the 5m 14 EMA (chasing vs on the retest), 14 vs 50 EMA with the trade, last 5m candle with
or against the trade, minute inside the 30 min block, entry number of the day, morning vs afternoon."""
import csv, datetime as dt, os, requests, collections
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); UTC = dt.timezone.utc
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"], "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"]}
D = "https://data.alpaca.markets"

def day_bars(day):
    s = dt.datetime.combine(day - dt.timedelta(days=4), dt.time(9, 30), ET).astimezone(UTC)
    e = dt.datetime.combine(day, dt.time(16, 0), ET).astimezone(UTC)
    j = requests.get(f"{D}/v2/stocks/SPY/bars", headers=H, timeout=30, params={"timeframe": "5Min", "start": s.isoformat(),
                     "end": e.isoformat(), "feed": "iex", "limit": 10000}).json()
    out = []
    for b in j.get("bars") or []:
        t = dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(ET)
        if dt.time(9, 30) <= t.time() < dt.time(16, 0): out.append((t, b))
    return out

def ema(vals, n):
    k, e, o = 2 / (n + 1), None, []
    for v in vals:
        e = v if e is None else v * k + e * (1 - k); o.append(e)
    return o

cache, rows = {}, []
for r in csv.DictReader(open("results/peaks.csv")):
    if r["source"] != "penny" or not r["contract"].startswith("SPXW"): continue
    day = dt.date.fromisoformat(r["date"]); hh, mm = map(int, r["time_et"].split(":")); m0 = hh * 60 + mm
    if day not in cache: cache[day] = day_bars(day)
    bb = cache[day]
    t0 = dt.datetime.combine(day, dt.time(hh, mm), ET)
    idx = [i for i, (t, b) in enumerate(bb) if t + dt.timedelta(minutes=5) <= t0]   # last closed 5m bar
    if len(idx) < 60: continue
    i = idx[-1]; cl = [b["c"] for t, b in bb[: i + 1]]
    e14, e50 = ema(cl, 14)[-1], ema(cl, 50)[-1]
    rng = [b["h"] - b["l"] for t, b in bb[i - 13: i + 1]]; atr = sum(rng) / len(rng) or 0.01
    dirn = -1 if r["side"] == "PUTS" else 1
    stretch = (cl[-1] - e14) * dirn / atr          # + = price already far in the trade's direction (chasing)
    last = bb[i][1]; candle = 1 if (last["c"] - last["o"]) * dirn > 0 else -1
    dip, peak = float(r["dip_pct"] or 0), float(r["peak_pct"] or 0)
    out = "clean" if peak >= 100 and dip > -50 else ("shakeout" if peak >= 100 else "loser")
    rows.append({"out": out, "pm": m0 >= 810, "stretch": stretch, "stack": (e14 - e50) * dirn > 0,
                 "candle": candle, "blk": mm % 30, "no": int(r["entry_no"] or 1)})

def tab(title, key, groups):
    L = [f"### {title}", "", "| Group | Trades | Clean win | Shakeout win | Loser | Clean % |", "|---|---|---|---|---|---|"]
    for name, f in groups:
        g = [x for x in rows if f(x)]
        if not g: continue
        c = collections.Counter(x["out"] for x in g)
        L.append(f"| {name} | {len(g)} | {c['clean']} | {c['shakeout']} | {c['loser']} | {100*c['clean']/len(g):.0f}% |")
    return L + [""]

L = [f"# Entry quality test: {len(rows)} SPX trades", "",
     "Clean win = +100% without first dipping past -50%. Shakeout = dipped past -50%, then +100%. Loser = never +100%.", "",
     "Stretch = how far SPY already was from the 5m 14 EMA in the trade's direction, in 5m candle ranges (ATR).", ""]
G = [("All", lambda x: True), ("Morning", lambda x: not x["pm"]), ("Afternoon 13:30+", lambda x: x["pm"])]
L += tab("Overall", None, G)
for part, pf in (("All day", lambda x: True), ("Afternoon only", lambda x: x["pm"])):
    L += tab(f"Stretch from the 14 EMA ({part})", None, [
        ("Against / at the 14 (< 0.5 ATR)", lambda x, pf=pf: pf(x) and x["stretch"] < 0.5),
        ("0.5 to 1.5 ATR", lambda x, pf=pf: pf(x) and 0.5 <= x["stretch"] < 1.5),
        ("Chasing (1.5+ ATR)", lambda x, pf=pf: pf(x) and x["stretch"] >= 1.5)])
    L += tab(f"14 vs 50 EMA ({part})", None, [("14 past the 50 with the trade", lambda x, pf=pf: pf(x) and x["stack"]),
                                              ("14 against the trade", lambda x, pf=pf: pf(x) and not x["stack"])])
    L += tab(f"Last 5m candle ({part})", None, [("With the trade", lambda x, pf=pf: pf(x) and x["candle"] == 1),
                                                ("Against the trade (pullback)", lambda x, pf=pf: pf(x) and x["candle"] == -1)])
    L += tab(f"Minute inside the 30 min block ({part})", None, [("First 10 min (:00-:09 / :30-:39)", lambda x, pf=pf: pf(x) and x["blk"] < 10),
                                                                ("Middle (:10-:19 / :40-:49)", lambda x, pf=pf: pf(x) and 10 <= x["blk"] < 20),
                                                                ("Last 10 min (:20-:29 / :50-:59)", lambda x, pf=pf: pf(x) and x["blk"] >= 20)])
    L += tab(f"Entry number of the day ({part})", None, [("1-2", lambda x, pf=pf: pf(x) and x["no"] <= 2),
                                                         ("3+", lambda x, pf=pf: pf(x) and x["no"] >= 3)])
L += tab("Combined: 14 past the 50 + not chasing (< 1.5 ATR)", None, [
    ("All day", lambda x: x["stack"] and x["stretch"] < 1.5), ("Afternoon", lambda x: x["pm"] and x["stack"] and x["stretch"] < 1.5),
    ("Everything else", lambda x: not (x["stack"] and x["stretch"] < 1.5))])
open("results/entry_quality_bt.md", "w").write("\n".join(L) + "\n")
print("\n".join(L))
