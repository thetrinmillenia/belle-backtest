"""EXIT RULES TEST (Titi, Dec 15 2026). Replays Penny's real trades under the exit rules Titi set on Dec 15.
No orders, no Discord. Reads results/exit_rules_inputs.csv, writes results/exit_rules_bt.md.

WITH the trend (puts on a bearish D/4H/1H day, calls on a bullish one), first one wins:
  * Belle's chart stop (SPY) touched -> sell
  * ADR level reached (puts: today's high - ADR, calls: today's low + ADR, on SPY) -> sell
  * +100% or more and no new high for 10 minutes -> sell (stall)
  * past +200%: sell on a 20% drop from the best
  * otherwise held to 15:59
AGAINST the trend, first one wins:
  * a 5m close back through the IRL (most recent 5m swing low for calls / swing high for puts before the entry) -> sell at the next open
  * step table on the contract: +10% stop to breakeven, +20% stop +10%, +30% stop +20%, +40% stop +30%, +50% sell
  * ADR level, chart stop
Fills use the 1-minute option bar at that minute (close, or the stop price for stops). 1m option bars are free once the day is over.
"""
import csv
import datetime as dt
import os
from zoneinfo import ZoneInfo

import requests

ET = ZoneInfo("America/New_York")
DATA = "https://data.alpaca.markets"
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
EMERG = float(os.environ.get("EMERG", "0.30"))   # 0 = no emergency stop
IN, OUT = "results/exit_rules_inputs.csv", "results/exit_rules_bt.md"


