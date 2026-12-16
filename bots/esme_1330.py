"""THE 13:30 -> 15:50 KEY (Titi, Dec 15 2026: "this is a major key unlock", an ATM Method tip). Harper runs it every day.

Does the 15:50 ET lotto pay when it goes the same way as the day's first 13:30 alert? First 25 days: the same side reached
+100% on 15 of 25 days, the other side on 7 of 25. Each day: the first Belle alert from 13:30 to 13:59 ET, then the SPX call
and the SPX put nearest the money that cost $1.00 to $2.00 at 15:49 ET, and the best price each one reached by 15:59.
Days whose option bars are not out yet are filled in on the next run. Read only, no orders, no Discord.
"""
import csv
import datetime as dt
import os
from zoneinfo import ZoneInfo

import requests

ET = ZoneInfo("America/New_York")
DATA = "https://data.alpaca.markets"
LOG = "results/esme_1330_log.csv"
COLS = ["date", "alert_time", "alert_side", "same_best_pct", "opposite_best_pct", "same_close_pct", "opposite_close_pct"]


def first_alert(day):
    """(time, side) of the first 13:30 to 13:59 alert: bought (peaks.csv), or skipped (shadow_signals via peaks.csv)."""
    with open("results/peaks.csv") as fh:
        r = sorted((x["time_et"], x["side"]) for x in csv.DictReader(fh)
                   if x["date"] == str(day) and x["source"] != "manual" and "13:30" <= x["time_et"] <= "13:59")
    return r[0] if r else None


def grade(day, h):
    """{'CALLS': (best %, close %), 'PUTS': ...} for the 15:49 ET contracts, or {} when the bars are not out."""
    at = lambda hh, mm: dt.datetime.combine(day, dt.time(hh, mm), ET).isoformat()
    s = requests.get(f"{DATA}/v2/stocks/SPY/bars", headers=h, timeout=20,
                     params={"timeframe": "1Min", "feed": "iex", "start": at(15, 40), "end": at(15, 48), "limit": 20}).json().get("bars") or []
    if not s:
        return {}
    k0 = round(s[-1]["c"] * 10.03 / 5) * 5
    syms = [f"SPXW{day:%y%m%d}{cp}{int((k0 + d * i * 5) * 1000):08d}" for cp, d in (("C", 1), ("P", -1)) for i in range(-5, 25)]
    b = requests.get(f"{DATA}/v1beta1/options/bars", headers=h, timeout=30,
                     params={"symbols": ",".join(syms), "timeframe": "1Min", "start": at(15, 49), "end": at(15, 59), "limit": 10000}).json().get("bars") or {}
    out, cost = {}, {}
    for sym, x in b.items():
        side, e = ("CALLS" if sym[-9] == "C" else "PUTS"), x[0]["o"] + 0.05
        if 1.0 <= e <= 2.0 and e > cost.get(side, 0):
            cost[side] = e
            best = max(v["h"] if v["h"] <= max(v["o"], v["c"]) * 2 else max(v["o"], v["c"]) for v in x)
            out[side] = (round((best / e - 1) * 100), round((x[-1]["c"] / e - 1) * 100))
    return out


def update(day):
    """Adds today and fills in days still waiting for prices. Returns the lines for Harper's review."""
    h = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
    rows = list(csv.DictReader(open(LOG))) if os.path.exists(LOG) else []
    have = {r["date"] for r in rows}
    for k in range(7, -1, -1):
        d = day - dt.timedelta(days=k)
        a = first_alert(d) if d.weekday() < 5 and str(d) not in have else None
        if a:
            rows.append(dict(zip(COLS, [str(d), a[0], a[1], "", "", "", ""])))
    for r in rows:
        d = dt.date.fromisoformat(r["date"])
        if r["same_best_pct"] == "" and r["opposite_best_pct"] == "" and (day - d).days <= 10:
            g = grade(d, h)
            o = "PUTS" if r["alert_side"] == "CALLS" else "CALLS"
            if r["alert_side"] in g:
                r["same_best_pct"], r["same_close_pct"] = g[r["alert_side"]]
            if o in g:
                r["opposite_best_pct"], r["opposite_close_pct"] = g[o]
    rows.sort(key=lambda r: r["date"])
    with open(LOG, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)
    L = ["## ATM Method tip: the 13:30 alert and the 15:50 trade", ""]
    t = next((r for r in rows if r["date"] == str(day)), None)
    pc = lambda v: "pending" if v == "" else f"{float(v):+.0f}%"
    L.append(f"Today: the {t['alert_time']} ET alert was {t['alert_side'].lower()}. At 15:50, the same side went to {pc(t['same_best_pct'])}, "
             f"the other side to {pc(t['opposite_best_pct'])}." if t else "Today: no 13:30 alert.")
    for nm, c in (("Same way as the 13:30 alert", "same_best_pct"), ("The other way", "opposite_best_pct")):
        v = [float(r[c]) for r in rows if r[c] != ""]
        if v:
            n = sum(x >= 100 for x in v)
            L += ["", f"{nm}: reached +100% on {n} of {len(v)} days ({n / len(v) * 100:.0f}%)"]
    return L + [""]
