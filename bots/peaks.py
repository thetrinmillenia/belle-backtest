"""PEAKS, Raven's peak tracker (Titi, Dec 8 2026). How far every contract ran, not just what Penny sold it for. No orders, no Discord.

Runs in Nora's job after the close (1-minute option bars are free once the day is done; live bars need OPRA).
For every contract of the day:
  * every buy on the Alpaca account (Penny's, and any manual buy), with what it sold for and who sold it (penny, sage, manual)
  * every Belle alert Penny skipped (results/shadow_signals.csv)
it replays the 1-minute bars from the entry to 15:59 ET and saves:
  the highest price after the entry and its time, the lowest price before that high (how far it dipped first),
  the 15:59 price, and how much was left on the table.
Writes results/peaks.csv (one row per contract, the day is rewritten on a rerun),
results/charts/peaks-YYYY-MM-DD.png (one line per contract, a dot at its high, an X where it was sold)
and results/peaks_summary.md (by entry number: how many reached +100% and +200%).

PEAK_DATE = YYYY-MM-DD (default today, after 16:00 ET), or "backfill" for every day in the win and loss
libraries plus every day on the Alpaca account. Days from the old (wiped) account come from the libraries.
"""
import csv
import datetime as dt
import os
import re
import sys
from collections import defaultdict
from zoneinfo import ZoneInfo

import requests

ET = ZoneInfo("America/New_York")
DATA = "https://data.alpaca.markets"
TRADE = os.environ.get("ALPACA_TRADE_URL", "https://paper-api.alpaca.markets").strip()
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
OUT = "results/peaks.csv"
SUMMARY = "results/peaks_summary.md"
CHARTS = "results/charts"
COLS = ["date", "time_et", "source", "who_sold", "side", "contract", "qty", "entry", "sold", "sold_time_et", "sold_pct",
        "peak", "peak_pct", "peak_time_et", "dip_before_peak", "dip_pct", "close_1559", "close_pct", "left_on_table", "entry_no"]


def now():
    return dt.datetime.now(ET)


def bt(b):
    return dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(ET)


def clean(b):
    """ignore bad prints: a low under half the bar body or a high over twice it (same rule as Raven)"""
    lo_b, hi_b = min(b["o"], b["c"]), max(b["o"], b["c"])
    lo = b["l"] if b["l"] >= lo_b * 0.5 else lo_b
    hi = b["h"] if b["h"] <= hi_b * 2 else hi_b
    return lo, hi


def get_bars(syms, t0, t1):
    out = {}
    syms = sorted(set(syms))
    for i in range(0, len(syms), 50):
        token = None
        while True:
            p = {"symbols": ",".join(syms[i:i + 50]), "timeframe": "1Min", "start": t0.isoformat(), "end": t1.isoformat(), "limit": 10000}
            if token:
                p["page_token"] = token
            r = requests.get(f"{DATA}/v1beta1/options/bars", headers=H, timeout=30, params=p)
            j = r.json()
            if r.status_code != 200:
                print("bars error", r.status_code, str(j)[:200])
                break
            for s, b in (j.get("bars") or {}).items():
                out.setdefault(s, []).extend(b)
            token = j.get("next_page_token")
            if not token:
                break
    return out


def occ(ticker, day, cp, strike):
    root = "SPXW" if ticker.upper().startswith("SPX") else "SPY"
    return f"{root}{day:%y%m%d}{cp}{int(round(strike * 1000)):08d}"


