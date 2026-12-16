"""After the -70% emergency stop (Titi, Dec 15 night): did those contracts run later?

For every replayed morning trade that the emergency stop sells, prints what happened AFTER the sale:
best price later (and when), the 15:59 price, and whether Belle's chart stop (5m SPY close) ever broke.
Prints only, no orders.
"""
import csv
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from exit_rules_bt import ET, IN, adr10, clean, opt_bars, run, spy_bars, t_et  # noqa: E402

cache = {}
rows = ["| Date | Time | Contract | Entry | Stopped | Best after (time) | At 15:59 | Chart stop broke? |", "|---|---|---|---|---|---|---|---|"]
for tr in csv.DictReader(open(IN)):
    day = dt.date.fromisoformat(tr["date"])
    if day not in cache:
        t0, t1 = dt.datetime.combine(day, dt.time(9, 30), ET), dt.datetime.combine(day, dt.time(16, 0), ET)
        cache[day] = (spy_bars(t0, t1, "1Min"), spy_bars(t0, t1, "5Min"), adr10(day))
    s1, b5, adr = cache[day]
    ob = opt_bars(tr["contract"], day)
    px, t, why = run(tr, ob, s1, b5, adr)
    if why != "-70% emergency":
        continue
    e = float(tr["entry"])
    after = [b for b in ob if t_et(b["t"]) > t and t_et(b["t"]).time() <= dt.time(15, 59)]
    best = max(after, key=lambda b: clean(b)[1]) if after else None
    close = after[-1]["c"] if after else px
    calls = tr["side"] == "CALLS"
    stop = float(tr["stop_spy"]) if tr["stop_spy"] else None
    broke = next((b for b in b5 if b["T"] >= t and stop and ((calls and b["c"] < stop) or (not calls and b["c"] > stop))), None)
    bh = clean(best)[1] if best else px
    rows.append(f"| {tr['date']} | {tr['time_et']} | {tr['contract']} | {e:.2f} | {t:%H:%M} at -70% | "
                f"{bh:.2f} = {100 * (bh / e - 1):+.0f}% ({t_et(best['t']):%H:%M}) | {close:.2f} = {100 * (close / e - 1):+.0f}% | "
                + (f"yes, {broke['T']:%H:%M}" if broke else "no") + " |")
    print(rows[-1], flush=True)
print("\n".join(rows))
