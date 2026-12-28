"""GEX Dash levels from Alpaca data (Titi, Dec 15 2026): "use this indicator", lucymatos' GEX Dashboard on TradingView.

Same math as the indicator in its "Daily snapshot (prior close)" mode:
- spot = the prior session's close; strikes k0 +/- 12 (selected expiry, 0DTE) and +/- 4 (next expiry), step 1
- calls on strikes at or above k0, puts at or below (out of the money), priced at the prior close
- size = option volume summed over the last 10 sessions (the indicator's stand-in for open interest)
- IV solved from that price (Black-Scholes, no rates), gamma from the IV
- GEX per strike = (call gamma x size - put gamma x size) x 100 x S^2 x 0.01
- walls: C1-C3 = largest positive GEX strikes, P1-P3 = most negative; HVL = where total GEX crosses zero
  (spot moved across a grid, the crossing nearest spot)
- time to expiry measured from the prior close (16:00 ET) to the expiry close, at least 15 minutes

Usage: python bots/gex_dash.py [YYYY-MM-DD trade day] [SPY,QQQ]
Prints the levels and appends one line per symbol to results/gex_log.csv. Posts nothing.
"""
import csv
import datetime as dt
import math
import os
import sys
import time
from zoneinfo import ZoneInfo

import requests

ET = ZoneInfo("America/New_York")
DATA = "https://data.alpaca.markets"
H = {"APCA-API-KEY-ID": os.environ.get("ALPACA_KEY_ID", "").strip(), "APCA-API-SECRET-KEY": os.environ.get("ALPACA_SECRET_KEY", "").strip()}
N0, N1, OI_LEN, STEP = 12, 4, 10, 1.0
LOG = os.path.join(os.path.dirname(__file__), "..", "results", "gex_log.csv")


def ncdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def npdf(x):
    return math.exp(-0.5 * x * x) / math.sqrt(2 * math.pi)


def bs(S, K, T, sig, call):
    sq = sig * math.sqrt(T)
    d1 = (math.log(S / K) + 0.5 * sig * sig * T) / sq
    d2 = d1 - sq
    return S * ncdf(d1) - K * ncdf(d2) if call else K * ncdf(-d2) - S * ncdf(-d1)


def iv(px, S, K, T, call):
    intr = max(S - K, 0) if call else max(K - S, 0)
    if px is None or px <= intr or T <= 0:
        return None
    lo, hi = 0.01, 5.0
    for _ in range(51):
        mid = 0.5 * (lo + hi)
        if bs(S, K, T, mid, call) > px:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


def gamma(S, K, T, sig):
    sq = sig * math.sqrt(T)
    d1 = (math.log(S / K) + 0.5 * sig * sig * T) / sq
    return npdf(d1) / (S * sq)


def sessions(day, n):
    """The n trading days before `day` (oldest first), from Alpaca's calendar."""
    start = (day - dt.timedelta(days=n * 2 + 10)).isoformat()
    r = requests.get("https://paper-api.alpaca.markets/v2/calendar", headers=H, params={"start": start, "end": day.isoformat()}, timeout=15).json()
    days = [dt.date.fromisoformat(x["date"]) for x in r]
    nxt = requests.get("https://paper-api.alpaca.markets/v2/calendar", headers=H,
                       params={"start": (day + dt.timedelta(days=1)).isoformat(), "end": (day + dt.timedelta(days=8)).isoformat()}, timeout=15).json()
    return [d for d in days if d < day][-n:], day in days, dt.date.fromisoformat(nxt[0]["date"])


def stock_close(sym, d):
    b = requests.get(f"{DATA}/v2/stocks/{sym}/bars", headers=H, timeout=15,
                     params={"timeframe": "1Day", "start": d.isoformat(), "end": d.isoformat(), "feed": "iex", "adjustment": "raw"}).json().get("bars") or []
    if not b:
        b = requests.get(f"{DATA}/v2/stocks/{sym}/bars", headers=H, timeout=15,
                         params={"timeframe": "1Day", "start": d.isoformat(), "end": d.isoformat(), "feed": "sip", "adjustment": "raw"}).json().get("bars") or []
    return b[-1]["c"] if b else None


