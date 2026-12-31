"""MAX'S BRIEF (Titi, Dec 17): "its goal is 1000% every time, based on the morning read and Belle reports" and "let Max have access to
the reports of missed trades and stops". Printed in Max's log at the start of every trade. Read only: no orders, no Discord, no exit uses it yet.
  goal: the price that is +1,000% and where SPX / SPY has to close for it
  morning read: results/morning_read.json (Belle, about 06:45 ET), with or against this trade
  Belle's reports: her first targets (morning_targets), T1 hits (alert_targets), new lows that closed back (new_low_log), her walls (gex_log)
  past trades like this one: how far they ran, the ones we missed, and the ones sold or stopped that ran after
"""
import csv
import json
import os
import statistics as S


def _rows(f):
    p = f"results/{f}.csv"
    return list(csv.DictReader(open(p))) if os.path.exists(p) else []


def _f(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def slot(hm):
    return "morning" if hm < "12:30" else ("lunch" if hm < "13:30" else ("13:30 to 14:29" if hm < "14:30" else "14:30 on"))


def four_hour(day, hm, up):
    """Dec 17 (Titi): "something for Max to DEF know is the 4H profiles". ES 4H candles from the 18:00 ET open, closed ones only. Text only."""
    import datetime as dt
    from zoneinfo import ZoneInfo
    import requests
    et = ZoneInfo("America/New_York")
    r = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/ES%3DF", params={"interval": "1h", "range": "5d"}, headers={"User-Agent": "Mozilla/5.0"}, timeout=5).json()["chart"]["result"][0]
    q, C = r["indicators"]["quote"][0], {}
    for ts, o, h, l, c in zip(r["timestamp"], q["open"], q["high"], q["low"], q["close"]):
        if None in (o, h, l, c):
            continue
        t = dt.datetime.fromtimestamp(ts, et)
        s = t.replace(minute=0, second=0, microsecond=0) - dt.timedelta(hours=(t.hour - 18) % 4)
        x = C.get(s)
        C[s] = [o, h, l, c] if x is None else [x[0], max(x[1], h), min(x[2], l), c]
    now_ = dt.datetime.combine(day, dt.time(int(hm[:2]), int(hm[3:5])), et)
    K = [s for s in sorted(C) if s + dt.timedelta(hours=4) <= now_][-4:]
    say, last = [], None
    for a, b in zip(K, K[1:]):
        p, x = C[a], C[b]
        if x[1] > p[1] and x[3] < p[1]:
            d, n = -1, "swept the high, closed back under: bearish reversal"
        elif x[2] < p[2] and x[3] > p[2]:
            d, n = 1, "swept the low, closed back over: bullish reversal"
        elif x[3] > p[1]:
            d, n = 1, "closed over the last high: bullish continuation"
        elif x[3] < p[2]:
            d, n = -1, "closed under the last low: bearish continuation"
        else:
            d, n = 0, "inside"
        say.append(f"{b:%H:%M} {n}")
        last = (d, "continuation" in n)
    if not last:
        return "4H profile: not enough candles"
    fit = "no clear side" if not last[0] else ("WITH this trade" if (last[0] > 0) == up else "AGAINST this trade")
    t = f"4H profile (ES): {' | '.join(say)} | {fit}"
    if hm >= "14:00" and last[1] and last[0]:   # 80 of our trades from 14:00 on, Oct 20 to Dec 16
        t += ". Our trades after a 10:00 continuation: with it kept +43%, against it -15%"
    return t


def first_print(day, hm, up):
    """Dec 18 (Titi): the first low or high. Whichever of the first hour's low and high (9:30 to 10:30 ET) prints first.
    Low first = calls, high first = puts. A confirmation for SPX morning entries, not the entry by itself. SPY 1m. Text only."""
    import datetime as dt
    from zoneinfo import ZoneInfo
    import requests
    et = ZoneInfo("America/New_York")
    h = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
    st = dt.datetime.combine(day, dt.time(9, 30), et)
    b = requests.get("https://data.alpaca.markets/v2/stocks/SPY/bars", headers=h, timeout=5,
                     params={"timeframe": "1Min", "feed": "iex", "start": st.isoformat(), "end": (st + dt.timedelta(hours=1)).isoformat(), "limit": 100}).json().get("bars") or []
    end = min(630, int(hm[:2]) * 60 + int(hm[3:5]))
    rows = []
    for x in b:
        t = dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00")).astimezone(et)
        if t.hour * 60 + t.minute < end:
            rows.append((t.hour * 60 + t.minute, x["h"], x["l"]))
    if len(rows) < 5:
        return "First low or high: not enough candles yet"
    hi, lo = max(r[1] for r in rows), min(r[2] for r in rows)
    th, tl = min(r[0] for r in rows if r[1] >= hi), min(r[0] for r in rows if r[2] <= lo)
    if th == tl:
        return "First low or high: both in the same minute, no read"
    calls = tl < th
    so_far = "" if end >= 630 else " (so far, the first hour is not done)"
    fit = "WITH this trade" if calls == up else "AGAINST this trade"
    return (f"First low or high{so_far}: {'low' if calls else 'high'} first at {min(th, tl) // 60}:{min(th, tl) % 60:02d} ET, "
            f"leans {'CALLS' if calls else 'PUTS'} | {fit}. SPX morning trades since Oct 20: with it +46%, against it +5%")


def _mss(rows):
    """Same structure shift rule as the morning read (bots/belle.py mss): a close through the last swing (2 candles each side)."""
    sh = sl = tr = since = None
    for j in range(len(rows)):
        i = j - 2
        if i >= 2:
            if rows[i][2] > max(rows[k][2] for k in (i - 2, i - 1, i + 1, i + 2)):
                sh = rows[i][2]
            if rows[i][3] < min(rows[k][3] for k in (i - 2, i - 1, i + 1, i + 2)):
                sl = rows[i][3]
        if sl is not None and rows[j][4] < sl and tr != "bearish":
            tr, since = "bearish", rows[j][0]
        elif sh is not None and rows[j][4] > sh and tr != "bullish":
            tr, since = "bullish", rows[j][0]
    return tr, since


def hour_shift(day, hm, up):
    """Dec 18 (Titi): "the 1H shows the turn first and the 4H confirms it. Treat a 1H shift as get ready, not enter."
    For Max, the EOD bots, Penny and Belle (Max runs on every order). ES, 2.4 years: 176 of 177 4H shifts had the 1H first
    (median 8 hours earlier), but only 61% of 1H shifts became a 4H shift. Text only, no trade change."""
    import datetime as dt
    from zoneinfo import ZoneInfo
    import requests
    et = ZoneInfo("America/New_York")
    r = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/ES%3DF", params={"interval": "1h", "range": "1mo"}, headers={"User-Agent": "Mozilla/5.0"}, timeout=5).json()["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    now_ = dt.datetime.combine(day, dt.time(int(hm[:2]), int(hm[3:5])), et)
    H, C = [], {}
    for ts, o, h, l, c in zip(r["timestamp"], q["open"], q["high"], q["low"], q["close"]):
        if None in (o, h, l, c):
            continue
        t = dt.datetime.fromtimestamp(ts, et)
        if t + dt.timedelta(hours=1) <= now_:
            H.append((t + dt.timedelta(hours=1), o, h, l, c))   # time = when the candle closed
        s = t.replace(minute=0, second=0, microsecond=0) - dt.timedelta(hours=(t.hour - 18) % 4)
        x = C.get(s)
        C[s] = [o, h, l, c] if x is None else [x[0], max(x[1], h), min(x[2], l), c]
    F = [(s + dt.timedelta(hours=4), *C[s]) for s in sorted(C) if s + dt.timedelta(hours=4) <= now_]
    t1, s1 = _mss(H)
    t4, s4 = _mss(F)
    if not t1 or not t4:
        return "1H / 4H shift: not enough candles"
    w = lambda tr: "WITH this trade" if (tr == "bullish") == up else "AGAINST this trade"
    if t1 == t4:
        state = f"both {t1}: the 4H confirmed the 1H | {w(t1)}"
    else:
        state = f"1H turned {t1} at {s1:%a %H:%M} ET, 4H still {t4}: get ready, not enter (6 in 10 1H turns become a 4H turn) | 1H {w(t1)}, 4H {w(t4)}"
    return f"1H / 4H shift (ES): {state}"


def eod_read(day, hm, up):
    """Dec 29 (Titi): "just for Max to keep in mind". Belle's EOD READ (15:00 ET) and her 2 PM TRAP / BREAK follow-ups,
    saved by the relay as watchlists eodread-YYYY-MM-DD-HHMM-SIDE-KIND. Text only, no trade change."""
    import requests
    h = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
    wl = requests.get("https://paper-api.alpaca.markets/v2/watchlists", headers=h, timeout=5).json()
    now_hm = hm.replace(":", "")[:4]
    out = []
    for w in sorted((w.get("name", "") for w in wl if isinstance(w, dict)), key=str):
        p = w.split("-")
        if len(p) == 7 and p[0] == "eodread" and f"{p[1]}-{p[2]}-{p[3]}" == str(day) and p[4] <= now_hm:
            side = {"C": "CALLS", "P": "PUTS", "N": "no clear edge"}.get(p[5], p[5])
            kind = {"R": "EOD READ", "T": "2 PM high TRAP", "B": "2 PM low BREAK"}.get(p[6], p[6])
            fit = "" if p[5] == "N" else (" | WITH this trade" if (p[5] == "C") == up else " | AGAINST this trade")
            out.append(f"{p[4][:2]}:{p[4][2:]} ET {kind}: {side}{fit}")
    return "Belle EOD: " + ("; ".join(out) if out else "nothing yet today")


def strat_212(day, hm, up):
    """Dec 29 (Titi): "help Max remember this and learn this, 2-1-2 especially". Strat 2-1-2 reversals on SPY 15m and 5m: a 2, then a 1 (inside bar =
    indecision), then the break the other way. 129 days, SPY $1.50 (15m) or $1 (5m) your way before the same against: 15m red 35 of 49, 15m green 22 of 55,
    5m about even. SPY's move, not the option's. Text only, no trade change."""
    import datetime as dt
    from zoneinfo import ZoneInfo
    import requests
    et = ZoneInfo("America/New_York")
    h = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
    t0, t1 = dt.datetime.combine(day, dt.time(9, 30), et), dt.datetime.combine(day, dt.time(int(hm[:2]), int(hm[3:5])), et)
    m1 = requests.get("https://data.alpaca.markets/v2/stocks/SPY/bars", headers=h, timeout=5,
                      params={"timeframe": "1Min", "start": t0.isoformat(), "end": t1.isoformat(), "feed": "iex", "limit": 1000}).json().get("bars") or []
    rate = {(15, -1): "won 35 of 49", (15, 1): "won only 22 of 55, be careful", (5, -1): "about even", (5, 1): "about even"}
    say = []
    for tf in (15, 5):
        B = {}
        for x in m1:
            k = int((dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00")) - t0).total_seconds() // 60) // tf
            a = B.get(k)
            B[k] = [x["h"], x["l"]] if a is None else [max(a[0], x["h"]), min(a[1], x["l"])]
        K = sorted(B)
        ty = lambda i: (lambda a, b: "3" if b[0] > a[0] and b[1] < a[1] else "2u" if b[0] > a[0] else "2d" if b[1] < a[1] else "1")(B[K[i - 1]], B[K[i]])
        at = lambda k: f"{t0 + dt.timedelta(minutes=k * tf):%H:%M}"
        found = "none in the last 3 candles"
        for i in range(len(K) - 1, max(2, len(K) - 4), -1):   # newest first, the building candle included
            if ty(i - 1) != "1" or (ty(i - 2), ty(i)) not in (("2u", "2d"), ("2d", "2u")):
                continue
            s = 1 if ty(i) == "2u" else -1
            found = f"{'GREEN (calls)' if s == 1 else 'RED (puts)'} at the {at(K[i])} candle, {'WITH' if (s == 1) == up else 'AGAINST'} this trade, {rate[(tf, s)]}"
            break
        else:
            j = len(K) - 1 if t0 + dt.timedelta(minutes=(K[-1] + 1) * tf) <= t1 else len(K) - 2 if K else -1   # the last CLOSED candle
            if j >= 2 and ty(j) == "1" and ty(j - 1) in ("2u", "2d") and (j == len(K) - 1 or ty(j + 1) == "1"):
                red = ty(j - 1) == "2u"
                found = (f"the {at(K[j])} candle closed as a 1 (indecision), " +
                         (f"under {B[K[j]][1]:.2f} is the RED reversal (puts)" if red else f"over {B[K[j]][0]:.2f} is the GREEN reversal (calls)"))
        say.append(f"{tf}m {found}")
    return "2-1-2 reversal (SPY): " + " | ".join(say)


def _toc_read(bars, pdh, pdl, hm):
    """The 5 clues from bars of the day: list of (minute_of_day_et, o, h, l, c, v). Returns (trend, chop, notes, lean): lean 1 calls, -1 puts, 0 none."""
    now = int(hm[:2]) * 60 + int(hm[3:5])
    B = [b for b in bars if 570 <= b[0] < now]
    if not B:
        return 0, 0, ["no candles yet"], 0
    T = C = 0
    say, lean = [], 0
    op = B[0][1]
    if op > pdh or op < pdl:   # clue 1, 09:30
        T += 1
        say.append(f"09:30 opened {'above yesterday high' if op > pdh else 'below yesterday low'}: TREND (other side held 105 of 118)")
    else:
        C += 1
        say.append("09:30 opened inside yesterday's range: CHOP lean (one side only 101 of 137)")
    f15 = [b for b in B if b[0] < 585]
    if now >= 585 and f15:   # clue 2, 09:45
        o, c = f15[0][1], f15[-1][4]
        size = abs(c - o) / o * 100
        lean = 1 if c > o else -1
        if size >= 0.2:
            T += 1
            say.append(f"09:45 first 15m candle {size:.2f}% {'green' if c > o else 'red'}: TREND (closed its way 107 of 137)")
        else:
            C += 1
            say.append(f"09:45 first 15m candle {size:.2f}%: CHOP (under 0.2%, direction flips, both IB sides 26 of 118)")
    if now >= 600:   # clue 3, 10:00 VWAP (IEX volume)
        pv = vol = 0.0
        vw10, side10, back = None, None, False
        for b in B:
            pv += (b[2] + b[3] + b[4]) / 3 * b[5]
            vol += b[5]
            vw = pv / vol if vol else b[4]
            if b[0] < 600:   # the last candle before 10:00 sets the 10:00 side
                vw10, side10 = vw, b[4] > vw
            elif b[3] <= vw <= b[2]:
                back = True
        if vw10 is not None:
            if back:
                C += 1
                say.append("10:00 VWAP: came back to VWAP after 10:00 (the normal day, 94 to 97%)")
            else:
                T += 1
                say.append(f"10:00 {'above' if side10 else 'below'} VWAP and has NOT come back: TREND footprint (all 12 that never came back were one-sided)")
    if now >= 630:   # clues 4 and 5, the 60m IB
        ib = [b for b in B if b[0] < 630]
        hi, lo = max(b[2] for b in ib), min(b[3] for b in ib)
        after = [b for b in B if b[0] >= 630]
        up_b, dn_b = any(b[2] > hi for b in after), any(b[3] < lo for b in after)
        if up_b and dn_b:
            C += 1
            say.append("60m IB: BOTH sides broke = CHOP day (34 of 238)")
        elif up_b or dn_b:
            T += 1
            lean = 1 if up_b else -1
            say.append(f"60m IB: broke the {'high' if up_b else 'low'} only, the {'low' if up_b else 'high'} held so far: TREND (85.7%)")
        else:
            say.append(f"60m IB {lo:.2f} to {hi:.2f}: no break yet")
        size = (hi - lo) / ((hi + lo) / 2) * 100
        if size >= 0.6:
            T += 1
            say.append(f"IB size {size:.2f}%: TREND (0.6%+, both sides broke only 20 of 205)")
        else:
            C += 1
            say.append(f"IB size {size:.2f}%: CHOP lean (under 0.6%, both sides broke 14 of 50)")
    return T, C, say, lean


_SPY_DAY = {}


def _spy_day(day, hm):
    """SPY 1m bars today up to hm, and yesterday's regular-hours high and low (09:30 to 16:00 ET). Cached per run."""
    import datetime as dt
    from zoneinfo import ZoneInfo
    import requests
    if (day, hm) in _SPY_DAY:
        return _SPY_DAY[(day, hm)]
    et = ZoneInfo("America/New_York")
    h = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
    url = "https://data.alpaca.markets/v2/stocks/SPY/bars"
    t0, t1 = dt.datetime.combine(day, dt.time(9, 30), et), dt.datetime.combine(day, dt.time(int(hm[:2]), int(hm[3:5])), et)
    d = requests.get(url, headers=h, timeout=5, params={"timeframe": "1Day", "feed": "iex", "start": (t0 - dt.timedelta(days=10)).isoformat(),
                                                         "end": t0.isoformat(), "limit": 20}).json().get("bars") or []
    prev = [x["t"][:10] for x in d if x["t"][:10] < str(day)]
    if not prev:
        raise ValueError("no prior day")
    p0 = dt.datetime.combine(dt.date.fromisoformat(prev[-1]), dt.time(9, 30), et)
    pb = requests.get(url, headers=h, timeout=5, params={"timeframe": "1Min", "feed": "iex", "start": p0.isoformat(),
                                                          "end": (p0 + dt.timedelta(hours=6, minutes=30)).isoformat(), "limit": 1000}).json().get("bars") or []
    if not pb:
        raise ValueError("no prior day bars")
    pdh, pdl = max(x["h"] for x in pb), min(x["l"] for x in pb)
    m1 = requests.get(url, headers=h, timeout=5, params={"timeframe": "1Min", "feed": "iex", "start": t0.isoformat(),
                                                          "end": t1.isoformat(), "limit": 1000}).json().get("bars") or []
    bars = []
    for x in m1:
        t = dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00")).astimezone(et)
        bars.append((t.hour * 60 + t.minute, x["o"], x["h"], x["l"], x["c"], x.get("v", 0)))
    _SPY_DAY[(day, hm)] = (bars, pdh, pdl)
    return _SPY_DAY[(day, hm)]


def trend_or_chop(day, hm, up):
    """Dec 30 (Titi): "is real data add to max". edgeful's NQ 2026 study (255 sessions): trend or chop by 10:30 ET, read in order:
    09:30 open vs yesterday's range, 09:45 first 15m candle size, 10:00 VWAP, 10:30 the 60m IB break and its size. Run on SPY here
    (1m IEX bars, so VWAP uses IEX volume). Text only, no trade change."""
    bars, pdh, pdl = _spy_day(day, hm)
    T, C, say, lean = _toc_read(bars, pdh, pdl, hm)
    call = "TREND DAY lean" if T > C else ("CHOP DAY lean" if C > T else "no clear read")
    fit = "" if not lean else (" | WITH this trade" if (lean == 1) == up else " | AGAINST this trade")
    return f"Trend or chop (SPY, edgeful clues): {call} ({T} trend, {C} chop){fit}. " + " / ".join(say)


def _three(bars, pdh, pdl, hm, up):
    """The 3 clues that split Penny's December SPX trades (109 trades, Dec 9 to 28): returns (flags, notes)."""
    now = int(hm[:2]) * 60 + int(hm[3:5])
    B = [b for b in bars if 570 <= b[0] < now]
    if not B:
        return [], ["no candles yet"]
    flags, say = [], []
    op = B[0][1]
    if (op > pdh and not up) or (op < pdl and up):
        flags.append("gap")
        say.append(f"GAP AGAINST: opened {'above yesterday high' if op > pdh else 'below yesterday low'} ({op:.2f}), this trade fights it (Dec: won 1 of 11, avg -74%)")
    else:
        say.append("gap ok")
    pv = vol = 0.0
    for b in B:
        pv += (b[2] + b[3] + b[4]) / 3 * b[5]
        vol += b[5]
    vw, px = (pv / vol if vol else B[-1][4]), B[-1][4]
    if (px > vw) != up:
        flags.append("vwap")
        say.append(f"VWAP AGAINST: SPY {px:.2f} is {'over' if px > vw else 'under'} VWAP {vw:.2f} (Dec: won 5 of 20, avg -35%)")
    else:
        say.append(f"VWAP ok ({'over' if px > vw else 'under'} {vw:.2f})")
    if now >= 635:
        ib = [b for b in B if b[0] < 630]
        hi, lo = max(b[2] for b in ib), min(b[3] for b in ib)
        aft = [b for b in B if b[0] >= 630]
        if not any(b[2] > hi for b in aft) and not any(b[3] < lo for b in aft):
            flags.append("ib")
            say.append(f"INSIDE THE IB: no break of {lo:.2f} to {hi:.2f} since 10:30 (Dec: won 5 of 20, avg -13%)")
        else:
            say.append("IB broken")
    return flags, say


def edge_check(day, hm, up):
    """Dec 30 (Titi): "something Max checks on the 3 clues we like". From edgeful's clues, the 3 that split our December SPX trades:
    clear trades won 54% (avg +75%), flagged trades won 21% (avg -37%). Max checks and logs only: no trade change, nothing blocked."""
    bars, pdh, pdl = _spy_day(day, hm)
    flags, say = _three(bars, pdh, pdl, hm, up)
    head = "CLEAR (Dec: 54% won, avg +75%)" if not flags else f"{len(flags)} FLAG{'S' if len(flags) > 1 else ''} (Dec flagged: 21% won, avg -37%)"
    return f"Edge check (3 clues, SPY): {head}. " + " / ".join(say)


def brief(sym, side, entry, day, hm):
    root = "SPX" if sym.startswith("SPXW") else "SPY"
    k, up, w = int(sym[-8:]) / 1000, sym[-9] == "C", slot(hm)
    L = [f"MAX'S GOAL: +1,000% on {root} {k:g}{sym[-9]}: {entry:.2f} -> {entry * 11:.2f}. At the close that is {root} {k + entry * 11 if up else k - entry * 11:,.2f}"]
    try:
        r = json.load(open("results/morning_read.json"))
        b = r.get("bias", {}) if r.get("date") == str(day) else {}
        v = set(b.values())
        fit = "no read saved today" if not b else ("ES and NQ disagree, no clean bias" if len(v) > 1 else ("WITH this trade" if (v == {"BULLISH"}) == up else "AGAINST this trade"))
        L.append(f"Morning read: {', '.join(f'{a} {c}' for a, c in b.items()) or 'none'} | {fit}")
    except Exception as e:
        L.append(f"Morning read: not available ({type(e).__name__})")
    if root == "SPX" and hm < "12:00":   # Dec 18 (Titi): "lets use it for SPX in the morning"
        try:
            L.append(first_print(day, hm, up))
        except Exception as e:
            L.append(f"First low or high: not available ({type(e).__name__})")
    if hm >= "14:30":   # Dec 29 (Titi): EOD trades keep Belle's EOD READ in mind (log only)
        try:
            L.append(eod_read(day, hm, up))
        except Exception as e:
            L.append(f"Belle EOD: not available ({type(e).__name__})")
    try:   # Dec 30 (Titi): edgeful trend or chop by 10:30 ET, on every trade (log only)
        L.append(trend_or_chop(day, hm, up))
    except Exception as e:
        L.append(f"Trend or chop: not available ({type(e).__name__})")
    try:   # Dec 30 (Titi): the 3 clues we like (gap, VWAP, inside the IB), Max checks only
        L.append(edge_check(day, hm, up))
    except Exception as e:
        L.append(f"Edge check: not available ({type(e).__name__})")
    try:
        L.append(hour_shift(day, hm, up))
    except Exception as e:
        L.append(f"1H / 4H shift: not available ({type(e).__name__})")
    try:
        L.append(strat_212(day, hm, up))
    except Exception as e:
        L.append(f"2-1-2 reversal: not available ({type(e).__name__})")
    try:
        L.append(four_hour(day, hm, up))
    except Exception as e:
        L.append(f"4H profile: not available ({type(e).__name__})")
    if root == "SPX" and hm < "13:30":   # Dec 30 (Titi): "log this so max learned". Text only, his exit does not use it
        try:
            from exit_log import lesson
            L.append(lesson())
        except Exception as e:
            L.append(f"Exit log: not available ({type(e).__name__})")
    for x in [x for x in _rows("morning_targets") if x["date"] == str(day) and x["side"] == side][-1:]:
        L.append(f"Belle's first targets today: {x['t1']} / {x['t2']} / {x['sym']}")
    g = next((x for x in reversed(_rows("gex_log")) if x["sym"] == "SPY"), None)
    if g:
        L.append(f"GEX {g['day']}: HVL {g['hvl']}, {'calls' if up else 'puts'} walls " + " / ".join(g[c] for c in (("C1", "C2", "C3") if up else ("P1", "P2", "P3"))))
    t = [x for x in _rows("alert_targets") if x["side"] == side and x["date"] < str(day) and x["t1"] and slot(x["time_et"]) == w]
    if t:
        L.append(f"Belle's Target 1 on {side.lower()} like this: hit {sum(bool(x['t1_time']) for x in t)} of {len(t)}")
    P = [x for x in _rows("peaks") if x["date"] < str(day) and x["contract"].startswith(root) and x["side"] == side and slot(x["time_et"]) == w and _f(x["peak_pct"]) is not None]
    had = [x for x in P if int(x["qty"] or 0) > 0]
    mis = [x for x in P if not int(x["qty"] or 0)]
    pc = lambda g_, n: f"{sum(_f(x['peak_pct']) >= n for x in g_)} of {len(g_)}"
    if had:
        L.append(f"Trades like this ({root} {side.lower()}, {w}): +100% {pc(had, 100)}, +300% {pc(had, 300)}, +500% {pc(had, 500)}, +1,000% {pc(had, 1000)}. Usual best +{S.median(_f(x['peak_pct']) for x in had):.0f}%")
    if mis:
        top = max(mis, key=lambda x: _f(x["peak_pct"]))
        L.append(f"MISSED trades like this: {len(mis)}, +100% {pc(mis, 100)}, +500% {pc(mis, 500)}. Biggest +{_f(top['peak_pct']):,.0f}% on {top['date']} {top['time_et']} ({top['source'].replace('skipped: ', '')})")
    early = [x for x in had if x["sold_time_et"] and x["peak_time_et"] and x["peak_time_et"] > x["sold_time_et"] and _f(x["sold_pct"]) is not None]
    lost = [x for x in early if _f(x["sold_pct"]) < 0]
    if early:
        L.append(f"SOLD TOO SOON: {len(early)} topped after we sold, {pc(early, 500)} at +500% or more")
    if lost:
        top = max(lost, key=lambda x: _f(x["peak_pct"]))
        L.append(f"STOPPED OR SOLD RED, then ran: +100% {pc(lost, 100)}. Biggest +{_f(top['peak_pct']):,.0f}% on {top['date']} after out at {top['sold_time_et']} ({_f(top['sold_pct']):+.0f}%)")
    return "\n".join(L)


if __name__ == "__main__":
    import datetime as dt
    for a in (("SPXW261217C06990000", "CALLS", 2.0, "10:10"), ("SPY261217P00692000", "PUTS", 0.5, "11:30"), ("SPXW261217P06950000", "PUTS", 1.5, "15:00")):
        print(brief(a[0], a[1], a[2], dt.date(2026, 12, 17), a[3]), "\n")
