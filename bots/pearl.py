"""PEARL, the LIVE bot (Titi, Oct 25 2026). Real money, Alpaca LIVE cash account.

Rules (Titi, Dec 30 2026: "almost everything should match penny except for the small things we change"):
  - SPX only. 2 contracts of the same strike, Belle's strike like Penny, ask $0.70 to $2.00 (further out when it costs more).
  - Sells 1 at TP1, the other one runs. TP posts on. Morning TP1 to TP5 = fibs of the 09:30 to 10:00 ET swing, then the Belle
    Levels (PDH, PDL, PWH, PWL, PW 50%). Afternoon = Belle's own targets. Targets already passed at the fill do not count.
  - Morning (10:00 to 11:30 ET): the runner holds until a 5m SPY candle closes past Belle's stop, or 15:59 ET.
    Against the daily trend: everything out at +100% (the parked +50% rule is still Titi's call).
  - Afternoon (13:30 ET on): no entry against a trend day. Chop sells at +100%. 13:30 to 13:59 entries sell at +100%.
    Trend from 14:00 ET holds to 15:59. No stop.
  - Real money limits Penny does not have: one trade at a time, one morning trade a day, 1 loss and done, no new entries after
    +$1,000, a -40% stop on morning trades, and entries only on the right side of the 5m 200 EMA.
  - Everything out at 15:59 ET no matter what.
Safety:
  - OFF unless the repo variable PEARL_ON is exactly "true".
  - Live keys come only from PEARL_KEY_ID / PEARL_SECRET_KEY. Penny's paper keys never place an order here.
  - A signal older than 3 minutes is ignored (no stale entries).
  - She only buys options, so the most one trade can lose is what she paid (never more than $400).
  - DRY=1: reads prices and prints what she would do, places no orders (works before the live keys exist).
  - Discord: only the approved messages (entry, TP hits, out, done for the day) go to the Pearl channel
    (secret PEARL_WEBHOOK_URL, Titi adds it herself). Everything else stays in the GitHub log.
"""
import datetime as dt
import os
import sys
import time
from collections import defaultdict
from zoneinfo import ZoneInfo

import requests

ET = ZoneInfo("America/New_York")
LIVE = "https://api.alpaca.markets"        # LIVE trading endpoint. Pearl only.
DATA = "https://data.alpaca.markets"
QTY = 2                           # Dec 30 (Titi): 2 of the same SPX strike, sell 1 at TP1, hold the other longer
MAX_ASK, MIN_ASK = 2.00, 0.70     # Dec 30 (Titi): cap $2.00 so she buys the same strike as Penny (was $1.50)
MAX_DAY_LOSS = 60.0               # Nov 2: done for the day at -$60
DAY_GOAL = 1000.0                 # Nov 2: no new entries once +$1,000 for the day; an open trade keeps running
LAST_ENTRY = 15 * 60 + 50
EXIT_MIN = 15 * 60 + 59
WINDOWS = {"W1": (10 * 60, 11 * 60 + 30), "STALL": (14 * 60, LAST_ENTRY), "EOD": (13 * 60 + 30, 15 * 60 + 55)}   # Nov 2: EOD from 13:30 ET like Penny
SAFETY = 0.60                     # Nov 2: safety stop -40% of premium, morning trades only

DRY = os.environ.get("DRY", "").strip() == "1"
KEY = os.environ.get("PEARL_KEY_ID", "").strip()
SEC = os.environ.get("PEARL_SECRET_KEY", "").strip()
SIDE = os.environ.get("SIDE", "").strip().upper()
SOURCE = os.environ.get("SOURCE", "").strip().upper()
WHY = os.environ.get("WHY", "").strip()
HOOK = os.environ.get("PEARL_WEBHOOK_URL", "").strip()


def num(name):
    try:
        return float(os.environ.get(name, ""))
    except ValueError:
        return None


SPY_STOP, SENT, STRIKE = num("SPY_STOP"), num("SENT"), num("STRIKE")
CT = os.environ.get("CT", "").strip() == "1"   # the relay's own check, same as Penny: against the daily trend and against today