def occ(root, exp, cp, k):
    return f"{root}{exp:%y%m%d}{cp}{int(round(k * 1000)):08d}"


def opt_daily(syms, start, end):
    out = {}
    for i in range(0, len(syms), 100):
        params = {"symbols": ",".join(syms[i:i + 100]), "timeframe": "1Day", "start": start.isoformat(), "end": end.isoformat(), "limit": 10000}
        while True:
            j = requests.get(f"{DATA}/v1beta1/options/bars", headers=H, params=params, timeout=30).json()
            for s, bars in (j.get("bars") or {}).items():
                out.setdefault(s, []).extend(bars)
            if not j.get("next_page_token"):
                break
            params["page_token"] = j["next_page_token"]
    return out


AHEAD = {}


def live_spot(sym):
    return (requests.get(f"{DATA}/v2/stocks/{sym}/trades/latest", headers=H, params={"feed": "iex"}, timeout=10).json().get("trade") or {}).get("p")


def live_mids(syms):
    """Bid / ask middle right now (free indicative quotes)."""
    out = {}
    for i in range(0, len(syms), 100):
        q = requests.get(f"{DATA}/v1beta1/options/quotes/latest", headers=H, timeout=15, params={"symbols": ",".join(syms[i:i + 100]), "feed": "indicative"}).json().get("quotes") or {}
        for s, x in q.items():
            if x.get("ap") and x.get("bp") is not None:
                out[s] = (x["ap"] + x["bp"]) / 2
    return out


