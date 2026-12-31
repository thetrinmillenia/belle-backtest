"""EMA HOLD TEST for morning trades (Titi, Dec 31 2026). Read only: no orders, no bot changes.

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


E14, E50 = ema(14), ema(50)
SIDE = {}   # (day, bar open minute) -> +1 when EMA14 > EMA50 at that bar's close, else -1
for i, x in enumerate(rows):
    SIDE[(x[0], x[1])] = 1 if E14[i] > E50[i] else -1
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
          if x["time_et"] < "11:30" and not x["source"].startswith("skipped") and x["source"] != "manual"
          and num(x["sold"]) is not None and x["date"] in DAYS]

res, bad, noapply = [], 0, 0
for x in trades:
    day, m0, e, q = x["date"], mins(x["time_et"]), num(x["entry"]), num(x["qty"]) or 1
    side = 1 if x["side"] == "CALLS" else -1
    actual = num(x["sold"])
    b = opt_bars(x["contract"], day)
    p0 = px_at(b, m0 + 1)
    if not p0 or abs(p0 / e - 1) > 0.35:
        bad += 1
        continue
    first = (m0 // 5) * 5   # the 5m bar the entry happened in
    if SIDE.get((day, first - 5), side) != side:   # EMAs already against at entry: the rule does not apply
        noapply += 1
        res.append(dict(x=x, q=q, e=e, A=actual, B=actual, C=actual, applied=False))
        continue
    exit_m = 955
    for m in range(first, 955, 5):
        if (day, m) in SIDE and SIDE[(day, m)] != side:
            exit_m = m + 5   # that bar has closed
            break
    pB = px_at(b, exit_m) or actual
    pC, stopped = pB, False
    for m in range(m0 + 1, exit_m + 1):   # the -50% stop first
        lo = b.get(m, (None, None))[0]
        if lo is not None and lo <= e * 0.5:
            pC, stopped = e * 0.5, True
            break
    res.append(dict(x=x, q=q, e=e, A=actual, B=pB, C=pC, applied=True, exit_m=exit_m, stopped=stopped))


def summ(lst, k, root=None):
    L = [r for r in lst if root is None or r["x"]["contract"].startswith(root)]
    usd = sum((r[k] - r["e"]) * r["q"] * 100 for r in L)
    wins = sum(r[k] > r["e"] for r in L)
    dbl = sum(r[k] >= 2 * r["e"] for r in L)
    return len(L), usd, wins, dbl


out = ["# EMA hold test, morning trades (read only)", "",
       f"Trades before 11:30 ET, Oct 20 to Dec 29: {len(trades)}. Left out for bad option data: {bad}. "
       f"EMAs already against at entry (rule not used, real exit kept): {noapply}.", "",
       "| Group | Version | Trades | Result | Green | Sold at +100% or more |", "|---|---|---|---|---|---|"]
for root, lab in ((None, "All"), ("SPXW", "SPX"), ("SPY", "SPY")):
    for k, name in (("A", "What Penny did"), ("B", "EMA hold"), ("C", "EMA hold + -50% stop")):
        n, usd, w, d2 = summ(res, k, root)
        out.append(f"| {lab} | {name} | {n} | {'+' if usd >= 0 else '-'}${abs(usd):,.0f} | {w} | {d2} |")
out += ["", "Trades the rule changed (EMA hold + -50% stop vs real exit):", "",
        "| Day | Entry ET | Contract | Entry | Real exit | EMA exit ET | EMA exit price | Change |", "|---|---|---|---|---|---|---|---|"]
for r in res:
    if r["applied"] and abs(r["C"] - r["A"]) > 0.005:
        em = r["exit_m"]
        out.append(f"| {r['x']['date']} | {r['x']['time_et']} | {r['x']['contract']} | {r['e']:.2f} | {r['A']:.2f} | "
                   f"{em // 60:02d}:{em % 60:02d}{' (stop)' if r['stopped'] else ''} | {r['C']:.2f} | "
                   f"{'+' if r['C'] >= r['A'] else '-'}${abs(r['C'] - r['A']) * r['q'] * 100:,.0f} |")
os.makedirs("results", exist_ok=True)
open("results/ema_hold_bt.md", "w").write("\n".join(out) + "\n")
print("\n".join(out[:16]))