def targets():
    """Belle's targets from the relay, "spy/spx,spy/spx" in order: [("TP1", spy, spx), ("TP2", spy, spx)]. A bad one is left out."""
    out = []
    for i, x in enumerate(os.environ.get("TARGETS", "").split(","), 1):
        try:
            a, b = (float(v) for v in x.split("/"))
            if a > 0 and b > 0:
                out.append((f"TP{i}", a, b))
        except ValueError:
            pass
    return out


FIBS = (1.0, 1.272, 1.618, 2.0, 2.618)   # TP1 to TP5 (Titi, Dec 30), measured on the 09:30 to 10:00 ET swing
FIB_LOCK = dt.time(10, 0)                 # the swing is final here, a new high or low later never moves it


def say(text):
    print(text)   # GitHub log only


def post(text):
    """Approved Pearl messages (Titi, Oct 25) to the Pearl alerts channel. Never on a dry run."""
    print(text)
    if HOOK and not DRY:
        try:
            requests.post(HOOK, json={"content": text[:1900]}, timeout=10)
        except Exception as e:
            print("discord failed", e)


def ct(n):
    return f"{(n.hour - 1) % 24:02d}:{n.minute:02d}"


def now():
    return dt.datetime.now(ET)


def mins():
    n = now()
    return n.hour * 60 + n.minute


# ---------- gates ----------
if os.environ.get("PEARL_ON", "").strip() != "true" and not DRY:
    say("Pearl is OFF (PEARL_ON is not true). Nothing done.")
    sys.exit(0)
if not (KEY and SEC):
    if not DRY:
        say("Pearl has no live keys yet (PEARL_KEY_ID / PEARL_SECRET_KEY). Nothing done.")
        sys.exit(0)
    KEY, SEC = os.environ.get("ALPACA_KEY_ID", "").strip(), os.environ.get("ALPACA_SECRET_KEY", "").strip()
    LIVE = None   # dry run on data only: no account, no orders
H = {"APCA-API-KEY-ID": KEY, "APCA-API-SECRET-KEY": SEC}
if SOURCE == "STALL":
    say("Pearl: stall breaks are off for Pearl until they prove themselves on Penny (Titi, Oct 27). Nothing done.")
    sys.exit(0)
if SIDE not in ("CALLS", "PUTS") or SOURCE not in WINDOWS:
    say(f"Pearl: bad signal (side {SIDE!r}, source {SOURCE!r}). Nothing done.")
    sys.exit(0)
D = 1 if SIDE == "CALLS" else -1
CP = "C" if D == 1 else "P"
n0 = now()
m0 = mins()
lo, hi = WINDOWS[SOURCE]
if not DRY:
    if n0.weekday() >= 5 or not (lo <= m0 <= hi):
        say(f"Pearl: {SOURCE} signal at {n0:%H:%M} ET is outside its window. Nothing done.")
        sys.exit(0)
    if SENT and time.time() - SENT > 180:
        say("Pearl: the signal is older than 3 minutes. Nothing done.")
        sys.exit(0)


def get(url, **params):
    return requests.get(url, headers=H, params=params, timeout=15).json()


def spy_last():
    try:
        return float(get(f"{DATA}/v2/stocks/SPY/trades/latest", feed="iex")["trade"]["p"])
    except Exception:
        return None


def spx_ratio():
    """SPX / SPY ratio from the prior day's closes (Yahoo ^GSPC and Alpaca SPY). Fallback 10.03."""
    try:
        r = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/%5EGSPC", params={"interval": "1d", "range": "1mo"},
                         headers={"User-Agent": "Mozilla/5.0"}, timeout=15).json()["chart"]["result"][0]
        spx = {dt.datetime.fromtimestamp(t, ET).date(): c for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c}
        d = get(f"{DATA}/v2/stocks/SPY/bars", timeframe="1Day", start=str(n0.date() - dt.timedelta(days=10)),
                end=str(n0.date() - dt.timedelta(days=1)), feed="sip").get("bars") or []
        for b in reversed(d):
            k = dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(ET).date()
            if k in spx and 9.5 < spx[k] / b["c"] < 10.5:
                return spx[k] / b["c"]
    except Exception as e:
        print("ratio fallback", e)
    return 10.03