# ---------- where the contracts come from ----------
def from_alpaca(day):
    """buys on the account that day, each matched to the sells that closed it"""
    t0 = dt.datetime.combine(day, dt.time(4, 0), ET)
    t1 = dt.datetime.combine(day, dt.time(20, 0), ET)
    r = requests.get(f"{TRADE}/v2/orders", headers=H, timeout=30, params={
        "status": "closed", "after": t0.isoformat(), "until": t1.isoformat(), "direction": "asc", "limit": 500, "nested": "false"})
    od = r.json() if r.status_code == 200 else []
    fills = [o for o in od if isinstance(o, dict) and float(o.get("filled_qty") or 0) > 0 and o.get("asset_class") == "us_option"]
    sells = defaultdict(list)
    for o in fills:
        if o["side"] == "sell":
            cid = str(o.get("client_order_id") or "")
            # Alpaca's source field does not tell a hand sale apart (Penny's and Sage's own orders also come back empty)
            who = "sage" if cid.startswith("sage") else ("penny stop" if cid.startswith("penny-stop") or o.get("type") == "stop" else "penny")
            sells[o["symbol"]].append([dt.datetime.fromisoformat(o["filled_at"].replace("Z", "+00:00")).astimezone(ET),
                                       float(o["filled_qty"]), float(o["filled_avg_price"]), who])
    out = []
    for o in fills:
        if o["side"] != "buy":
            continue
        cid = str(o.get("client_order_id") or "")
        tin = dt.datetime.fromisoformat(o["filled_at"].replace("Z", "+00:00")).astimezone(ET)
        qty, need, cash, last, who = float(o["filled_qty"]), float(o["filled_qty"]), 0.0, None, ""
        for s in sells[o["symbol"]]:
            if need <= 0:
                break
            if s[0] < tin or s[1] <= 0:
                continue
            take = min(need, s[1])
            cash += take * s[2]
            s[1] -= take
            need -= take
            last, who = s[0], s[3]
        out.append(dict(time=tin, source="penny" if cid.startswith("penny-") else "other", sym=o["symbol"], qty=qty,
                        entry=float(o["filled_avg_price"]), sold=round(cash / (qty - need), 2) if qty > need else None,
                        sold_time=last, who=who if qty > need else "held to close"))
    return out


def from_library(day):
    """days from the old account: the win and loss libraries keep contract, entry time, entry and exit price"""
    out = []
    for f in ("results/win_library.csv", "results/loss_library.csv"):
        if not os.path.exists(f):
            continue
        with open(f) as fh:
            for r in csv.DictReader(fh):
                if r.get("Date") != f"{day}" or r.get("Who") != "Penny":
                    continue
                m = re.search(r"(SPX|SPY) (\d+(?:\.\d+)?)([CP]) x(\d+), first entry (\d\d):(\d\d) ET, ([\d.]+) to ([\d.]+)", r.get("Note", ""))
                if not m:
                    continue
                out.append(dict(time=dt.datetime.combine(day, dt.time(int(m[5]), int(m[6])), ET), source="penny",
                                sym=occ(m[1], day, m[3], float(m[2])), qty=float(m[4]), entry=float(m[7]), sold=float(m[8]),
                                sold_time=None, who="penny"))
    return out


def from_shadow(day):
    out = []
    if not os.path.exists("results/shadow_signals.csv"):
        return out
    with open("results/shadow_signals.csv") as fh:
        for r in csv.DictReader(fh):
            if r["date"] != f"{day}" or not r.get("entry"):
                continue
            hh, mm = map(int, r["time_et"].split(":"))
            out.append(dict(time=dt.datetime.combine(day, dt.time(hh, mm), ET), source="skipped: " + r.get("reason", ""),
                            sym=r["contract"], qty=0, entry=float(r["entry"]), sold=None, sold_time=None, who="not bought"))
    return out


