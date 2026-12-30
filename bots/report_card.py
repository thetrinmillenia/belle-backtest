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


# Dec 30 (Titi, approved): HARPER LOSS REVIEW, every trading day, so the losses are studied daily.
# A loser = sold under the entry. Kind by entry time: EOD from 13:30 ET, Morning before 11:30 ET, else Lunch.
# Why: "sold in the dip" when the contract later reached +100% (an exit problem), else "never worked" (an entry problem).
def ct(t):
    h, m = map(int, t.split(":"))
    return f"{t} ET ({(h - 1) % 24:02d}:{m:02d} CT)"


def kind(t):
    m = int(t[:2]) * 60 + int(t[3:5])
    return "EOD" if m >= 810 else ("Morning" if m < 690 else "Lunch")


losers = sorted((r for r in bought if num(r["sold"]) < num(r["entry"])), key=lambda r: r["time_et"])
if losers:
    lost = sum((num(r["sold"]) - num(r["entry"])) * (num(r["qty"]) or 1) * 100 for r in losers)
    kinds = {}
    for r in losers:
        kinds[kind(r["time_et"])] = kinds.get(kind(r["time_et"]), 0) + 1
    rev = [f"**HARPER LOSS REVIEW** {d:%a %b} {d.day}",
           f"{len(losers)} losers, -${abs(lost):,.0f}. " + ", ".join(f"{n} {k}" for k, n in kinds.items()) + "."]
    dips = early_eod = early_am = 0
    for r in losers[:10]:
        e, sold, pk = num(r["entry"]), num(r["sold"]), num(r["peak_pct"]) or 0
        usd = (sold - e) * (num(r["qty"]) or 1) * 100
        pct = (sold / e - 1) * 100
        if pk >= 100:
            dips += 1
            why = f"sold in the dip, it later reached +{pk:,.0f}%"
        else:
            if kind(r["time_et"]) == "EOD":
                early_eod += 1
            else:
                early_am += 1
            why = f"never worked, best +{pk:,.0f}%"
        rev.append(f"• {ct(r['time_et'])} {contract(r['contract'])} -${abs(usd):,.0f} ({pct:,.0f}%): {kind(r['time_et'])}, {why}")
    fix = []
    if dips:
        fix.append(f"Exit: {dips} loser(s) later hit +100%. Test a wider stop in the first 10 minutes.")
    if early_eod:
        fix.append(f"EOD entry: {early_eod} loser(s). Check the 14:00 new low/high rule and the order block before entry.")
    if early_am:
        fix.append(f"Morning/Lunch entry: {early_am} loser(s). Test the 5m EMA stack filter.")
    rev.append("**Fix to test:** " + " ".join(fix))
    lines.append("\n".join(rev))
text = "\n\n".join(lines)
print(text)
if HOOK:
    requests.post(HOOK, json={"content": text[:1900]}, timeout=15)