def quote(sym):
    q = (get(f"{DATA}/v1beta1/options/quotes/latest", symbols=sym, feed="indicative").get("quotes") or {}).get(sym) or {}
    return q.get("bp") or 0.0, q.get("ap") or 0.0


def spy_bars(tf, days):
    start = (now() - dt.timedelta(days=days)).astimezone(dt.timezone.utc).isoformat()
    out, tok = [], None
    while True:
        p = {"timeframe": tf, "start": start, "feed": "iex", "limit": 10000}
        if tok:
            p["page_token"] = tok
        j = get(f"{DATA}/v2/stocks/SPY/bars", **p)
        out += j.get("bars") or []
        tok = j.get("next_page_token")
        if not tok:
            return out


def yahoo_spx(interval, rng):
    """SPX candles from Yahoo, oldest first: (time ET, high, low, close)."""
    j = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/%5EGSPC", params={"interval": interval, "range": rng},
                     headers={"User-Agent": "Mozilla/5.0"}, timeout=15).json()["chart"]["result"][0]
    q = j["indicators"]["quote"][0]
    return [(dt.datetime.fromtimestamp(t, ET), h, lw, c) for t, h, lw, c in zip(j["timestamp"], q["high"], q["low"], q["close"]) if h and lw and c]


def fib_plan(m5, daily, today, d):
    """Morning targets in SPX points (Titi, Dec 30): the fibs of the 09:30 to 10:00 ET swing, then the Belle Levels past TP5
    (yesterday's and last week's high, low and 50%). d = 1 calls, -1 puts. [] when the first 30 minutes are not complete."""
    am = [b for b in m5 if b[0].date() == today and dt.time(9, 30) <= b[0].time() < FIB_LOCK]
    if len(am) < 6:
        return []
    hi, lo = max(b[1] for b in am), min(b[2] for b in am)
    start = lo if d == 1 else hi
    out = [(f"TP{i}", start + d * (hi - lo) * f) for i, f in enumerate(FIBS, 1)]
    past = [b for b in daily if b[0].date() < today]
    monday = today - dt.timedelta(days=today.weekday())
    week = [b for b in past if monday - dt.timedelta(days=7) <= b[0].date() < monday]
    lv = []
    if past:
        lv += [("PDH", past[-1][1]), ("PDL", past[-1][2])]
    if week:
        h, lw = max(b[1] for b in week), min(b[2] for b in week)
        lv += [("PWH", h), ("PWL", lw), ("PW 50%", (h + lw) / 2)]
    return out + sorted((x for x in lv if (x[1] - out[-1][1]) * d > 0), key=lambda x: x[1] * d)


def morning_targets():
    """[(name, SPY, SPX)]. SPY from the SPX / SPY ratio of the same 5m candles today. Belle's own two targets when it can't be read."""
    try:
        m5 = yahoo_spx("5m", "1d")
        plan = fib_plan(m5, yahoo_spx("1d", "1mo"), n0.date(), D)
        spx = {b[0]: b[3] for b in m5}
        both = [spx[r[0]] / r[3] for r in rth5(1) if r[0] in spx]
        if plan and both and 9.5 < both[-1] < 10.5:
            return [(n, round(v / both[-1], 2), round(v, 2)) for n, v in plan]
    except Exception as e:
        print("morning targets failed", type(e).__name__)
    return targets()


def rth5(days):
    """Closed regular hours 5m SPY bars, oldest first: (time ET, high, low, close)."""
    rows = []
    for b in spy_bars("5Min", days):
        t = dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(ET)
        if dt.time(9, 30) <= t.time() < dt.time(16, 0) and t + dt.timedelta(minutes=5) <= now():
            rows.append((t, b["h"], b["l"], b["c"]))
    return rows


def ema(vals, n):
    k, m, out = 2 / (n + 1), None, []
    for v in vals:
        m = v if m is None else v * k + m * (1 - k)
        out.append(m)
    return out


