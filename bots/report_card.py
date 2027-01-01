"""BELLE REPORT CARD (Titi, Dec 14 2026; new layout Dec 31, approved). Saved to Notion after the close, never to Discord
(Titi, Dec 31): one page a day for Penny and Pearl under "Belle Reports". bots/notion_report.py does the saving.

Runs in Nora's job right after Peaks (results/peaks.csv has every contract of the day, bought or skipped). No orders.
  MORNING = bought before 12:00 ET. EOD = bought from 14:00 ET. 12:00 to 13:59 is one Midday line.
  Won = the contract ran to +100% or more. Grades by how far it ran: +100% win, +200% A, +500% A+, +1,000% A++.
  OVERALL: best contract, left on the table, skipped alerts.
Penny's part keeps the approved layout: no profit for a session or the day. The dollars stay in results/peaks.csv and in
Harper's review. HARPER LOSS REVIEW shows percentages only. Pearl's part comes from results/pearl_trades.csv.
"""
import csv
import datetime as dt
import os
import sys
from zoneinfo import ZoneInfo

import notion_report

ET = ZoneInfo("America/New_York")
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
pearl = []
if os.path.exists("results/pearl_trades.csv"):
    pearl = [r for r in csv.DictReader(open("results/pearl_trades.csv")) if r["date"] == day]
if not rows and not pearl:
    print("no contracts today, no report card")
    sys.exit(0)

alerts = {}
for r in rows:
    alerts.setdefault(r["time_et"], []).append(r)
skipped = sum(1 for rs in alerts.values() if all(x["source"].startswith("skipped") for x in rs))

bought = sorted((r for r in rows if not r["source"].startswith("skipped") and num(r["entry"])), key=lambda r: r["time_et"])
left = sum(num(r["left_on_table"]) or 0 for r in bought)
best = max(rows, key=lambda r: num(r["peak_pct"]) or -999, default=None)
d = dt.date.fromisoformat(day)


def ran(r):
    return num(r["peak_pct"]) or 0


def grade(p):
    return "A++" if p >= 1000 else "A+" if p >= 500 else "A" if p >= 200 else "win" if p >= 100 else "no win"


def pc(v):
    return f"{v:+,.0f}%"


def trade_lines(r):
    """The contract, then what was paid, what it sold for and how far it really ran."""
    e, sold = num(r["entry"]), num(r["sold"])
    out = f"${sold:.2f} ({pc((sold / e - 1) * 100)})" if sold is not None else "not sold by the bot"
    return (f"**{contract(r['contract'])}** {ct(r['time_et'])}: {grade(ran(r))}\n"
            f"In ${e:.2f} | Sold {out} | Ran to ${num(r['peak']) or e:.2f} ({pc(ran(r))})")


def session(name, rs, every):
    if not rs:
        return f"**{name}**\n\nNo trades"
    n = lambda p: sum(ran(r) >= p for r in rs)
    out = [f"**{name}**", f"Trades: {len(rs)}\nWon (ran +100%): {n(100)}",
           f"+100%: {n(100)}\n+200%: {n(200)}\n+500%: {n(500)}\n+1,000%: {n(1000)}"]
    out += [trade_lines(r) for r in rs] if every else ["Best trade:\n" + trade_lines(max(rs, key=ran))]
    return "\n\n".join(out)


def ct(t):
    h, m = map(int, t.split(":"))
    return f"{t} ET ({(h - 1) % 24:02d}:{m:02d} CT)"


mid = [r for r in bought if "12:00" <= r["time_et"] < "14:00"]
lines = [f"**BELLE REPORT CARD · {d:%a %b} {d.day}**", session("MORNING", [r for r in bought if r["time_et"] < "12:00"], False)]
if mid:
    top = max(mid, key=ran)
    lines.append(f"**MIDDAY** {len(mid)} trades, {sum(ran(r) >= 100 for r in mid)} won, best {contract(top['contract'])} {pc(ran(top))}")
lines += [session("EOD", [r for r in bought if r["time_et"] >= "14:00"], True),
          f"**OVERALL**\n\nBest: {contract(best['contract']) + ' ' + pc(ran(best)) if best else 'none'}\nLeft on the table: ${left:,.0f}\nSkipped: {skipped}"]
card = "\n\n\n".join(lines)


# Dec 30 (Titi, approved): HARPER LOSS REVIEW, every trading day, so the losses are studied daily.
# A loser = sold under the entry. Kind by entry time: EOD from 13:30 ET, Morning before 11:30 ET, else Lunch.
# Why: "sold in the dip" when the contract later reached +100% (an exit problem), else "never worked" (an entry problem).
def kind(t):
    m = int(t[:2]) * 60 + int(t[3:5])
    return "EOD" if m >= 810 else ("Morning" if m < 690 else "Lunch")


losers = [r for r in bought if num(r["sold"]) is not None and num(r["sold"]) < num(r["entry"])]
review = ""
if losers:
    kinds = {}
    for r in losers:
        kinds[kind(r["time_et"])] = kinds.get(kind(r["time_et"]), 0) + 1
    rev = [f"**HARPER LOSS REVIEW** {d:%a %b} {d.day}",
           f"{len(losers)} losers. " + ", ".join(f"{n} {k}" for k, n in kinds.items()) + "."]
    dips = early_eod = early_am = 0
    for r in losers[:10]:
        e, sold, pk = num(r["entry"]), num(r["sold"]), num(r["peak_pct"]) or 0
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
        rev.append(f"• {ct(r['time_et'])} {contract(r['contract'])} {pct:,.0f}%: {kind(r['time_et'])}, {why}")
    fix = []
    if dips:
        fix.append(f"Exit: {dips} loser(s) later hit +100%. Test a wider stop in the first 10 minutes.")
    if early_eod:
        fix.append(f"EOD entry: {early_eod} loser(s). Check the 14:00 new low/high rule and the order block before entry.")
    if early_am:
        fix.append(f"Morning/Lunch entry: {early_am} loser(s). Test the 5m EMA stack filter.")
    rev.append("**Fix to test:** " + " ".join(fix))
    review = "\n".join(rev)


def pearl_card():
    if not pearl:
        return "No trades"
    total = sum(num(r["pl"]) or 0 for r in pearl)
    out = [f"Trades: {len(pearl)}\nWon: {sum((num(r['pl']) or 0) > 0 for r in pearl)}\nDay: {'-' if total < 0 else '+'}${abs(total):,.0f}"]
    for r in pearl:
        e, x, b, pl = (num(r[k]) or 0 for k in ("entry", "exit", "best", "pl"))
        move = (lambda v: pc((v / e - 1) * 100)) if e else (lambda v: "n/a")
        out.append(f"**{contract(r['contract'])}** {ct(r['time_in'])}, {r['qty']} contracts: {'-' if pl < 0 else '+'}${abs(pl):,.0f}\n"
                   f"In ${e:.2f} | Out ${x:.2f} ({move(x)}) | Best ${b:.2f} ({move(b)})\nSold at {r['time_out']} ET: {r['reason']}")
    return "\n\n".join(out)


print(card + "\n\n" + review)
notion_report.save(f"Belle report {day}", [("Penny (paper)", card), ("Penny loss review", review), ("Pearl (real money)", pearl_card())])