def levels(root, day, live=False):
    """live (Titi, Dec 17: "new targets 30m after open"): strikes around the price now, option prices now, time left from now. The size stays
    the last 10 sessions' volume (today's option volume is not on the free plan)."""
    past, _, nxt_day = sessions(day, OI_LEN)
    prev = past[-1]
    S = live_spot(root) if live else stock_close(root, prev)
    if not S:
        raise SystemExit(f"{root}: no close for {prev}")
    k0 = round(S / STEP) * STEP
    snapT = dt.datetime.now(ET) if live else dt.datetime.combine(prev, dt.time(16), ET)
    exps = [(day, N0), (nxt_day, N1)]
    syms, plan = [], []
    for exp, n in exps:
        T = max((dt.datetime.combine(exp, dt.time(16), ET) - snapT).total_seconds(), 900) / (365.0 * 86400)
        for i in range(-n, n + 1):
            k = k0 + i * STEP
            if i >= 0:
                plan.append((exp, T, k, True, occ(root, exp, "C", k)))
            if i <= 0:
                plan.append((exp, T, k, False, occ(root, exp, "P", k)))
    bars = opt_daily([p[4] for p in plan], past[0], prev)
    mids = live_mids([p[4] for p in plan]) if live else {}
    rows = []   # (exp, T, k, call, sig, size)
    ivk = {}
    for exp, T, k, call, s in plan:
        b = sorted(bars.get(s, []), key=lambda x: x["t"])
        last = [x for x in b if x["t"][:10] == prev.isoformat()]
        px = mids.get(s) if live else (last[-1]["c"] if last else None)
        size = sum(x.get("v", 0) for x in b)
        ivk[(exp, k, call)] = iv(px, S, k, T, call)
        rows.append([exp, T, k, call, None, size])
    for r in rows:   # a strike missing one side's IV borrows the other's, as the indicator does
        exp, T, k, call, _, _ = r
        r[4] = ivk.get((exp, k, call)) or ivk.get((exp, k, not call))
    used = [r for r in rows if r[4] and r[5] > 0]
    gex = {}
    for exp, T, k, call, sig, v in used:
        if exp != day and abs(k - k0) > N0:
            continue
        g = (1 if call else -1) * gamma(S, k, T, sig) * v * 100 * S * S * 0.01
        gex[k] = gex.get(k, 0.0) + g
    ks = sorted(k0 + i * STEP for i in range(-N0, N0 + 1))
    gN = [gex.get(k, 0.0) for k in ks]
    calls = [k for k, g in sorted(zip(ks, gN), key=lambda x: -x[1])[:3] if g > 0]
    puts = [k for k, g in sorted(zip(ks, gN), key=lambda x: x[1])[:3] if g < 0]
    # HVL: total GEX as spot moves across a grid
    kLo, kHi = ks[0], ks[-1]
    span = kHi - kLo
    xLo, xHi = max(kLo - 0.75 * span, 0.5 * kLo), kHi + 0.75 * span
    grid = []
    for j in range(91):
        x = xLo + (xHi - xLo) * j / 90
        g = sum((1 if call else -1) * gamma(x, k, T, sig) * v for exp, T, k, call, sig, v in used)
        grid.append((x, g * 100 * x * x * 0.01))
    flip = None
    for (x0, g0), (x1, g1) in zip(grid, grid[1:]):
        if g0 != 0 and math.copysign(1, g1) != math.copysign(1, g0):
            c = x0 + (x1 - x0) * g0 / (g0 - g1)
            if flip is None or abs(c - S) < abs(flip - S):
                flip = c
    tot = sum(gN)
    if flip:   # targets on the right side: call strikes over the price (09:30 read: over the flip, its price is last close), put strikes under the flip, strongest two, nearest first
        over = S if live else flip
        AHEAD["up"] = sorted([k for k, g in sorted(zip(ks, gN), key=lambda x: -x[1]) if g > 0 and k > over + 0.3][:2])
        AHEAD["down"] = sorted([k for k, g in sorted(zip(ks, gN), key=lambda x: x[1]) if g < 0 and flip - 6 <= k < flip - 0.3][:2], reverse=True)   # within 6 points of the flip, the next walls down
        if live:
            print("GEX by strike ($M):", {int(k): round(g / 1e6) for k, g in zip(ks, gN)})
    return {"day": day.isoformat(), "sym": root, "spot": round(S, 2), "hvl": round(flip, 2) if flip else "",
            "regime": ("positive (above HVL)" if flip and S > flip else "negative (below HVL)" if flip else ("positive" if tot > 0 else "negative")),
            "C1": calls[0] if calls else "", "C2": calls[1] if len(calls) > 1 else "", "C3": calls[2] if len(calls) > 2 else "",
            "P1": puts[0] if puts else "", "P2": puts[1] if len(puts) > 1 else "", "P3": puts[2] if len(puts) > 2 else "",
            "net_gex_m": round(tot / 1e6, 1), "contracts": len(used)}


def post_text(lv, ratio, when="09:30 ET (08:30 CT)"):
    """Dec 15 night (Titi, approved): GEX READ at 09:30 ET to #belle-reports, SPY only for now, a blank line between lines."""
    f = lambda v: f"{v:g}" if v != "" else "-"
    hvl = lv["hvl"]
    neg = "negative" in lv["regime"]
    out = [f"GEX READ {when} · GEX Dash",
           f"SPY {lv['spot']:.2f} | SPX ~{lv['spot'] * ratio:,.0f}",
           f"HVL (flip): {hvl:.2f} (SPX ~{hvl * ratio:,.0f})" if hvl != "" else "HVL (flip): none near price",
           "Regime: NEGATIVE gamma (below the flip): moves speed up" if neg else "Regime: POSITIVE gamma (above the flip): moves slow down and pin",
           f"Call walls: {f(lv['C1'])} · {f(lv['C2'])} · {f(lv['C3'])}",
           f"Put walls: {f(lv['P1'])} · {f(lv['P2'])} · {f(lv['P3'])}"]
    if hvl != "":
        up = [f(v) for v in AHEAD.get("up") or [""]]   # no wall on that side: "-", never a wall from the wrong side
        dn = [f(v) for v in AHEAD.get("down") or [""]]
        out += [f"Above {hvl:.2f}: pin and grind toward {' / '.join(up)}", f"Below {hvl:.2f}: fast moves, targets {' then '.join(dn)}"]
    return "\n\n".join(out)


