"""ENTRY STATS (Titi, Dec 30 2026). How good Penny's entries are, week by week and month by month. No orders, no Discord.

Runs in Nora's job right after Peaks and rebuilds everything from results/peaks.csv, so a missed day fixes itself.
Two separate things, never mixed:
  ENTRIES: did the contract reach +50% / +100% after the buy? Best price from the entry to 15:59 ET, sold or not.
  RESULTS: what the trade really made: win rate, average win, average loss and net, before fees.
Penny is a PAPER account. Alerts she skipped are not counted.
SPX held to the close has no sale, so it is settled from the SPX close (data/GSPC.csv). Until that day's close
is in the file, the contract's own 15:59 price is used, and the next run replaces it.
Writes results/entry_stats.csv and results/entry_stats.md.
"""
import csv
import datetime as dt
import statistics as st
from collections import defaultdict

PEAKS, SPX = "results/peaks.csv", "data/GSPC.csv"
OUT_CSV, OUT_MD = "results/entry_stats.csv", "results/entry_stats.md"
COLS = ["period", "start", "last_day", "days", "trades", "hit_50", "hit_50_pct", "hit_100", "hit_100_pct",
        "typical_best_pct", "avg_best_pct", "wins", "losses", "flat", "win_rate_pct", "avg_win", "avg_loss", "net", "held_to_close"]


def spx_closes():
    last = {}
    with open(SPX) as fh:
        for r in csv.reader(fh):
            if r and r[0][:2] == "20":
                last[r[0][:10]] = (r[0][11:16], float(r[4]))
    newest = max(last) if last else ""
    # the newest day only counts once its last candle is in
    return {d: c for d, (t, c) in last.items() if d < newest or t >= "15:55"}


def exit_price(r, closes):
    if r["sold"]:
        return float(r["sold"])
    sym = r["contract"]
    if sym.startswith("SPXW") and r["date"] in closes:
        k = int(sym[-8:]) / 1000
        return max(0.0, closes[r["date"]] - k if sym[-9] == "C" else k - closes[r["date"]])
    return float(r["close_1559"])


def stats(name, start, rows, closes):
    n = len(rows)
    best = [float(r["peak_pct"]) for r in rows]
    pl = [(exit_price(r, closes) - float(r["entry"])) * float(r["qty"]) * 100 for r in rows]
    pl = [round(x, 2) for x in pl]
    win, loss = [x for x in pl if x > 0], [x for x in pl if x < 0]
    h50, h100 = sum(b >= 50 for b in best), sum(b >= 100 for b in best)
    return dict(zip(COLS, [name, start, max(r["date"] for r in rows), len({r["date"] for r in rows}), n,
                           h50, round(100 * h50 / n), h100, round(100 * h100 / n), round(st.median(best)), round(st.mean(best)),
                           len(win), len(loss), n - len(win) - len(loss), round(100 * len(win) / n),
                           round(st.mean(win)) if win else 0, round(st.mean(loss)) if loss else 0, round(sum(pl)),
                           sum(not r["sold"] for r in rows)]))


def money(v):
    return f"{'-' if v < 0 else '+'}${abs(v):,}"


def table(rows, label):
    out = [f"| {label} | Trades | Reached +50% | Reached +100% | Typical best | Win rate | Avg win | Avg loss | Net |",
           "|---|---|---|---|---|---|---|---|---|"]
    for s in rows:
        d = dt.date.fromisoformat(s["start"])
        when = f"{d:%b} {d.day}" if s["period"] == "week" else f"{d:%b %Y}"
        out.append(f"| {when} ({s['days']} days) | {s['trades']} | {s['hit_50_pct']}% | {s['hit_100_pct']}% | {s['typical_best_pct']:+}% | "
                   f"{s['win_rate_pct']}% | {money(s['avg_win'])} | {money(s['avg_loss'])} | {money(s['net'])} |")
    return out


def main():
    with open(PEAKS) as fh:
        rows = [r for r in csv.DictReader(fh) if r["source"] == "penny"]
    if not rows:
        print("no Penny trades yet")
        return
    closes = spx_closes()
    weeks, months = defaultdict(list), defaultdict(list)
    for r in rows:
        d = dt.date.fromisoformat(r["date"])
        weeks[f"{d - dt.timedelta(days=d.weekday())}"].append(r)
        months[r["date"][:7] + "-01"].append(r)
    wk = [stats("week", k, v, closes) for k, v in sorted(weeks.items())]
    mo = [stats("month", k, v, closes) for k, v in sorted(months.items())]
    with open(OUT_CSV, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS)
        w.writeheader()
        w.writerows(wk + mo)
    md = ["# Entry stats: Penny (paper account)", "",
          f"Through {rows[-1]['date']}. Before fees. Rebuilt after every close.", "",
          "- **Reached +50% / +100%** and **typical best** are about the ENTRY: the best price after the buy, sold or not. Nobody sells there every time.",
          "- **Win rate, average win, average loss and net** are what the trades really made.",
          "- Typical best is the middle trade. The plain average is in the CSV, but a few huge runners pull it up.",
          "- Before Dec 8, buying the same contract twice in a day counts as one trade. From Dec 8 each buy counts.",
          "- October is only 5 days, and a few of its trades are missing.", "",
          "## By week (Monday date)", ""] + table(wk[::-1], "Week of") + ["", "## By month", ""] + table(mo[::-1], "Month")
    with open(OUT_MD, "w") as fh:
        fh.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
