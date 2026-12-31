"""ES and NQ candles that always load (Titi, Dec 31 2026: "why is yahoo data not loading again").

Cause, found in the run logs and with a probe on GitHub: since Dec 30 about noon ET Yahoo answers "OK" with ZERO candles when a
futures chart (ES=F, NQ=F, every contract month) is asked for with 5 days or less. SPX, SPY and VIX still load. The same candles do
come back when 7 days or more are asked for. So every bot asks for more days here and keeps only the days it needs.

chart(sym, interval, rng): the same answer shape as Yahoo's own ["chart"]["result"][0], cut to the range that was asked for.
Order: both Yahoo servers, a longer range, then the micro contract (MES / MNQ, same price). Raises ValueError when all fail.
Yahoo's futures candles run 10 to 20 minutes late. That was always so.
"""
import datetime as dt
import time

import requests

LONG = {"1m": ("7d", "8d"), "2m": ("1mo", "60d"), "5m": ("10d", "1mo", "60d"), "15m": ("1mo", "60d"), "30m": ("1mo", "60d"),
        "1h": ("1mo", "3mo"), "60m": ("1mo", "3mo"), "1d": ("1mo", "3mo")}
DAYS = {"1d": 2, "2d": 4, "5d": 8, "7d": 11, "10d": 15}   # calendar days kept for the short ranges (a weekend fits in)
MICRO = {"ES": "MES=F", "NQ": "MNQ=F"}


def _raw(host, sym, interval, rng):
    r = requests.get(f"https://{host}.finance.yahoo.com/v8/finance/chart/{sym.replace('=', '%3D').replace('^', '%5E')}", timeout=15,
                     params={"interval": interval, "range": rng, "includePrePost": "true"}, headers={"User-Agent": "Mozilla/5.0"})
    x = r.json()["chart"]["result"][0]
    if not x.get("timestamp"):
        raise ValueError("no candles")
    return x


def cut(x, rng):
    """Keep the last days of a longer answer."""
    n = DAYS.get(rng)
    if not n:
        return x
    first = x["timestamp"][-1] - n * 86400
    i = next(k for k, t in enumerate(x["timestamp"]) if t >= first)
    q = x["indicators"]["quote"][0]
    return dict(x, timestamp=x["timestamp"][i:], indicators={"quote": [{k: v[i:] for k, v in q.items() if v}]})


def chart(sym, interval, rng):
    sym = sym.replace("%3D", "=").replace("%5E", "^")
    fut = sym.endswith("=F") or sym.endswith(".CME")
    # a short range is what fails for futures, so it is not asked for there at all
    ranges = [r for r in LONG.get(interval, ("1mo",))] if fut else [rng]
    if rng not in DAYS and rng not in ranges:
        ranges = [rng] + ranges
    elif rng in ranges:   # asked for a long range already: start there
        ranges = ranges[ranges.index(rng):]
    syms = [sym] + ([MICRO[sym[:2]]] if fut and sym[:2] in MICRO else [])
    why = ""
    for s in syms:
        for r in ranges:
            for host in ("query1", "query2"):
                try:
                    return cut(_raw(host, s, interval, r), rng)
                except Exception as e:
                    why = f"{type(e).__name__} {str(e)[:60]}"
                    print("yahoo", s, interval, r, host, why)
                    time.sleep(0.5)
    raise ValueError(f"Yahoo sent nothing for {sym} ({why})")


def candles(sym, interval, rng):
    """[(start time in New York, open, high, low, close)], oldest first, empty candles left out."""
    from zoneinfo import ZoneInfo
    x = chart(sym, interval, rng)
    q = x["indicators"]["quote"][0]
    return [(dt.datetime.fromtimestamp(t, ZoneInfo("America/New_York")), o, h, lo, c)
            for t, o, h, lo, c in zip(x["timestamp"], q["open"], q["high"], q["low"], q["close"]) if None not in (o, h, lo, c)]