def t_et(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(ET)


def clean(b):
    lo_b, hi_b = min(b["o"], b["c"]), max(b["o"], b["c"])
    return (b["l"] if b["l"] >= lo_b * 0.5 else lo_b), (b["h"] if b["h"] <= hi_b * 2 else hi_b)


def opt_bars(sym, day):
    t0, t1 = dt.datetime.combine(day, dt.time(9, 30), ET), dt.datetime.combine(day, dt.time(16, 0), ET)
    out, tok = [], None
    while True:
        p = {"symbols": sym, "timeframe": "1Min", "start": t0.isoformat(), "end": t1.isoformat(), "limit": 10000}
        if tok:
            p["page_token"] = tok
        j = requests.get(f"{DATA}/v1beta1/options/bars", headers=H, timeout=30, params=p).json()
        out += (j.get("bars") or {}).get(sym, [])
        tok = j.get("next_page_token")
        if not tok:
            return out


def spy_bars(start, end, tf):
    out, tok = [], None
    while True:
        p = {"timeframe": tf, "feed": "iex", "start": start.isoformat(), "end": end.isoformat(), "limit": 10000}
        if tok:
            p["page_token"] = tok
        j = requests.get(f"{DATA}/v2/stocks/SPY/bars", headers=H, timeout=30, params=p).json()
        out += j.get("bars") or []
        tok = j.get("next_page_token")
        if not tok:
            return [dict(b, T=t_et(b["t"])) for b in out]


def rth(b):
    return dt.time(9, 30) <= b["T"].time() < dt.time(16, 0)


def adr10(day):
    bars = [b for b in spy_bars(dt.datetime.combine(day - dt.timedelta(days=21), dt.time(9, 30), ET),
                                dt.datetime.combine(day, dt.time(9, 0), ET), "5Min") if rth(b)]
    rng = {}
    for b in bars:
        d = b["T"].date()
        h, l = rng.get(d, (b["h"], b["l"]))
        rng[d] = (max(h, b["h"]), min(l, b["l"]))
    last = [h - l for d, (h, l) in sorted(rng.items())][-10:]
    return sum(last) / len(last)


def irl(b5, entry_t, calls):
    """most recent 5m swing low (calls) / swing high (puts) that closed before the entry"""
    done = [b for b in b5 if b["T"] + dt.timedelta(minutes=5) <= entry_t]
    for i in range(len(done) - 2, 0, -1):
        if calls and done[i]["l"] < done[i - 1]["l"] and done[i]["l"] <= done[i + 1]["l"]:
            return done[i]["l"]
        if not calls and done[i]["h"] > done[i - 1]["h"] and done[i]["h"] >= done[i + 1]["h"]:
            return done[i]["h"]
    return None


def run(tr, ob, s1, b5, adr):
    """Dec 15 night (Titi): the live rules as built. EOD (13:30+): no stop, held to 15:59. Morning: chart stop on a 5m
    close past Belle's stop, -70% emergency stop. With the trend: ADR level sells (only if the day had not used its ADR),
    +100% that stalls 10 min sells, past +200% the stop locks +100% and the stall rule is off. Against: step table + IRL."""
    calls = tr["side"] == "CALLS"
    with_trend = (tr["trend"] == "bull") == calls
    e = float(tr["entry"])
    stop = float(tr["stop_spy"]) if tr["stop_spy"] else None
    te = dt.datetime.combine(dt.date.fromisoformat(tr["date"]), dt.time.fromisoformat(tr["time_et"]), ET)
    eod = te.time() >= dt.time(13, 30)
    spy = {b["T"].replace(second=0): b for b in s1}
    hi = max([b["h"] for b in s1 if rth(b) and b["T"] < te] or [0])
    lo = min([b["l"] for b in s1 if rth(b) and b["T"] < te] or [1e9])
    level = irl(b5, te, calls)
    adr_on = (hi - lo) < adr
    best, best_t, lock, irl_exit_at = e, te, None, None
    for b in ob:
        t = t_et(b["t"])
        if t < te:
            continue
        l, h = clean(b)
        if t.time() >= dt.time(15, 59):
            return b["c"], t, "15:59 close"
        if eod:
            continue
        s = spy.get(t.replace(second=0))
        if EMERG and l <= EMERG * e:
            return 0.30 * e, t, "-70% emergency"
        if s:
            hi, lo = max(hi, s["h"]), min(lo, s["l"])
            if stop and t.minute % 5 == 4:
                b5now = next((x for x in b5 if x["T"] <= t < x["T"] + dt.timedelta(minutes=5)), None)
                if b5now and ((calls and b5now["c"] < stop) or (not calls and b5now["c"] > stop)):
                    return b["c"], t, "chart stop (5m close)"
            tgt = lo + adr if calls else hi - adr
            if adr_on and with_trend and ((calls and s["h"] >= tgt) or (not calls and s["l"] <= tgt)):
                return b["c"], t, "ADR level"
        if irl_exit_at and t >= irl_exit_at:
            return b["o"], t, "IRL close"
        if h > best:
            best, best_t = h, t
        if with_trend:
            if best >= 3 * e:
                if l <= 2 * e:
                    return 2 * e, t, "+100% lock after +200%"
            elif best >= 2 * e and t - best_t >= dt.timedelta(minutes=10):
                return b["c"], t, "+100% stall"
        else:
            if h >= 1.5 * e:
                return 1.5 * e, t, "+50% step"
            for step, keep in ((1.4, 1.3), (1.3, 1.2), (1.2, 1.1), (1.1, 1.0)):
                if best >= step * e:
                    lock = max(lock or 0, keep * e)
                    break
            if lock and l <= lock:
                return lock, t, "step stop"
            if level is not None and t.minute % 5 == 4:
                b5now = next((x for x in b5 if x["T"] <= t < x["T"] + dt.timedelta(minutes=5)), None)
                if b5now and ((calls and b5now["c"] < level) or (not calls and b5now["c"] > level)):
                    irl_exit_at = b5now["T"] + dt.timedelta(minutes=5)
    return (ob[-1]["c"] if ob else e), te, "no data"


def main():
    trades = list(csv.DictReader(open(IN)))
    lines = ["# Exit rules test (Dec 15 rules)", "",
             "| Date | Time | Contract | Side | Trend | Entry | Actual | New rules | Exit | Why | Held to 15:59 |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    cache, tot_a, tot_n, tot_h = {}, 0.0, 0.0, 0.0
    for tr in trades:
        day = dt.date.fromisoformat(tr["date"])
        if day not in cache:
            t0, t1 = dt.datetime.combine(day, dt.time(9, 30), ET), dt.datetime.combine(day, dt.time(16, 0), ET)
            cache[day] = (spy_bars(t0, t1, "1Min"), spy_bars(t0, t1, "5Min"), adr10(day))
        s1, b5, adr = cache[day]
        ob = opt_bars(tr["contract"], day)
        e, q = float(tr["entry"]), int(tr["qty"])
        px, t, why = run(tr, ob, s1, b5, adr)
        close = next((x["c"] for x in reversed(ob) if t_et(x["t"]).time() <= dt.time(15, 59)), e)
        pct, hold = 100 * (px - e) / e, 100 * (close - e) / e
        a = float(tr["actual_pct"]) if tr["actual_pct"] else 0.0
        tot_a += a * e * q
        tot_n += pct * e * q
        tot_h += hold * e * q
        wt = "with" if (tr["trend"] == "bull") == (tr["side"] == "CALLS") else "against"
        lines.append(f"| {tr['date']} | {tr['time_et']} | {tr['contract']} | {tr['side']} | {wt} | {e:.2f} | {a:+.0f}% | "
                     f"**{pct:+.0f}%** | {t:%H:%M} | {why} | {hold:+.0f}% |")
        print(lines[-1], flush=True)
    lines += ["", f"ADR (SPY, 10 day): {adr:.2f}", "",
              f"Dollar P/L over all trades: actual ${tot_a:,.0f} | new rules ${tot_n:,.0f} | held to 15:59 ${tot_h:,.0f}"]
    open(OUT, "w").write("\n".join(lines) + "\n")
    print(lines[-1])


if __name__ == "__main__":
    main()