def ema200_side():
    """+1 when the last closed 5m SPY close is above its 200 EMA, -1 when below (Titi, Nov 2)."""
    rows = rth5(7)
    if len(rows) < 200:
        return None
    e = ema([r[3] for r in rows], 200)
    return 1 if rows[-1][3] > e[-1] else -1


def ema_trend():
    """Trend or chop on Alpaca SPY 5m candles from 10:00 ET to now (Titi, Dec 30: use the Alpaca data; the Yahoo ES feed got stuck).
    1 / -1 = the 14 EMA stayed on one side of the 50 for 90%+ of the candles, 15% or fewer closed back through the 50, and
    the gap is at least 1 ATR. 0 = chop. None = no fresh data (never blocks a trade)."""
    try:
        rows = rth5(7)
        if len(rows) < 200 or now() - rows[-1][0] > dt.timedelta(minutes=20):
            return None, "no fresh SPY data"
        cl = [r[3] for r in rows]
        e14, e50 = ema(cl, 14), ema(cl, 50)
        idx = [i for i, r in enumerate(rows) if r[0].date() == n0.date() and r[0].hour >= 10]
        if len(idx) < 20:
            return None, "not enough SPY candles today"
        gap = (e14[-1] - e50[-1]) / (sum(r[1] - r[2] for r in rows[-14:]) / 14)
        d = 1 if gap > 0 else -1
        share = sum((e14[i] - e50[i]) * d > 0 for i in idx) / len(idx)
        brk = sum((cl[i] - e50[i]) * d < 0 for i in idx) / len(idx)
        txt = f"14/50 on one side {share:.0%}, closes back through the 50 {brk:.0%}, gap {abs(gap):.1f} ATR"
        return (d if share >= 0.9 and brk <= 0.15 and abs(gap) >= 1 else 0), txt
    except Exception as e:
        print("trend or chop check failed", e)
        return None, "check failed"


def occ(k):
    return f"SPXW{n0:%y%m%d}{CP}{int(round(k * 1000)):08d}"


def pick(spx):
    """Same strike as Penny (Titi, Dec 30): start at Belle's strike, or the time of day rule when it is missing or far off.
    Over the cap: one strike further out at a time. Under the floor: closer to the money, up to 10 strikes."""
    m = n0.hour * 60 + n0.minute
    off = 35 if m < 720 else 10 if m < 810 else 35 if m < 900 else 15   # same rule as the relay (test of 91 alerts)
    base = int(round(STRIKE / 5)) * 5 if STRIKE and abs(STRIKE - spx) <= 100 else int(round((spx + D * off) / 5)) * 5
    ks = [base + D * 5 * i for i in range(-10, 61)]
    q = get(f"{DATA}/v1beta1/options/quotes/latest", symbols=",".join(occ(k) for k in ks), feed="indicative").get("quotes") or {}
    ask = {k: (q.get(occ(k)) or {}).get("ap") or 0 for k in ks}
    for k in ks[10:]:
        if ask[k] and ask[k] <= MAX_ASK:
            if ask[k] >= MIN_ASK:
                return {"sym": occ(k), "k": k, "ask": ask[k]}
            break
    for k in reversed(ks[:10]):
        if ask[k] and ask[k] > MAX_ASK:
            break
        if ask[k] >= MIN_ASK:
            return {"sym": occ(k), "k": k, "ask": ask[k]}
    return None


