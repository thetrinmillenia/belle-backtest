"""MAX'S EXIT LOG (Titi, Dec 30 2026: "yes log this so max learned"). Runs in Nora's job after the close. No orders, no Discord, no exit uses it.

1. results/exit_log.csv: every SPX morning trade (results/alert_targets.csv), what Max really made, and what each exit rule would have made.
     max_rule  Max's old fast drop rule, Dec 17 to 31 (1-minute bars, so it can differ a little from the real sale)
     irl       the fast drop sells only once a 5m SPY candle has closed through the IRL
     news      no fast drop on a red news day when VIX closed under 17 the day before
     time4h    room by the time left in the 4H candle: over 2h only the IRL or Belle's stop (5m close), then half, 30%, 20% of the best gain
     ema50     no fast drop while the 5m 50 EMA is respected since 10:00 ET
     hold2h    Max's exit from Jan 2027 (Titi, Dec 31): the IRL exit, and the day's first two SPX trades sell nothing for two hours
     hold2h_stop  the same, but a 5m close past Belle's stop can sell in the two hours
     hold      no early sale, only the +1,000% rule or 15:59
   Totals count with-trend first entries. Re-entries and against-the-trend trades leave by other rules, so they are logged but not counted.
2. results/eod_signal_log.csv: SPX 50+ points past the first 15m candle (fair price) at 15:00 ET, bought back at 15:00 and 15:30, and Belle's
   fair price signal (a sweep of the day's low or high after 15:00 ET, then a 5m close back over or under the last candle).
3. results/exit_log.md: the running totals. bots/max_brief.py prints the short version at the start of Max's SPX trades.

1 contract each, prices from Alpaca 1-minute option bars. A day whose prices are not ready is picked up on the next run."""
import csv
import datetime as dt
import json
import os
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
LOG, EOD, MD = "results/exit_log.csv", "results/eod_signal_log.csv", "results/exit_log.md"
FIRST = "2026-12-16"   # the fast drop rule is from Dec 17, the replay starts the day before
RED = {"2026-12-16", "2026-12-23", "2026-12-30"}   # red news days before this log started; later ones come from results/news_calendar.json
RULES = {"max_rule": "Max's old rule", "hold2h": "IRL + first two held 2h", "hold2h_stop": "Same, Belle's stop can sell", "irl": "Fast drop needs an IRL break", "news": "No fast drop on red news, VIX under 17",
         "time4h": "4H time left", "ema50": "50 EMA respected", "hold": "No early sale"}
COLS = ["date", "time_et", "contract", "kind", "entry", "real"] + [c for r in RULES for c in (r, r + "_out")]
ECOLS = ["date", "time_et", "signal", "side", "spx", "points_to_fair", "contract", "paid", "best", "best_time", "sell_at_100", "hold_1559", "chart_stop"]


def rows(p):
    return list(csv.DictReader(open(p))) if os.path.exists(p) else []


def save(p, cols, R):
    with open(p, "w", newline="") as fh:
        w = csv.DictWriter(fh, cols)
        w.writeheader()
        w.writerows(R)


def mm(t):
    return int(t[:2]) * 60 + int(t[3:5])


def hm(m):
    return f"{m // 60:02d}:{m % 60:02d}"


def bars(url, **p):
    import requests
    h = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
    out = defaultdict(list)
    while True:
        r = requests.get("https://data.alpaca.markets" + url, headers=h, params=p, timeout=30)
        r.raise_for_status()
        j = r.json()
        b = j.get("bars") or {}
        for s, v in (b if isinstance(b, dict) else {"": b}).items():
            for x in v:
                t = dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00")).astimezone(ET)
                x["d"], x["m"] = str(t.date()), t.hour * 60 + t.minute
                out[s].append(x)
        if not j.get("next_page_token"):
            return out
        p["page_token"] = j["next_page_token"]