def post(text):
    hook = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    if not hook:
        print("no webhook, not posted")
        return
    r = requests.post(hook, json={"content": text[:1900], "allowed_mentions": {"parse": []}}, timeout=15)
    print("discord", r.status_code)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--live":   # Dec 17 (Titi): 10:00 ET, new levels from today's price. Logged last, so alerts use them
        n0 = dt.datetime.now(ET)
        day, test = n0.date(), len(sys.argv) > 2 and sys.argv[2] == "test"
        seen = os.path.join(os.path.dirname(LOG), "gex_10am.csv")
        if not test:
            if not dt.time(9, 30) <= n0.time() <= dt.time(10, 45) or not sessions(day, 1)[1]:
                print("not its time")
                sys.exit(0)
            if os.path.exists(seen) and any(x.startswith(f"{day},SPY,") for x in open(seen)):
                print("already posted today")
                sys.exit(0)
            while dt.datetime.now(ET).time() < dt.time(10, 0):
                time.sleep(5)
        lv = levels("SPY", day, live=True)
        print(lv)
        try:
            from penny_common import spx_ratio
            ratio = spx_ratio(day)
        except Exception:
            ratio = 10.03
        txt = post_text(lv, ratio, "10:00 ET (09:00 CT)")
        print(txt)
        if test:
            sys.exit(0)
        if not (lv["C1"] or lv["P1"]):
            print("no levels, not posted")
            sys.exit(0)
        for f_ in (seen, LOG):
            new = not os.path.exists(f_)
            with open(f_, "a", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(lv.keys()))
                if new:
                    w.writeheader()
                w.writerow(lv)
        post(txt)
        sys.exit(0)
    if len(sys.argv) > 1 and sys.argv[1] == "--post":   # daily: log, wait for 09:30 ET, post SPY
        day = dt.datetime.now(ET).date()
        if dt.datetime.now(ET).time() < dt.time(8, 20):
            print("too early, the next start takes it")
            sys.exit(0)
        if os.path.exists(LOG) and any(x.startswith(f"{day},SPY,") for x in open(LOG)):
            print("already logged and posted today")
            sys.exit(0)
        if not sessions(day, 1)[1]:   # Dec 28 (Titi): no read on market holidays
            print("market closed today, not posted")
            sys.exit(0)
        lv = levels("SPY", day)
        print(lv)
        new = not os.path.exists(LOG)
        with open(LOG, "a", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(lv.keys()))
            if new:
                w.writeheader()
            w.writerow(lv)
        try:
            from penny_common import spx_ratio
            ratio = spx_ratio(day)
        except Exception:
            ratio = 10.03
        txt = post_text(lv, ratio)
        print(txt)
        if lv["contracts"] == 0:
            print("no option data, not posted")
            sys.exit(0)
        while dt.datetime.now(ET).time() < dt.time(9, 30):
            time.sleep(5)
        if dt.datetime.now(ET).time() <= dt.time(10, 30):
            post(txt)
        else:
            print("after 10:30 ET, not posted")
        sys.exit(0)

    day = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1] else dt.datetime.now(ET).date()
    roots = (sys.argv[2] if len(sys.argv) > 2 else "SPY,QQQ").split(",")
    out = []
    for root in roots:
        lv = levels(root.strip(), day)
        print(lv)
        out.append(lv)
    new = not os.path.exists(LOG)
    with open(LOG, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        if new:
            w.writeheader()
        w.writerows(out)