# ---------- replay ----------
def score(day, items):
    if not items:
        return []
    t0 = dt.datetime.combine(day, dt.time(9, 30), ET)
    t1 = dt.datetime.combine(day, dt.time(16, 0), ET)
    bars = get_bars([x["sym"] for x in items], t0, t1)
    rows = []
    bought = sorted({(x["time"].replace(second=0, microsecond=0)) for x in items if x["qty"]})
    for x in sorted(items, key=lambda z: z["time"]):
        start = x["time"].replace(second=0, microsecond=0) + dt.timedelta(minutes=1)   # the bars after the entry minute
        b = [y for y in bars.get(x["sym"], []) if start <= bt(y) < t1]
        e = x["entry"]
        if not b or e <= 0:
            print("no bars", day, x["sym"])
            continue
        hs = [clean(y) for y in b]
        i = max(range(len(b)), key=lambda k: hs[k][1])
        peak = round(hs[i][1], 2)
        dip = round(min([e] + [hs[k][0] for k in range(i + 1)]), 2)
        close = round(b[-1]["c"], 2)
        pc = lambda p: round(100 * (p - e) / e) if p is not None else ""
        no = ""
        if x["qty"]:   # SPX and SPY bought within 5 minutes count as one entry
            m = x["time"].replace(second=0, microsecond=0)
            no = len([t for k, t in enumerate(bought) if t <= m and (k == 0 or (t - bought[k - 1]).seconds >= 300)])
        rows.append([f"{day}", f"{x['time']:%H:%M}", x["source"], x["who"], "CALLS" if x["sym"][-9] == "C" else "PUTS",
                     x["sym"], int(x["qty"]), e, x["sold"] if x["sold"] is not None else "",
                     f"{x['sold_time']:%H:%M}" if x["sold_time"] else "", pc(x["sold"]),
                     peak, pc(peak), f"{bt(b[i]):%H:%M}", dip, pc(dip), close, pc(close),
                     round((peak - x["sold"]) * 100 * x["qty"]) if x["sold"] is not None and x["qty"] else "", no])
        x["bars"], x["row"] = b, rows[-1]
    return rows


def chart(day, items):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed, no chart")
        return
    items = [x for x in items if x.get("bars")]
    if not items:
        return
    os.makedirs(CHARTS, exist_ok=True)
    fig, axes = plt.subplots(2, 1, figsize=(13, 9), sharex=True)
    for ax, root in zip(axes, ("SPXW", "SPY")):
        for x in [z for z in items if z["sym"].startswith(root)]:
            e = x["entry"]
            ts = [bt(y) for y in x["bars"]]
            ys = [100 * (y["c"] - e) / e for y in x["bars"]]
            r = x["row"]
            lbl = f"{r[1]} {x['sym'][len(root) + 6:len(root) + 7]}{int(x['sym'][-8:]) / 1000:g} {'(skipped)' if not x['qty'] else ''}"
            ln, = ax.plot([x["time"]] + ts, [0] + ys, lw=1.2, ls="--" if not x["qty"] else "-", label=lbl)
            pt = dt.datetime.combine(day, dt.time(*map(int, r[13].split(":"))), ET)
            ax.scatter([pt], [r[12]], color=ln.get_color(), s=40, zorder=3)
            ax.annotate(f"{r[12]}%", (pt, r[12]), fontsize=7, xytext=(3, 3), textcoords="offset points")
            if x["sold_time"] and x["sold"] is not None:
                ax.scatter([x["sold_time"]], [100 * (x["sold"] - e) / e], color=ln.get_color(), marker="x", s=60, zorder=3)
        ax.axhline(0, color="grey", lw=0.6)
        for lvl in (100, 200):
            ax.axhline(lvl, color="green", lw=0.4, ls=":")
        ax.set_title(f"{'SPX' if root == 'SPXW' else 'SPY'} contracts {day}: % from entry (dot = high, X = sold)")
        ax.set_ylabel("% from entry")
        ax.legend(fontsize=7, ncol=3, loc="upper left")
    import matplotlib.dates as md
    axes[1].xaxis.set_major_formatter(md.DateFormatter("%H:%M", tz=ET))
    axes[1].set_xlabel("ET")
    fig.tight_layout()
    fig.savefig(f"{CHARTS}/peaks-{day}.png", dpi=110)
    plt.close(fig)
    print("chart", f"{CHARTS}/peaks-{day}.png")