def option_bars(day, syms, m0):
    d = dt.date.fromisoformat(day)
    at = [dt.datetime.combine(d, dt.time(m // 60, m % 60), ET).isoformat() for m in (m0, 960)]
    return bars("/v1beta1/options/bars", symbols=",".join(syms), timeframe="1Min", start=at[0], end=at[1], limit=10000)


def yahoo(sym, interval, rng):
    import requests
    for host in ("query1", "query2"):
        try:
            r = requests.get(f"https://{host}.finance.yahoo.com/v8/finance/chart/{sym}", params={"interval": interval, "range": rng},
                             headers={"User-Agent": "Mozilla/5.0"}, timeout=20).json()["chart"]["result"][0]
            q = r["indicators"]["quote"][0]
            out = [(dt.datetime.fromtimestamp(t, ET), *x) for t, *x in zip(r["timestamp"], q["open"], q["high"], q["low"], q["close"]) if None not in x]
            if out:
                return out
        except Exception as e:
            print("yahoo", sym, host, type(e).__name__)
    return []


# ---------- 1. the morning exits ----------
def spy_days(first):
    """SPY 5m candles by day with the 50 EMA, starting a month early so the EMA is warm."""
    t0 = dt.datetime.combine(dt.date.fromisoformat(first) - dt.timedelta(days=30), dt.time(9, 30), ET)
    t1 = dt.datetime.now(ET) - dt.timedelta(minutes=16)
    day, e = defaultdict(list), None
    for b in bars("/v2/stocks/SPY/bars", timeframe="5Min", feed="iex", start=t0.isoformat(), end=t1.isoformat(), limit=10000)[""]:
        if 570 <= b["m"] < 960:
            e = b["e"] = b["c"] if e is None else b["c"] * 2 / 51 + e * 49 / 51
            day[b["d"]].append(b)
    return day


def chart(DAY, day, m, s):
    """What the closed 5m candles show by minute m: (closed through the IRL, 50 EMA respected since 10:00, last close, ADR level reached)."""
    v = [b for b in DAY[day] if b["m"] + 5 <= m]
    if len(v) < 3:
        return False, False, None, False
    irl = None
    for i in range(len(v) - 2, 0, -1):
        a, b, c = v[i - 1], v[i], v[i + 1]
        if s == 1 and b["l"] < a["l"] and b["l"] <= c["l"]:
            irl = b["l"]
            break
        if s == -1 and b["h"] > a["h"] and b["h"] >= c["h"]:
            irl = b["h"]
            break
    c5 = v[-1]["c"]
    w = [b for b in v if b["m"] >= 600]
    ema = len(w) >= 3 and (c5 - v[-1]["e"]) * s > 0 and sum((b["c"] - b["e"]) * s < 0 for b in w) / len(w) <= 0.10
    past = [max(b["h"] for b in DAY[d]) - min(b["l"] for b in DAY[d]) for d in sorted(DAY) if d < day][-10:]
    hi, lo = max(b["h"] for b in v), min(b["l"] for b in v)
    adr = bool(past) and hi - lo >= sum(past) / len(past) and (c5 - (hi + lo) / 2) * s > 0
    return irl is not None and (c5 - irl) * s < 0, ema, c5, adr


def play(rule, DAY, day, s, e, t0, stop, B, quiet_news, first2=False):
    """(price, minute, reason) this rule sells at. A sale fills at the next minute's open."""
    ks = [m for m in sorted(B) if m > t0]
    best = lb = 0.0
    adr, adr0 = False, chart(DAY, day, t0, s)[3]
    for i, m in enumerate(ks):
        if m >= 959:
            return B[m]["o"], m, "15:59"
        px, nx = B[m]["c"], ks[min(i + 1, len(ks) - 1)]
        best = max(best, B[m]["h"])
        out = B[nx]["o"], nx
        if best >= e * 11 and (px >= e * 31 or px < e * 11 or px <= best - e):
            return *out, "+1000%"
        if m >= 950:
            lb = max(lb, B[m]["h"])
        if m - t0 < 5 or rule == "hold":
            continue
        irl, ema, c5, level = chart(DAY, day, m + 1, s)
        if first2 and rule in ("hold2h", "hold2h_stop") and m - t0 < 120:
            adr = adr or (level and not adr0)
            if rule == "hold2h_stop" and m % 5 == 4 and stop and c5 and (c5 - stop) * s <= 0:
                return *out, "chart stop"
            continue
        if rule == "time4h":
            end = 600 if m < 600 else 840 if m < 840 else 1080
            left = end - m
            if m % 5 == 4 and stop and c5 and (c5 - stop) * s <= 0:
                return *out, "chart stop"
            if left > 120:
                if m % 5 == 4 and irl:
                    return *out, "IRL"
            elif best >= e * 2 and px <= best - (best - e) * (0.5 if left > 60 else 0.3 if left > 15 else 0.2):
                return *out, "gave back"
            elif left == 1:
                o4 = next((x["o"] for x in DAY[day] if x["m"] >= end - 240), None)
                if o4 and c5 and (c5 - o4) * s < 0:
                    return *out, "4H closed against"
            continue
        adr = adr or (level and not adr0)
        hit = ((best >= e * 2.5 and px <= best - (e * 3 if best >= e * 6 else e)) or (adr and best >= e * 1.5 and px <= best - e * 0.5)
               or (lb >= e * 2 and px <= lb - (e * 3 if lb >= e * 6 else e)))
        if hit and not ((rule in ("irl", "hold2h", "hold2h_stop") and not irl) or (rule == "news" and quiet_news) or (rule == "ema50" and ema)):
            return *out, "fast drop"
    return B[ks[-1]]["c"], ks[-1], "last price"


def morning():
    have = rows(LOG)
    done = {(r["date"], r["time_et"], r["contract"]) for r in have}
    todo = [r for r in rows("results/alert_targets.csv") if r["date"] >= FIRST and r["contract"].startswith("SPXW") and r["entry"]
            and (r["date"], r["time_et"], r["contract"]) not in done]
    if not todo:
        return have
    order = defaultdict(list)   # every SPX fill of the day, any kind, by time: the first two are the held ones
    for r in rows("results/alert_targets.csv"):
        if r["contract"].startswith("SPXW") and r["entry"]:
            order[r["date"]].append((r["time_et"], r["contract"]))
    DAY = spy_days(min(r["date"] for r in todo))
    vix = {str(t.date()): c for t, _, _, _, c in yahoo("%5EVIX", "1d", "3mo")}
    red = set(RED)
    if os.path.exists("results/news_calendar.json"):
        red |= {e["date"] for e in json.load(open("results/news_calendar.json")).get("events", []) if e.get("impact") == "red"}
    with ThreadPoolExecutor(6) as ex:
        got = list(ex.map(lambda r: option_bars(r["date"], [r["contract"]], 570)[r["contract"]], todo))
    for r, b in zip(todo, got):
        B, t0, e, s = {x["m"]: x for x in b}, mm(r["time_et"]), float(r["entry"]), 1 if r["contract"][-9] == "C" else -1
        last = max((b["m"] for b in DAY[r["date"]]), default=0)
        if not [m for m in B if m > t0] or last < 770:
            print("prices not ready, next run:", r["date"], r["contract"])
            continue
        prior = [vix[d] for d in sorted(vix) if d < r["date"]]
        quiet = r["date"] in red and bool(prior) and prior[-1] < 17
        kind = "re-entry" if " RE" in r["label"] else "against trend" if r["label"].endswith("CT") else "with trend"
        end = B[max(B)]["c"]
        n = dict(date=r["date"], time_et=r["time_et"], contract=r["contract"], kind=kind, entry=r["entry"],
                 real=round(((float(r["sold"]) if r["sold"] else end) - e) * 100))
        for k in RULES:
            x, m, why = play(k, DAY, r["date"], s, e, t0, float(r["spy_stop"] or 0), B, quiet, (r["time_et"], r["contract"]) in sorted(order[r["date"]])[:2])
            n[k], n[k + "_out"] = round((x - e) * 100), f"{hm(m)} {why}"
        have.append(n)
    have.sort(key=lambda r: (r["date"], r["time_et"], r["contract"]))
    save(LOG, COLS, have)
    return have


# ---------- 2. the late day signals ----------
def signals(b):
    """[(signal, minute, side, SPX, points to fair price, stop minute)] from one day of SPX 5m candles (minute, o, h, l, c)."""
    pre, out = [x for x in b if x[0] < 900], []
    lo, hi, zl, zh, p = min(x[3] for x in pre), max(x[2] for x in pre), min(x[3] for x in b[:3]), max(x[2] for x in b[:3]), pre[-1][4]
    if zl - p >= 50 or p - zh >= 50:
        s = 1 if zl > p else -1
        for m in (900, 930):
            q = [x for x in b if x[0] + 5 <= m][-1][4]
            out.append((f"{'big drop' if s == 1 else 'big rise'}, buy {hm(m)}", m, s, q, (zl - q) if s == 1 else (q - zh), None))
    s = 1 if p < b[0][1] else -1
    for i in range(len(pre), len(b)):
        x, y, three = b[i], b[i - 1], b[i - 2:i + 1]
        ok = (min(z[3] for z in three) <= lo and x[4] > y[2] and x[4] > x[1]) if s == 1 else (max(z[2] for z in three) >= hi and x[4] < y[3] and x[4] < x[1])
        if ok and x[0] + 5 <= 955:
            st = min(z[3] for z in three) - 0.25 if s == 1 else max(z[2] for z in three) + 0.25
            sm = next((z[0] + 5 for z in b[i + 1:] if (z[3] <= st if s == 1 else z[2] >= st)), None)
            out.append(("fair price sweep", x[0] + 5, s, x[4], (zl - x[4]) if s == 1 else (x[4] - zh), sm))
            break
    return out


def late():
    have = rows(EOD)
    done, D = {r["date"] for r in have}, defaultdict(list)
    for t, o, h, l, c in yahoo("%5EGSPC", "5m", "60d"):
        if dt.time(9, 30) <= t.time() < dt.time(16, 0):
            D[str(t.date())].append((t.hour * 60 + t.minute, o, h, l, c))
    for day in sorted(D):
        if day in done or len(D[day]) < 75 or max(x[0] for x in D[day]) < 950:   # half days and unfinished days are skipped
            continue
        S = signals(D[day])
        if not S:
            have.append({"date": day, "signal": "none"})
        for sig, m0, s, spx, away, sm in S:
            cp, k0 = "C" if s == 1 else "P", round(spx / 5) * 5
            syms = [f"SPXW{dt.date.fromisoformat(day):%y%m%d}{cp}{int((k0 + s * 5 * i) * 1000):08d}" for i in range(30)]
            A = option_bars(day, syms, m0)
            if not A:
                print("late day prices not ready, next run:", day)
                have = [r for r in have if r["date"] != day]
                break
            n = dict(date=day, time_et=hm(m0), signal=sig, side="CALLS" if s == 1 else "PUTS", spx=round(spx, 2), points_to_fair=round(away, 1))
            for y in syms:
                b = {x["m"]: x for x in A.get(y, [])}
                e = next((b[m]["o"] for m in range(m0, m0 + 3) if m in b), None)
                z = [m for m in sorted(b) if m > m0]
                if not e or not z or e > 2.0:
                    continue
                if e < 0.70:
                    break
                pk = max(z, key=lambda m: b[m]["h"])
                at = lambda t: next((b[m]["o"] for m in z if m >= t), b[z[-1]]["c"])
                hold = round((at(959) - e) * 100)
                n.update(contract=y, paid=e, best=b[pk]["h"], best_time=hm(pk), hold_1559=hold, sell_at_100=round(e * 100) if b[pk]["h"] >= 2 * e else hold,
                         chart_stop=round((at(min(sm, 959)) - e) * 100) if sm else hold)
                break
            have.append(n)
    have.sort(key=lambda r: (r["date"], r.get("time_et") or ""))
    save(EOD, ECOLS, have)
    return have


# ---------- 3. the totals ----------
def board(R):
    """{rule: (total, won, total without its best day)} over with-trend first entries."""
    R, out = [r for r in R if r["kind"] == "with trend"], {}
    for k in ["real", *RULES]:
        day = defaultdict(float)
        for r in R:
            day[r["date"]] += float(r[k])
        out[k] = (sum(day.values()), sum(float(r[k]) > 0 for r in R), sum(day.values()) - max(day.values(), default=0))
    return len(R), out


def lesson():
    """Short text for Max's brief. Reads the saved log only."""
    n, b = board(rows(LOG))
    if not n:
        return "Exit log: nothing saved yet"
    return (f"Exit log ({n} SPX morning trades since {FIRST}, 1 contract; without the best day in brackets): Max really {b['real'][0]:+,.0f} | "
            + " | ".join(f"{t} {b[k][0]:+,.0f} ({b[k][2]:+,.0f})" for k, t in RULES.items()) + ". Log only, no exit reads this")


def write(M, E):
    n, b = board(M)
    L = ["# Max's exit log", "", "Log only. No order and no exit uses it. 1 contract each.", "",
         f"## SPX morning trades since {FIRST}: {n} with-trend first entries", "",
         "| Exit | Won | Total $ | Without its best day |", "|---|---|---|---|"]
    for k, t in {"real": "What Max really did", **RULES}.items():
        L.append(f"| {t} | {b[k][1]} | {b[k][0]:+,.0f} | {b[k][2]:+,.0f} |")
    if M:
        d = M[-1]["date"]
        L += ["", f"## Last day logged: {d}", "", "| Time ET | Contract | Kind | Paid | Really | " + " | ".join(RULES.values()) + " |", "|---" * (5 + len(RULES)) + "|"]
        for r in M:
            if r["date"] == d:
                L.append(f"| {r['time_et']} | {int(r['contract'][-8:]) // 1000}{r['contract'][-9]} | {r['kind']} | {r['entry']} | {float(r['real']):+.0f} | "
                         + " | ".join(f"{float(r[k]):+.0f} ({r[k + '_out']})" for k in RULES) + " |")
    G = defaultdict(list)
    for r in E:
        if r.get("paid"):
            g = r["signal"]
            G[g + (", 50+ points away" if float(r["points_to_fair"]) >= 50 else ", under 50 points away") if g == "fair price sweep" else g].append(r)
    L += ["", "## Late day signals", "", "| Signal | Trades | Reached +100% | Sell at +100% $ | Hold to 15:59 $ | Chart stop $ |", "|---|---|---|---|---|---|"]
    for g, v in sorted(G.items()):
        t = [sum(float(r[c]) for r in v) for c in ("sell_at_100", "hold_1559", "chart_stop")]
        L.append(f"| {g} | {len(v)} | {sum(float(r['best']) >= 2 * float(r['paid']) for r in v)} | " + " | ".join(f"{x:+,.0f}" for x in t) + " |")
    open(MD, "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    M, E = rows(LOG), rows(EOD)
    try:
        M = morning()
    except Exception as ex:
        print("morning exits not logged this run:", type(ex).__name__, ex)
    try:
        E = late()
    except Exception as ex:
        print("late day signals not logged this run:", type(ex).__name__, ex)
    write(M, E)
