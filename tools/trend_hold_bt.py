"""TREND DAY RUNNER TEST (Titi, Dec 31 2026: "trend versus chop days ... hold longer"; Dec 31 SPX 7205P was sold at
+111% and kept running). Read only: no orders, no bot changes. Built on the EMA hold test below.
Trend at the moment Max sold a winner (+100% or more): SPX 5m EMA 14, 50 and 200 stacked the trade's way AND
EMA14 at least 0.10% away from EMA50 (lines spread, not tangled). Chop = anything else (real exit kept).
On trend: hold until the 5m EMA14/50 cross against the trade or 15:55 ET, never below +100% (floor = 2x entry).
Old notes:
EMA HOLD TEST for morning trades (Titi, Dec 31 2026). Read only: no orders, no bot changes.

Question: "use the EMAs to find the trend and stay in the trade in the morning".
Trades: every morning Penny trade in results/peaks.csv (entry before 11:30 ET), Oct 20 to Dec 29.
Trend: SPX 5m EMA 14 and EMA 50 (data/GSPC.csv, regular hours). Calls stay in while EMA14 > EMA50, puts while EMA14 < EMA50.
Exit = the first 5m close after the entry where the EMAs cross against the trade (or 15:55 ET).
If the EMAs were already against the trade at entry, the rule does not apply and the trade keeps its real exit.
Prices: Alpaca 1-minute option bars (indicative feed). A trade whose bar price at entry is more than 35% away from
the real fill is left out (bad data) and counted.
Versions: A = what Penny really did. B = EMA hold. C = EMA hold plus the -50% stop (the stop stays at 50%).
"""
import csv
import datetime as dt
import os

import requests

H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def mins(t):
    return int(t[:2]) * 60 + int(t[3:5])


# SPX 5m and its EMAs (regular hours, one continuous series)
rows = []
for r in csv.DictReader(open("data/GSPC.csv")):
    m = int(r["Datetime"][11:13]) * 60 + int(r["Datetime"][14:16])
    if 570 <= m < 960:
        rows.append((r["Datetime"][:10], m, float(r["Close"])))


def ema(n):
    k, e, out = 2 / (n + 1), None, []
    for x in rows:
        e = x[2] if e is None else e + k * (x[2] - e)
        out.append(e)
    return out


E14, E50, E200 = ema(14), ema(50), ema(200)
TREND = {}
SIDE = {}   # (day, bar open minute) -> +1 when EMA14 > EMA50 at that bar's close, else -1
for i, x in enumerate(rows):
    SIDE[(x[0], x[1])] = 1 if E14[i] > E50[i] else -1
    st = 1 if E14[i] > E50[i] > E200[i] else (-1 if E14[i] < E50[i] < E200[i] else 0)
    TREND[(x[0], x[1])] = st if abs(E14[i] - E50[i]) / x[2] >= 0.001 else 0
DAYS = {x[0] for x in rows}


def opt_bars(sym, day):
    off = 4 if day < "2026-11-02" else 5
    start = dt.datetime.fromisoformat(day) + dt.timedelta(hours=9 + off, minutes=30)
    p = {"symbols": sym, "timeframe": "1Min", "start": start.strftime("%Y-%m-%dT%H:%M:00Z"),
         "end": (start + dt.timedelta(minutes=391)).strftime("%Y-%m-%dT%H:%M:00Z"), "limit": 1000}
    bars = {}
    while True:
        try:
            j = requests.get("https://data.alpaca.markets/v1beta1/options/bars", headers=H, params=p, timeout=30).json()
        except Exception as ex:
            print("bars failed", sym, type(ex).__name__)
            break
        for x in (j.get("bars") or {}).get(sym, []):
            t = dt.datetime.fromisoformat(x["t"].replace("Z", "")) - dt.timedelta(hours=off)
            bars[t.hour * 60 + t.minute] = (x["l"], x["c"])
        if not j.get("next_page_token"):
            break
        p["page_token"] = j["next_page_token"]
    return bars


def px_at(bars, m, k=0):   # close at or just before minute m
    for back in range(0, 8):
        if m - back in bars:
            return bars[m - back][k]
    return None



trades = [x for x in csv.DictReader(open("results/peaks.csv"))
          if x["time_et"] < "13:30" and not x["source"].startswith("skipped") and x["source"] != "manual"
          and num(x["sold"]) is not None and x["date"] in DAYS and num(x["sold"]) >= 2 * num(x["entry"]) and x["sold_time_et"]]
res, bad, chop = [], 0, 0
for x in trades:
    day, e, q, side, actual = x["date"], num(x["entry"]), num(x["qty"]) or 1, (1 if x["side"] == "CALLS" else -1), num(x["sold"])
    ms = mins(x["sold_time_et"])
    bar = (ms // 5) * 5 - 5   # last closed 5m bar when Max sold
    if TREND.get((day, bar), 0) != side:
        chop += 1
        res.append(dict(x=x, q=q, e=e, A=actual, N=actual, trend=False))
        continue
    b = opt_bars(x["contract"], day)
    if not b:
        bad += 1
        res.append(dict(x=x, q=q, e=e, A=actual, N=actual, trend=False))
        continue
    exit_m = 955
    for m in range((ms // 5) * 5, 955, 5):
        if (day, m) in SIDE and SIDE[(day, m)] != side:
            exit_m = m + 5
            break
    pN = None
    for m in range(ms + 1, exit_m + 1):   # floor at +100%
        lo = b.get(m, (None, None))[0]
        if lo is not None and lo <= 2 * e:
            pN = 2 * e
            break
    if pN is None:
        pN = px_at(b, exit_m, 1) or actual
    res.append(dict(x=x, q=q, e=e, A=actual, N=pN, trend=True, exit_m=exit_m))
A = sum((r["A"] - r["e"]) * r["q"] * 100 for r in res)
N = sum((r["N"] - r["e"]) * r["q"] * 100 for r in res)
T = [r for r in res if r["trend"]]
out = ["# Trend day runner test (read only)", "",
       f"Morning and lunch winners (entry before 13:30 ET) Max sold at +100% or more, Oct 20 to Dec 29: {len(trades)}. Trend at the sale: {len(T)}. Chop (kept): {chop}. No price data: {bad}.", "",
       f"Real exits: {'+' if A >= 0 else '-'}${abs(A):,.0f}. With the trend hold: {'+' if N >= 0 else '-'}${abs(N):,.0f} ({'+' if N - A >= 0 else '-'}${abs(N - A):,.0f}).", "",
       "| Day | Entry ET | Contract | Entry | Real exit | Sold ET | Trend exit ET | Trend exit price | Change |", "|---|---|---|---|---|---|---|---|---|"]
for r in T:
    em = r["exit_m"]
    out.append(f"| {r['x']['date']} | {r['x']['time_et']} | {r['x']['contract']} | {r['e']:.2f} | {r['A']:.2f} | {r['x']['sold_time_et']} | "
               f"{em // 60:02d}:{em % 60:02d} | {r['N']:.2f} | {'+' if r['N'] >= r['A'] else '-'}${abs(r['N'] - r['A']) * r['q'] * 100:,.0f} |")
os.makedirs("results", exist_ok=True)
open("results/trend_hold_bt.md", "w").write("\n".join(out) + "\n")
print("\n".join(out))