def summary():
    if not os.path.exists(OUT):
        return
    with open(OUT) as fh:
        rows = [r for r in csv.DictReader(fh) if r["entry_no"]]
    lines = ["# Peaks: how far Penny's contracts ran (bought contracts only)", "",
             "Reached = the highest price between the entry and 15:59 ET, sold or not.", ""]
    for name, lo, hi in (("Morning (before 12:00 ET)", "00:00", "12:00"), ("EOD (from 13:30 ET)", "13:30", "16:00")):
        part = [r for r in rows if lo <= r["time_et"] < hi]
        days = sorted({r["date"] for r in part})
        lines += [f"## {name}: {len(days)} days", "", "| Entry # | Contracts | Reached +100% | Reached +200% | Sold at +100% or more |", "|---|---|---|---|---|"]
        by = defaultdict(list)
        for r in part:
            by[r["date"]].append(r)
        ranked = defaultdict(list)
        firsts = []
        for d, rs in by.items():
            times = []
            for t in sorted({r["time_et"] for r in rs}):
                m = int(t[:2]) * 60 + int(t[3:])
                if not times or m - times[-1] >= 5:
                    times.append(m)
            def num(t):
                m = int(t[:2]) * 60 + int(t[3:])
                return len([x for x in times if x <= m])
            hit = None
            for r in sorted(rs, key=lambda z: z["time_et"]):
                n = num(r["time_et"])
                ranked[min(n, 5)].append(r)
                if hit is None and float(r["peak_pct"] or 0) >= 200:
                    hit = n
            firsts.append(hit)
        for n in sorted(ranked):
            v = ranked[n]
            lines.append(f"| {n if n < 5 else '5+'} | {len(v)} | {sum(float(r['peak_pct'] or 0) >= 100 for r in v)} | "
                         f"{sum(float(r['peak_pct'] or 0) >= 200 for r in v)} | {sum(float(r['sold_pct'] or -999) >= 100 for r in v)} |")
        got = [h for h in firsts if h]
        lines += ["", f"Days with a contract that reached +200%: {len(got)} of {len(firsts)}.",
                  "Entry number of the first +200% contract: " + (", ".join(f"#{n}: {got.count(n)} days" for n in sorted(set(got))) or "none"), ""]
    with open(SUMMARY, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))


def run(day):
    items = from_alpaca(day)
    if not items:
        items = from_library(day)
    items += from_shadow(day)
    rows = score(day, items)
    keep = []
    if os.path.exists(OUT):
        with open(OUT) as fh:
            keep = [r for r in csv.reader(fh)][1:]
    keep = [r for r in keep if r and r[0] != f"{day}"] + [[str(c) for c in r] for r in rows]
    keep.sort(key=lambda r: (r[0], r[1]))
    with open(OUT, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(COLS)
        w.writerows(keep)
    chart(day, items)
    print(day, len(rows), "contracts scored")


if __name__ == "__main__":
    os.makedirs("results", exist_ok=True)
    want = os.environ.get("PEAK_DATE", "").strip()
    if want == "backfill":
        days = set()
        for f in ("results/win_library.csv", "results/loss_library.csv"):
            if os.path.exists(f):
                with open(f) as fh:
                    days |= {r["Date"] for r in csv.DictReader(fh) if r.get("Who") == "Penny"}
        d = dt.date(2026, 12, 8)
        while d <= now().date():
            if d.weekday() < 5:
                days.add(f"{d}")
            d += dt.timedelta(days=1)
        todo = sorted(dt.date.fromisoformat(x) for x in days if x)
        if now().hour < 16 and todo and todo[-1] == now().date():
            todo = todo[:-1]
    elif want:
        todo = [dt.date.fromisoformat(want)]
    else:
        if now().hour < 16:
            print("before 16:00 ET, the day is not done yet")
            sys.exit(0)
        todo = [now().date()]
    for day in todo:
        try:
            run(day)
        except Exception as e:   # one bad day never stops the rest
            print("error", day, str(e)[:200])
    summary()
