"""MAX'S SCORE (Titi, Dec 15 2026): "count all the trades that were in profit over 500% and what percentage we took so Max can learn".
Reads results/peaks.csv (every contract bought, its best price and what it was sold for). Writes results/max_report.md and
gives Harper her daily lines. Read only, no orders, no Discord."""
import csv

BIG = 500


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def rows():
    out = []
    with open("results/peaks.csv") as fh:
        for r in csv.DictReader(fh):
            e, s, q, p = num(r["entry"]), num(r["sold"]), num(r["qty"]), num(r["peak"])
            if r["source"] == "manual" or r["source"].startswith("skipped") or None in (e, s, q, p) or not e:
                continue
            k = f"{'SPX' if r['contract'].startswith('SPXW') else 'SPY'} {int(r['contract'][-8:]) / 1000:g}{r['contract'][-9]}"
            out.append({"date": r["date"], "t": r["time_et"], "k": k, "best": (p / e - 1) * 100, "took": (s / e - 1) * 100,
                        "had": (p - e) * q * 100, "got": (s - e) * q * 100, "eod": r["time_et"] >= "13:30"})
    return out


def line(g):
    had, got = sum(x["had"] for x in g), sum(x["got"] for x in g)
    return f"{len(g)} | {sum(x['best'] for x in g) / len(g):+,.0f}% | {sum(x['took'] for x in g) / len(g):+,.0f}% | {got / had * 100:.0f}%"


def report(day):
    """Writes the report and returns Harper's lines."""
    a = [x for x in rows() if x["best"] >= BIG]
    t = [x for x in a if x["date"] == str(day)]
    M = ["# 🎯 Max's score: the big runners", "", f"Every contract that reached +{BIG}% or more, and how much of it was taken.", "",
         "| Trades | Runners | Average best | Average taken | Share of the move taken |", "|---|---|---|---|---|"]
    for n, g in (("All", a), ("Morning", [x for x in a if not x["eod"]]), ("EOD (from 13:30)", [x for x in a if x["eod"]])):
        if g:
            M.append(f"| {n} | {line(g)} |")
    M += ["", "| Day | In (ET) | Contract | Best | Taken |", "|---|---|---|---|---|"]
    M += [f"| {x['date']} | {x['t']} | {x['k']} | {x['best']:+,.0f}% | {x['took']:+,.0f}% |" for x in sorted(a, key=lambda x: (x["date"], x["t"]), reverse=True)]
    with open("results/max_report.md", "w") as f:
        f.write("\n".join(M) + "\n")
    L = [f"## Max's score: runners over +{BIG}%", ""]
    L += [f"- {x['t']} ET {x['k']}: best {x['best']:+,.0f}%, taken {x['took']:+,.0f}%" for x in t] or ["None today."]
    if a:
        L += ["", f"So far: {len(a)} runners, {sum(x['got'] for x in a) / sum(x['had'] for x in a) * 100:.0f}% of the move taken."]
    return L + [""]


if __name__ == "__main__":
    import datetime as dt
    print("\n".join(report(dt.date.today())))