def tick(p):
    return round(-(-p // 0.05) * 0.05, 2) if p < 3 else round(-(-p // 0.10) * 0.10, 2)


# ---------- today's record (1 loss and done, -$150 day limit, one trade at a time) ----------
if LIVE:
    start = dt.datetime.combine(n0.date(), dt.time(0, 0), ET).isoformat()
    orders = requests.get(f"{LIVE}/v2/orders", headers=H, timeout=15,
                          params={"status": "all", "after": start, "direction": "asc", "limit": 500}).json()
    orders = [o for o in orders if isinstance(o, dict) and str(o.get("client_order_id", "")).startswith("pearl-")]
    if any(o["status"] in ("new", "accepted", "partially_filled", "pending_new") for o in orders):
        say("Pearl: an order is still working. Nothing new.")
        sys.exit(0)
    pos = requests.get(f"{LIVE}/v2/positions", headers=H, timeout=15).json()
    if any(len(p.get("symbol", "")) > 15 for p in (pos if isinstance(pos, list) else [])):
        say("Pearl: already holding an option. One trade at a time.")
        sys.exit(0)
    # A trade ends when nothing is left: selling 1 at TP1 and the runner later is one trade, one win or loss
    lots, day_pl, losses, trade = defaultdict(list), 0.0, 0, 0.0
    for o in sorted((o for o in orders if float(o.get("filled_qty") or 0) > 0), key=lambda o: o.get("filled_at") or o["created_at"]):
        q, p = int(float(o["filled_qty"])), float(o["filled_avg_price"])
        if o["side"] == "buy":
            lots[o["symbol"]] += [p] * q
            continue
        for _ in range(q):
            if lots[o["symbol"]]:
                trade += (p - lots[o["symbol"]].pop(0)) * 100
        if not any(lots.values()):
            day_pl, losses, trade = day_pl + trade, losses + (trade < 0), 0.0
    if losses:
        say("Pearl: she already took a loss today. Done for the day.")
        sys.exit(0)
    if day_pl <= -MAX_DAY_LOSS:
        say(f"Pearl: day P/L {day_pl:+.0f}. Done for the day.")
        sys.exit(0)
    if day_pl >= DAY_GOAL:
        say(f"Pearl: day P/L {day_pl:+.0f}, the $1,000 goal is banked. No new entries today.")
        sys.exit(0)
    w1_buys = [o for o in orders if o["side"] == "buy" and float(o.get("filled_qty") or 0) > 0
               and dt.datetime.fromisoformat(o["created_at"].replace("Z", "+00:00")).astimezone(ET).hour < 12]
    if SOURCE == "W1" and w1_buys:
        say("Pearl: she already took her one Window 1 trade today. No repeat entries.")
        sys.exit(0)
    acct = requests.get(f"{LIVE}/v2/account", headers=H, timeout=15).json()
    cash = float(acct.get("options_buying_power") or acct.get("cash") or 0)
else:
    cash = 10_000.0

# ---------- entry ----------
ratio = spx_ratio()
spy = spy_last()
if not spy:
    say("Pearl: no SPY price. Nothing done.")
    sys.exit(0)
if SPY_STOP and ((D == 1 and spy <= SPY_STOP) or (D == -1 and spy >= SPY_STOP)):
    say(f"Pearl: SPY {spy:.2f} is already through Belle's stop {SPY_STOP:.2f}. Nothing done.")
    sys.exit(0)
side200 = ema200_side()
if side200 is not None and side200 != D:
    say(f"Pearl: SPY is on the wrong side of the 5m 200 EMA for {SIDE.lower()}. Nothing done.")
    sys.exit(0)
# Dec 30 (Titi): trend or chop, for the afternoon trades only (13:30 ET on), never the morning.
# Trend against the trade = no entry. Chop = she trades and sells at +100%. Trend with it, or no data = as before.
day_dir = None
if m0 >= 810:
    day_dir, day_txt = ema_trend()
    print("trend or chop:", {1: "TREND UP", -1: "TREND DOWN", 0: "CHOP"}.get(day_dir, "no data"), "|", day_txt)
    if day_dir == -D:
        say(f"Pearl: the day is trending against {SIDE.lower()} ({day_txt}). Nothing done.")
        sys.exit(0)
CHOP = day_dir == 0
c = pick(spy * ratio)
if not c:
    say(f"Pearl: no SPX {CP} with an ask from ${MIN_ASK:.2f} to ${MAX_ASK:.2f}. Nothing done.")
    sys.exit(0)
lim = min(tick(c["ask"]), MAX_ASK)
if lim * 100 * QTY > cash:
    say(f"Pearl: settled cash ${cash:,.0f} is under ${lim * 100 * QTY:.0f} for {QTY} contracts. Nothing done.")
    sys.exit(0)
plan = (f"Pearl {SOURCE} {SIDE}: {QTY} SPX {c['k']}{CP} limit {lim:.2f} (${lim * 100 * QTY:.0f}). SPY {spy:.2f}, ratio {ratio:.4f}. "
        f"Stop SPY {SPY_STOP}. Targets {targets()}. {'Against' if CT else 'With'} the trend. Why: {WHY}")
if DRY:
    say("[DRY, no order] " + plan)
    sys.exit(0)
say(plan)
o = requests.post(f"{LIVE}/v2/orders", headers=H, timeout=15,
                  json={"symbol": c["sym"], "qty": str(QTY), "side": "buy", "type": "limit", "limit_price": f"{lim:.2f}",
                        "time_in_force": "day", "client_order_id": f"pearl-{n0:%Y%m%d-%H%M%S}"}).json()
if "id" not in o:
    say(f"Pearl: buy rejected {str(o)[:200]}")
    sys.exit(1)


def order(oid):
    return requests.get(f"{LIVE}/v2/orders/{oid}", headers=H, timeout=15).json()


entry, left = None, 0
for _ in range(60):   # up to 2 minutes, she does not chase
    x = order(o["id"])
    if x.get("status") == "filled":
        break
    s = spy_last()
    if s and SPY_STOP and ((D == 1 and s <= SPY_STOP) or (D == -1 and s >= SPY_STOP)):
        break
    time.sleep(2)
if x.get("status") != "filled":
    requests.delete(f"{LIVE}/v2/orders/{o['id']}", headers=H, timeout=15)
    for _ in range(10):   # wait until the cancel is final, a late or partial fill still gets managed
        time.sleep(2)
        x = order(o["id"])
        if x.get("status") in ("filled", "canceled", "expired", "rejected"):
            break
left = int(float(x.get("filled_qty") or 0))
if not left:
    say("Pearl: not filled in 2 minutes, canceled. No chase.")
    sys.exit(0)
entry, bought = float(x["filled_avg_price"]), left
say(f"Pearl: filled {bought} SPX {c['k']}{CP} at {entry:.2f} (${entry * 100 * bought:.0f})")
K = f"SPX {c['k']}{CP}"
LATE = m0 >= 810
TAKE100 = (CHOP or m0 < 840) if LATE else CT   # everything out at +100%: afternoon chop, 13:30 to 13:59 entries, mornings against the trend
nf = now()
post(f"**PEARL {SIDE}  {nf:%H:%M} ET ({ct(nf)} CT)**\n\nBought {bought} {K} at {entry:.2f} (${entry * 100 * bought:.0f})\n\n"
     f"{'Choppy day: selling at +100%' if TAKE100 else 'Trend day: holding'}\n\nWhy:  {WHY}")


def sell(q):
    s = requests.post(f"{LIVE}/v2/orders", headers=H, timeout=15,
                      json={"symbol": c["sym"], "qty": str(q), "side": "sell", "type": "market", "time_in_force": "day",
                            "client_order_id": f"pearl-{now():%Y%m%d-%H%M%S}-out"}).json()
    if "id" not in s:
        say(f"Pearl: SELL REJECTED, check Alpaca now. {str(s)[:200]}")
        return None
    for _ in range(30):
        x = order(s["id"])
        if x.get("status") == "filled":
            return float(x["filled_avg_price"])
        time.sleep(2)
    return None


def chart_stop():
    """True when a finished 5m SPY candle that closed after the fill is past Belle's stop. Read 45 seconds after the close, like Max."""
    try:
        if now() - nf < dt.timedelta(minutes=5):   # same as Max: nothing on the chart sells in the first 5 minutes
            return False
        rows = [r for r in rth5(1) if r[0] + dt.timedelta(minutes=5) > nf and r[0] + dt.timedelta(minutes=5, seconds=45) <= now()]
        return bool(rows) and (rows[-1][3] - SPY_STOP) * D <= 0
    except Exception as e:
        print("chart stop check failed", type(e).__name__)
        return False


# ---------- manage (Titi, Dec 30): sell 1 at TP1, the other one runs ----------
s0 = spy_last() or spy
TPS = [t for t in (targets() if LATE else morning_targets()) if (t[1] - s0) * D > 0]   # only targets still ahead at the fill
NAME = f"SPXW {c['k']}{CP}"
print("targets ahead:", TPS, "| all out at +100%:", TAKE100, "| Belle's stop:", SPY_STOP)
peak, reason, banked, chart_t = entry, None, [], 0.0
while reason is None:
    try:
        b, a = quote(c["sym"])
        s_now = spy_last()
    except Exception as e:   # one failed read never ends the run while she holds a trade
        print("price check failed", type(e).__name__)
        b = a = 0.0
        s_now = None
    px = (b + a) / 2 if b and a else b
    if px:
        peak = max(peak, px)
    m = mins()
    if m >= EXIT_MIN:
        reason = "15:59"
        break
    if TAKE100 and px and px >= entry * 2.0:
        reason = "+100%"
        break
    if TPS and s_now and (s_now - TPS[0][1]) * D >= 0 and not (left > 1 and px and px < entry):   # the first contract is never sold at a loss on a target
        tp = TPS.pop(0)
        nxt = f"{TPS[0][0]} {TPS[0][2]:.2f}" if TPS else ""
        if left > 1:
            got = sell(1)
            if got is None:
                reason = "sale not confirmed"
                break
            banked.append(got)
            left -= 1
            post(f"{NAME} \u00b7 {tp[0]} HIT {tp[2]:.2f}\n\nSold 1 of {bought} @ ${got:.2f} ({got / entry * 100 - 100:+.0f}%)"
                 + (f"\n\nRunner holds for {nxt}" if nxt else ""))
        else:
            post(f"{NAME} \u00b7 {tp[0]} HIT {tp[2]:.2f}\n\nRunner {(px or entry) / entry * 100 - 100:+.0f}%" + (f" \u00b7 next {nxt}" if nxt else ""))
        continue
    if not LATE:
        if px and px <= entry * SAFETY:
            reason = "stop"
            break
        if SPY_STOP and time.time() - chart_t >= 20:
            chart_t = time.time()
            if chart_stop():
                reason = "chart stop"
                break
    time.sleep(2)

out = None
if reason == "sale not confirmed":   # never guess how many are left: read the account, then close what is there
    for w in requests.get(f"{LIVE}/v2/orders", headers=H, timeout=15, params={"status": "open", "symbols": c["sym"]}).json():
        requests.delete(f"{LIVE}/v2/orders/{w['id']}", headers=H, timeout=15)
    time.sleep(3)
    p_ = requests.get(f"{LIVE}/v2/positions/{c['sym']}", headers=H, timeout=15).json()
    left = int(float(p_.get("qty") or 0))
if left:
    out = sell(left)
if out is None:
    say(f"Pearl: exit ({reason}) NOT confirmed, check Alpaca now")
    post(f"{K} EXIT NOT CONFIRMED, check Alpaca now")
    sys.exit(1)
pl = (sum(banked) + out * left - entry * bought) * 100
post(f"{K} out ({reason}), best {peak / entry * 100 - 100:+.0f}%, closed {'+' if pl >= 0 else '-'}${abs(pl):.0f}")
if pl < 0:
    post("Done for the day (1 loss)")
os.makedirs("results", exist_ok=True)
f = "results/pearl_trades.csv"
new = not os.path.exists(f)
with open(f, "a") as fh:
    if new:
        fh.write("date,time_in,time_out,source,contract,qty,entry,exit,best,pl,reason,why\n")
    fh.write(f"{n0:%Y-%m-%d},{n0:%H:%M},{now():%H:%M},{SOURCE},{c['sym']},{bought},{entry:.2f},{pl / 100 / bought + entry:.2f},{peak:.2f},{pl:.0f},{reason},\"{WHY.replace(chr(34), '')}\"\n")
