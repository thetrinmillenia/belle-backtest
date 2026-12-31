"""BELLE'S LOCKED TARGETS, TP1 to TP5 (Titi, Dec 31 2026: "we need CLEAR TARGETS", "once the first one is hit it keeps moving").

One place that finds the targets, used by Max (Penny), Ella and Eden, Pearl, Belle's afternoon post and the target posts.
  Levels   = ES 4H support and resistance, the way Titi draws it: open fair value gap edges and the 50% / 62% of the last 60 candles
             first, then the order block (far side of the candle before the gap), then 4H highs and lows.
  Trend    = a 1H close under the last major 4H low is BEARISH, over the last major 4H high is BULLISH (601 trades Oct 27 to Dec 30:
             with it +$12,073, against it -$4,717).
  Locked   = set once, never redrawn when the low or high of day changes. AM at 10:00 ET (no trade can trigger before it),
             E1 at 13:30 ET, E2 at 14:30 ET for later entries. When TP1 hits, TP2 is next. The numbers never move.
             The first bot that needs a set saves it (results/tp_locks/DAY-KIND.json); every other bot reads that same file.
  EOD sets = the 4H levels plus the day's high, low and 50%. The day's 50% is TP1 within 10 points and TP2 when it is farther.
  Roll     = Yahoo's ES chart jumps when the contract changes (Dec 13: +62 points). Older candles are moved by the jump in ES minus SPX.
  SPX      = ES minus the real ES to SPX distance of that day (Yahoo SPX candles), never SPY x 10.
Tested and left out: the middle of a 4H gap as a morning target (SPX with the trend +$20,239 with it, +$22,229 without it).
Only reads prices and saves the levels. No orders, no Discord.
"""
import base64
import csv
import datetime as dt
import json
import os
import statistics
from zoneinfo import ZoneInfo

import requests

import es_data

ET = ZoneInfo("America/New_York")
REPO = "thetrinmillenia/belle-backtest"
LOCK = {"AM": 600, "E1": 810, "E2": 870}   # minute of the day (ET) each set is locked
LOOK = 60
RANK = {"fvg": 0, "fib50": 0, "fib62": 0, "ob": 1, "high": 2, "low": 2}
NAMES = {"fvg": "fair value gap", "fib50": "4H 50%", "fib62": "4H 62%", "ob": "order block", "high": "4H high", "low": "4H low",
         "mid": "day's 50%", "hod": "high of day", "lod": "low of day"}
M5, H4 = dt.timedelta(minutes=5), dt.timedelta(hours=4)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# ---------- prices ----------
def _csv(name):
    """The nightly 60 day file in the repo: the backup when Yahoo sends nothing."""
    out = []
    with open(os.path.join(ROOT, "data", name)) as fh:
        for r in csv.DictReader(fh):
            try:
                out.append((dt.datetime.fromisoformat(r["Datetime"]).astimezone(ET), *(float(r[k]) for k in ("Open", "High", "Low", "Close"))))
            except (ValueError, KeyError):
                continue
    return out


def _clean(rows, asof):
    """Closed 5m candles only, one per start time, oldest first."""
    d = {r[0]: r for r in rows if r[0].minute % 5 == 0 and r[0].second == 0 and r[0] + M5 <= asof}
    return [d[t] for t in sorted(d)]


