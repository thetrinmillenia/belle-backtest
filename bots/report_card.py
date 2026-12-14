"""BELLE REPORT CARD (Titi, Dec 14 2026, approved). One short post to #belle-reports after the close.

Runs in Nora's job right after Peaks (results/peaks.csv has every contract of the day, bought or skipped).
Replaces the 16:05 ET end of day recap. No orders.
  Alerts / Right: each alert time counts once; right = one of its contracts reached +100% (Nov 3 rule).
  Penny: trades, wins and P/L from what Penny/Sage actually sold.
  Best: the contract that ran the furthest. Left on the table: peak value minus what was sold.
  Skipped: alerts Penny did not buy. Lesson: the newest trading lesson logged today, if any.
"""
import csv
import datetime as dt
import os
import sys
from zoneinfo import ZoneInfo

import requests

ET = ZoneInfo("America/New_York")
HOOK = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
day = os.environ.get("CARD_DATE") or dt.datetime.now(ET).date().isoformat()


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def contract(sym):
    root = "SPX" if sym.startswith("SPXW") else "SPY"
    try:
        return f"{root} {int(sym[-8:]) / 1000:g}{sym[-9]}"
    except ValueError:
        return sym


rows = [r for r in csv.DictReader(open("results/peaks.csv")) if r["date"] == day and r["source"] != "manual"]
if not rows:
    print("no contracts today, no report card")
    sys.exit(0)

alerts = {}
for r in rows:
    alerts.setdefault(r["time_et"], []).append(r)
right = sum(1 for rs in alerts.values() if any((num(x["peak_pct"]) or 0) >= 100 for x in rs))
skipped = sum(1 for rs in alerts.values() if all(x["source"].startswith("skipped") for x in rs))

bought = [r for r in rows if not r["source"].startswith("skipped") and num(r["sold"]) is not None]
pl = sum((num(r["sold"]) - num(r["entry"])) * (num(r["qty"]) or 1) * 100 for r in bought)
wins = sum(1 for r in bought if num(r["sold"]) > num(r["entry"]))
left = sum(num(r["left_on_table"]) or 0 for r in bought)
best = max(rows, key=lambda r: num(r["peak_pct"]) or -999)

lesson = ""   # the first trading lesson logged today (its short title), not process notes
try:
    for r in csv.DictReader(open("results/lessons_library.csv")):
        if r.get("date") == day and not (r.get("rule") or "").startswith(("Process", "Done")) \
                and not any(w in (r.get("setup") or "") for w in ("Discord", "Chart =")):
            lesson = (r.get("setup") or "").strip()
            break
except FileNotFoundError:
    pass

d = dt.date.fromisoformat(day)
lines = [
    f"**BELLE REPORT CARD · {d:%a %b} {d.day}**",
    f"Alerts: {len(alerts)}  |  Right (hit +100%): {right}",
    f"Penny: {len(bought)} trades  |  {wins} wins  |  {'+' if pl >= 0 else '-'}${abs(pl):,.0f}",
    f"Best: {contract(best['contract'])} +{num(best['peak_pct']) or 0:,.0f}%",
    f"Left on the table: ${left:,.0f}",
    f"Skipped: {skipped}",
]
if lesson:
    lines.append(f"Lesson: {lesson}")
text = "\n\n".join(lines)
print(text)
if HOOK:
    requests.post(HOOK, json={"content": text[:1900]}, timeout=15)