def _alpaca_spx(day, ref):
    """SPY 5m candles from Alpaca scaled to SPX, only when Yahoo has no SPX for the day. ref = the last known SPX candles."""
    k, s = os.environ.get("ALPACA_KEY_ID", "").strip(), os.environ.get("ALPACA_SECRET_KEY", "").strip()
    if not k or not s or not ref:
        return []
    last = ref[-1][0]
    j = requests.get("https://data.alpaca.markets/v2/stocks/SPY/bars", timeout=15, headers={"APCA-API-KEY-ID": k, "APCA-API-SECRET-KEY": s},
                     params={"timeframe": "5Min", "feed": "iex", "limit": 10000, "start": (last - dt.timedelta(days=1)).isoformat()}).json()
    b = [(dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00")).astimezone(ET), x["o"], x["h"], x["l"], x["c"]) for x in j.get("bars") or []]
    old = {x[0]: x[4] for x in b}
    r = next((c / old[t] for t, _, _, _, c in reversed(ref) if t in old), None)
    return [(t, o * r, h * r, lo * r, c * r) for t, o, h, lo, c in b if t.date() == day and dt.time(9, 30) <= t.time() < dt.time(16, 0)] if r else []


def _rth(t):
    return dt.time(9, 30) <= t.time() < dt.time(16, 0)


def load(asof):
    """(ES 5m candles moved to the current contract, ES minus SPX today, SPX 5m candles), closed by asof. Raises when there is no ES at all."""
    try:
        es = es_data.candles("ES=F", "5m", "60d")
    except Exception as e:
        print("tp levels: ES from the saved file,", e)
        es = _csv("ESF.csv")
    try:
        spx = es_data.candles("^GSPC", "5m", "60d")
    except Exception as e:
        print("tp levels: SPX from the saved file,", e)
        spx = _csv("GSPC.csv")
    return prepare(es, spx, asof, live=True)


def prepare(es, spx, asof, live=False):
    es, spx = _clean(es, asof), [r for r in _clean(spx, asof) if _rth(r[0])]
    if len(es) < 1000:
        raise ValueError(f"only {len(es)} ES candles")
    if live and asof.hour * 60 + asof.minute >= 575 and (not spx or spx[-1][0].date() != asof.date()):
        try:
            spx += _clean(_alpaca_spx(asof.date(), spx), asof)
        except Exception as e:
            print("tp levels: SPY backup failed", type(e).__name__)
    s = {r[0]: r[4] for r in spx}
    days = {}
    for r in es:
        if r[0] in s:
            days.setdefault(r[0].date(), []).append(r[4] - s[r[0]])
    basis = {d: statistics.median(v) for d, v in days.items() if len(v) >= 3}
    if not basis:
        raise ValueError("no day with both ES and SPX")
    ds = sorted(basis)
    for a, b in zip(ds, ds[1:]):   # the contract changed between a and b: move everything before the jump
        jump = basis[b] - basis[a]
        if abs(jump) < 25:
            continue
        idx = [i for i in range(1, len(es)) if es[i - 1][0].date() >= a and es[i][0] <= dt.datetime.combine(b, dt.time(9, 30), ET)
               and es[i][0] > dt.datetime.combine(a, dt.time(15, 55), ET)]
        cut = min(idx, key=lambda i: abs(es[i][1] - es[i - 1][4] - jump))
        es = [(t, o + jump, h + jump, lo + jump, c + jump) for t, o, h, lo, c in es[:cut]] + es[cut:]
        print(f"tp levels: contract change on {es[cut][0]:%b %d}, older candles moved {jump:+.2f}")
    now_b = basis[ds[-1]]
    late = [r for r in spx if r[0] > es[-1][0] and r[0].date() == asof.date()]   # Yahoo's ES runs 10 to 20 minutes late: SPX fills the end
    if late:
        es += [(t, o + now_b, h + now_b, lo + now_b, c + now_b) for t, o, h, lo, c in late]
    if es[-1][0].date() != asof.date() and _rth(asof) and asof.weekday() < 5:
        raise ValueError(f"no prices for today, last candle {es[-1][0]:%b %d %H:%M}")
    return es, now_b, spx


# ---------- candles, trend, levels ----------
def _group(rows, start):
    out = {}
    for t, o, h, lo, c in rows:
        k = start(t.replace(tzinfo=None))
        x = out.get(k)
        out[k] = [o, h, lo, c] if x is None else [x[0], max(x[1], h), min(x[2], lo), c]
    return [(k, *out[k]) for k in sorted(out)]


def four_hour(es):
    """02, 06, 10, 14, 18 and 22 ET, like Titi's chart."""
    return _group(es, lambda t: (t - dt.timedelta(hours=2)).replace(minute=0, second=0) - dt.timedelta(hours=(t - dt.timedelta(hours=2)).hour % 4) + dt.timedelta(hours=2))


def trend(es, asof):
    """(1 bullish, -1 bearish, 0 not known yet, the ES level that decided it). Major = higher (lower) than 2 candles on each side."""
    at = asof.replace(tzinfo=None)
    f, h1 = four_hour(es), _group(es, lambda t: t.replace(minute=0, second=0))
    ev = []
    for i in range(2, len(f) - 2):
        t = f[i + 2][0] + H4
        if f[i][2] == max(x[2] for x in f[i - 2:i + 3]):
            ev.append((t, 1, f[i][2]))
        if f[i][3] == min(x[3] for x in f[i - 2:i + 3]):
            ev.append((t, -1, f[i][3]))
    ev.sort()
    hi = lo = lev = None
    s = j = 0
    for t, _, _, _, c in h1:
        te = t + dt.timedelta(hours=1)
        if te > at:
            break
        while j < len(ev) and ev[j][0] <= te:
            if ev[j][1] == 1:
                hi = ev[j][2]
            else:
                lo = ev[j][2]
            j += 1
        if lo is not None and c < lo - 5 and s != -1:
            s, lev = -1, lo
        elif hi is not None and c > hi + 5 and s != 1:
            s, lev = 1, hi
    return s, None if lev is None else round(lev * 4) / 4   # ES moves in quarter points


def levels(f):
    """[(ES price, kind)] from the last 60 closed 4H candles."""
    hi, lo, n, out = [x[2] for x in f], [x[3] for x in f], len(f), []
    for i in range(1, n - 1):
        if hi[i] >= hi[i - 1] and hi[i] > hi[i + 1]:
            out.append((hi[i], "high"))
        if lo[i] <= lo[i - 1] and lo[i] < lo[i + 1]:
            out.append((lo[i], "low"))
        if lo[i + 1] > hi[i - 1]:   # bullish gap, still open
            m = min(lo[i + 2:] or [lo[i + 1]])
            if m > hi[i - 1]:
                out += [(min(m, lo[i + 1]), "fvg"), (hi[i - 1], "fvg"), (lo[i - 1], "ob")]
        if hi[i + 1] < lo[i - 1]:   # bearish gap, still open
            m = max(hi[i + 2:] or [hi[i + 1]])
            if m < lo[i - 1]:
                out += [(max(m, hi[i + 1]), "fvg"), (lo[i - 1], "fvg"), (hi[i - 1], "ob")]
    top, bot = max(hi), min(lo)
    up_last = lo.index(bot) < hi.index(top)   # the low came first: measure down from the high
    return out + [((top - r * (top - bot)) if up_last else (bot + r * (top - bot)), k) for r, k in ((0.5, "fib50"), (0.62, "fib62"))]


def ladder(lv, px, d, used, gap, mind, n=5):
    keep = []
    for v, k in sorted(((v, k) for v, k in lv if (v - px) * d >= mind and not used[0] <= v <= used[1]), key=lambda x: (RANK[x[1]], abs(x[0] - px))):
        if all(abs(v - o) >= gap for o, _ in keep):
            keep.append((v, k))
    return sorted(keep, key=lambda x: abs(x[0] - px))[:n]


def with_day(L, px, d, hi, lo):
    """EOD: add the day's high, low and 50%. The 50% is TP1 within 10 points and TP2 when it is farther."""
    mid = (hi + lo) / 2
    day = [(v, k) for v, k in ((hi, "hod"), (lo, "lod"), (mid, "mid")) if (v - px) * d >= 4]
    out = []
    for v, k in sorted(day + [x for x in L if all(abs(x[0] - v) >= 5 for v, _ in day)], key=lambda x: abs(x[0] - px)):
        if not out or abs(v - out[-1][0]) >= 5 or k == "mid":
            out.append((v, k))
    if (mid - px) * d >= 4:
        near = [x for x in out if (mid - x[0]) * d >= 5]
        far = [x for x in out if (x[0] - mid) * d >= 5]
        out = (near[:1] if abs(mid - px) > 10 else []) + [(mid, "mid")] + far
    return out[:5]


def build(es, basis, spx, day, kind, at=None):
    """The set for one lock. at = another time for a preview (never saved)."""
    t0 = at or dt.datetime.combine(day, dt.time(*divmod(LOCK[kind], 60)), ET)
    past = [r for r in es if r[0] + M5 <= t0]
    today = [r for r in past if r[0].date() == day and _rth(r[0])]
    if len(today) < 4:
        raise ValueError(f"only {len(today)} candles today")
    f = [x for x in four_hour(past) if x[0] + H4 <= t0.replace(tzinfo=None)][-LOOK:]
    px, rec = today[-1][4], today[-6:]
    used = (min(r[3] for r in rec), max(r[2] for r in rec))
    hi, lo = max(r[2] for r in today), min(r[3] for r in today)
    own = [r for r in spx if r[0].date() == day and r[0] + M5 <= t0]
    if own and own[-1][0] >= today[-1][0]:   # the day's high, low and 50% come from SPX itself
        hi, lo = max(r[2] for r in own) + basis, min(r[3] for r in own) + basis
    s, lev = trend(past, t0)
    out = {"day": str(day), "kind": kind, "locked": f"{t0:%H:%M}", "trend": s, "trend_es": lev, "basis": round(basis, 2), "es": round(px, 2)}
    for d, side in ((1, "up"), (-1, "down")):
        L = ladder(levels(f), px, d, used, *((15, 10) if kind == "AM" else (10, 6)))
        if kind != "AM":
            L = with_day(L, px, d, hi, lo)
        out[side] = [{"tp": i, "es": round(v, 2), "spx": round(v - basis, 2), "type": NAMES[k]} for i, (v, k) in enumerate(L, 1)]
    return out


# ---------- the saved locks ----------
def _gh():
    t = os.environ.get("GH_TOKEN", "").strip()
    return {"Accept": "application/vnd.github+json", "User-Agent": "tp-levels", **({"Authorization": f"Bearer {t}"} if t else {})}


def _url(day, kind):
    return f"https://api.github.com/repos/{REPO}/contents/results/tp_locks/{day}-{kind}.json"


def saved(day, kind):
    r = requests.get(_url(day, kind), headers=_gh(), params={"ref": "main"}, timeout=10)
    if r.status_code != 200:
        return None
    return json.loads(base64.b64decode(r.json()["content"]))


def locked(day, kind, now=None, save=True):
    """The locked set, the same for every bot, or None (before its time, or no prices). Never raises."""
    now = now or dt.datetime.now(ET)
    if now < dt.datetime.combine(day, dt.time(*divmod(LOCK[kind], 60)), ET):
        return None
    try:
        p = saved(day, kind) if save else None
        if p:
            return p
    except Exception as e:
        print("tp lock not read", type(e).__name__)
    try:
        es, basis, spx = load(dt.datetime.combine(day, dt.time(*divmod(LOCK[kind], 60)), ET))   # prices up to the lock only, whoever asks and whenever
        p = build(es, basis, spx, day, kind)
    except Exception as e:
        print("tp levels failed:", type(e).__name__, e)
        return None
    if save and os.environ.get("GH_TOKEN", "").strip():
        try:   # GitHub refuses a second file with the same name, so the first bot's set wins
            r = requests.put(_url(day, kind), headers=_gh(), timeout=15, json={"message": f"Targets locked {day} {kind}", "branch": "main",
                             "content": base64.b64encode(json.dumps(p, indent=1).encode()).decode()})
            if r.status_code not in (200, 201):
                print("tp lock not saved:", r.status_code)
                p = saved(day, kind) or p
        except Exception as e:
            print("tp lock save failed", type(e).__name__)
    return p


def trend_now(now=None):
    """(1 / -1 / 0, ES level) at this moment, or (0, None). Never raises."""
    now = now or dt.datetime.now(ET)
    try:
        es, _, _ = load(now)
        return trend(es, now)
    except Exception as e:
        print("trend failed:", type(e).__name__, e)
        return 0, None


def kind_for(minute):
    """Which set a trade bought at this minute uses."""
    return "AM" if minute < LOCK["E1"] else ("E1" if minute < LOCK["E2"] else "E2")


def ahead(plan, d, spx, least=3.0):
    """The targets still at least 3 points ahead of price, nearest first. Their TP numbers never change."""
    return [x for x in (plan or {}).get("up" if d == 1 else "down", []) if (x["spx"] - spx) * d >= least]


def spx_per_spy(spy):
    """SPX / SPY right now from the newest 5m candle both have today. spy = {start time in New York: close}. None when it can't be read."""
    try:
        for t, _, _, _, c in reversed(es_data.candles("^GSPC", "5m", "1d")):
            if t in spy and 9.5 < c / spy[t] < 10.5:
                return c / spy[t]
    except Exception as e:
        print("SPX per SPY failed", type(e).__name__)
    return None
