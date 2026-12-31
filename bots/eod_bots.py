"""THE EOD BOTS (Titi, Dec 10 2026). Ella, Eden and Esme are in a race: most gains by the close for Titi wins the day
(bots/eod_race.py keeps score, results/eod_race.md). Same size and same price caps for all three, so the best read wins.

 One GitHub run from about 13:35 ET covers all three slots, so Belle only owns 15:30.

  ELLA EOD  14:30 ET (Dec 16, Titi: "bots should start at 14:30", was 14:00): enters at the 14:30 open.
  EDEN EOD  15:00 ET: same rule one hour later, the 14:30 30m candle against the day's open, entry at the 15:00 open.
  ESME EOD  15:30 ET (Dec 29, Titi; was 15:50): Belle's 2 PM trap / break read, else the 2 PM candle's color. Old 15:50 algo below.
  Dec 31 (Titi): Ella and Eden use the locked targets (bots/tp_levels.py, set at 14:30 ET): sold at TP1 against the big trend, TP2 with
            it, else 15:59 (Max does the selling). The EOD READ is posted at 14:35 ET.
  ELLA 14:40 ET (after the 14:35 candle closes) and EDEN 15:00 (Dec 29, Titi): follow the 2 PM candle (green = calls, red = puts), not Belle's last alert.
  (old) ESME 15:50 ET: the 15:50 algo. Direction = NQ's first 5m candle of the day (QQQ 09:30 bar, green = calls).
            Entry at the 15:45 candle close (15:49:30 ET), held to the close (Penny's late rule: -50% stop, out 15:59).

  EVIE EOD  13:30 to 15:55 ET: Titi's own EOD setups (bots/eod_setups.py). every SWEEP and FLAG it finds is traded
            (Dec 10, Titi: "NO SKIPPING ALLOW EOD"). Safety cap 4 a day.

Every bot trades every day (no skips). Targets for every alert are the shared levels: PDH, PDL, PDC, PD 50% and the
weekly open, shown for SPX and SPY with the stop. Penny buys 1 SPX + 3 SPY on the Alpaca PAPER account and her manager
runs the exits (label "... EOD", so Penny's EOD rules apply). The entry post goes to the EOD Discord channel
(EOD_WEBHOOK_URL); until Titi adds that webhook the entry post prints to the GitHub log only.
"""
import csv
import datetime as dt
import os
import sys
import time

import requests

import es_data   # Dec 31: ES candles that always load
import tp_levels   # Dec 31 (Titi): the locked TP1 to TP5
from eod_setups import last_sweep, premium_discount, scan

from eod_race import standings

from penny_common import (LOTTO, entry_text, DATA, DRY, ET, H, TRADE, REPLAY, _daily_spy, already_traded, buy, ct, dispatch, et, hm, market_day, now, pick,
                          spx_ratio, spy_bars, tick)

EOD_HOOK = os.environ.get("EOD_WEBHOOK_URL", "").strip() or os.environ.get("DISCORD_WEBHOOK_URL", "").strip()   # Dec 10 (Titi): until the EOD channel exists, post to the usual channel
SPX_MIN, SPX_MAX = 0.70, 2.00   # Dec 29 (Titi): EOD floor $70 (was $100) # Dec 11 (Titi): SPX cap $2.00, same as the relay
SPY_MIN, SPY_MAX = 0.30, 0.60   # Dec 29 (Titi): SPY $0.30 to $0.60
SPY_QTY = 3
SPX_ONLY = 810                  # Dec 30 (Titi): all EOD (from 13:30 ET) trades SPX only, no SPY (was 14:30 ET)
MIN_GAP = 0.30                  # a target must be at least 0.30 SPY (about 3 SPX points) ahead

n0 = now()
# Dec 15: the timer really starts this at 12:45 ET and 14:33 ET. The old 13:00 gate closed the first run and the second was
# too late for 14:00, so Ella never traded. Now the 12:45 run stays on and waits for the slots.
if not REPLAY and not DRY and not (12 * 60 + 15 <= n0.hour * 60 + n0.minute < 16 * 60):
    print("eod bots: outside 12:15 to 15:59 ET, skipping")
    sys.exit(0)
day = market_day(n0.hour if not REPLAY else 13, "eod")
ratio = spx_ratio(day)


def post_to(root, text):
    """Dec 14 (Titi): SPX alerts to #spx-trades, SPY to #spy-trades (the usual channel until those webhooks exist)."""
    print(text)
    h = os.environ.get(f"{root}_WEBHOOK_URL", "").strip() or EOD_HOOK
    if h and not REPLAY:
        try:
            requests.post(h, json={"content": text[:1900]}, timeout=10)
        except Exception:
            pass


def post(text):
    print(text)
    if EOD_HOOK and not REPLAY:
        try:
            requests.post(EOD_HOOK, json={"content": text[:1900]}, timeout=10)
        except Exception as e:
            print("discord failed", e)


def levels():
    """Shared target levels in SPY: PDH, PDL, PDC, PD 50%, weekly open."""
    d = _daily_spy(day)
    out = {}
    if d:
        p = d[-1]
        out.update({"PDH": p["h"], "PDL": p["l"], "PDC": p["c"], "PD 50%": (p["h"] + p["l"]) / 2})
        monday = day - dt.timedelta(days=day.weekday())
        wk = [b for b in d if et(b["t"]).date() >= monday]
        if wk:
            out["Weekly open"] = wk[0]["o"]
    if not REPLAY:   # Dec 15 night (Titi): the gamma pools are targets too
        try:
            import gex_dash
            g = gex_dash.levels("SPY", day)
            for k, nm in (("C1", "Call wall"), ("C2", "Call wall"), ("C3", "Call wall"), ("P1", "Put wall"), ("P2", "Put wall"), ("P3", "Put wall"), ("hvl", "Gamma flip")):
                if g.get(k) not in (None, ""):
                    out[f"{nm} {float(g[k]):g}"] = float(g[k])
        except BaseException as e:   # gex_dash raises SystemExit when a close is missing
            print("gamma levels failed", e)
    return out


def nq_first_candle():
    """QQQ 09:30 5m candle: 1 green, -1 red (stand-in for NQ's first 5m candle)."""
    start = dt.datetime.combine(day, dt.time(9, 30), ET)
    b = requests.get(f"{DATA}/v2/stocks/QQQ/bars", headers=H, timeout=15,
                     params={"timeframe": "5Min", "start": start.isoformat(), "limit": 1, "feed": "iex"}).json().get("bars") or []
    return (1 if b[0]["c"] >= b[0]["o"] else -1) if b else 0


def es_vs_daily_open(m_close):
    """ES futures: the 30m candle close (5m bar ending at m_close) against the ES daily open (18:00 ET the evening
    before, the daily candle open on Titi's chart). Returns (dir, close, open) or None."""
    try:
        r = es_data.chart("ES=F", "5m", "5d")
        q = r["indicators"]["quote"][0]
        bars = {}
        for i, ts in enumerate(r["timestamp"]):
            if q["open"][i] is not None:
                t = dt.datetime.fromtimestamp(ts, ET)
                bars[(t.date(), t.hour * 60 + t.minute)] = (q["open"][i], q["close"][i])
        prev = max(d0 for d0, m in bars if d0 < day and m == 1080)
        o = bars[(prev, 1080)][0]
        c = bars[(day, m_close - 5)][1]
        return (-1 if c < o else 1), c, o
    except Exception as e:
        print("ES daily open failed, using SPY 09:30 open", e)
        return None


def targets(d, px, lv, B):
    ahead = sorted([(v, k) for k, v in lv.items() if (v - px) * d >= MIN_GAP], key=lambda x: abs(x[0] - px))
    out = []   # levels within 0.30 SPY of each other are one target with both names (confluence)
    for v, k in ahead:
        if out and abs(v - out[-1][0]) <= 0.30:
            out[-1] = (out[-1][0], f"{out[-1][1]} + {k}")
        else:
            out.append((v, k))
    ahead = out
    if len(ahead) < 2:   # nothing left ahead: the day's high / low
        ext = max(b["h"] for b in B) if d == 1 else min(b["l"] for b in B)
        if (ext - px) * d >= MIN_GAP and all(abs(ext - a[0]) > 0.05 for a in ahead):
            ahead.append((ext, "HOD" if d == 1 else "LOD"))
    return ahead[:2]


DRAFT = os.environ.get("STUDENT_WEBHOOK_URL", "").strip()


def draft_entry(bot, side, k, lim, stop_spx, t1_spx, why, m_entry):
    """Dec 14 (Titi): EOD bot entries go to #belle-drafts in Belle's usual strike/entry format (approved draft).
    The JUST FILLED post comes from Penny's manager after the fill, unchanged."""
    m = lambda v: "$" + f"{v:.2f}".lstrip("0") if v < 1 else f"${v:.2f}"
    # Dec 15 (Titi, approved): EOD is a lotto. No stop line
    msg = (f"$SPX\n\n${k} {side}\n\nEXPIRATION {day.month}/{day.day}/{day.year}\n\n{m(lim)} Entry\n\n@everyone\n\n"
           f"EOD LOTTO: small size, only money you're OK losing. No stop.\n\n• Target: SPX {t1_spx:,.2f}")
    print(msg)
    if DRAFT and not REPLAY:
        try:
            requests.post(DRAFT, json={"content": msg[:1900], "allowed_mentions": {"parse": []}}, timeout=10)
        except Exception as e:
            print("draft failed", e)


def trade(bot, d, why, sig, B, m_entry, stop=None, T=None, bot_tag=None):
    tag = bot_tag or bot
    if not DRY and already_traded(tag, day):
        print(f"{bot}: already traded today")
        return
    px = B[-1]["c"]
    lv = levels()
    T = T or targets(d, px, lv, B)
    stop = stop if stop is not None else min(b["l"] for b in sig) - 0.05 if d == 1 else max(b["h"] for b in sig) + 0.05
    side, cp = ("CALLS", "C") if d == 1 else ("PUTS", "P")
    name = bot.upper() + " EOD"
    spx_k, spy_k = int(round(px * ratio / 5) * 5), int(round(px))
    notes = []
    got = {}   # Dec 14: root -> (limit, qty) bought
    t1 = T[0][0] if T else px + d * 1.0
    t2 = T[1][0] if len(T) > 1 else None
    if DRY:
        notes.append("test run, no orders")
    else:
        c = pick(day, "SPXW", cp, px * ratio, SPX_MIN, SPX_MAX, 5)
        if c:
            lim = tick(c["ask"], "SPX")
            oid = buy(tag, c["sym"], 1, lim, "SPX")
            if oid:
                spx_k = int(c["k"])
                got["SPX"] = (lim, 1)
                notes.append(f"bought 1 SPX {spx_k}{cp} at {lim:.2f}")
                draft_entry(bot, side, spx_k, lim, stop * ratio, t1 * ratio, why, m_entry)
                dispatch(tag, oid, c["sym"], f"SPX {spx_k}{cp} {name}", side, stop, t1, why, t2)
        else:
            notes.append(f"SPX: nothing between ${SPX_MIN:.2f} and ${SPX_MAX:.2f}")
        y = pick(day, "SPY", cp, px, SPY_MIN, SPY_MAX, 1) if m_entry < SPX_ONLY else None
        if y:
            lim = tick(y["ask"], "SPY")
            oid = buy(tag, y["sym"], SPY_QTY, lim, "SPY")
            if oid:
                spy_k = int(y["k"])
                got["SPY"] = (lim, SPY_QTY)
                notes.append(f"bought {SPY_QTY} SPY {spy_k}{cp} at {lim:.2f}")
                dispatch(tag, oid, y["sym"], f"SPY {spy_k}{cp} {name}", side, stop, t1, why, t2)
        elif m_entry < SPX_ONLY:
            notes.append(f"SPY: nothing between ${SPY_MIN:.2f} and ${SPY_MAX:.2f}")
    # Dec 14 (Titi, approved format): 5 lines, a blank line between, SPX and SPY in their own channels. Why/Penny detail in the log.
    print("PENNY:", " | ".join(notes) or "no trade", "| why:", why)
    for root, k, r in (("SPX", spx_k, ratio), ("SPY", spy_k, 1.0))[:1 if m_entry >= SPX_ONLY else 2]:   # Dec 15 night (Titi): same layout as Belle's alerts
        g = got.get(root)
        skip = next((n for n in notes if n.startswith(root)), "")
        post_to(root, entry_text(day, root, k, side, g[0] if g else None,
                                 [f"{name} {hm(m_entry)} ET ({ct(m_entry)} CT)"] + [f"Target {i + 1}: {root} {v * r:,.2f} ({_n})" for i, (v, _n) in enumerate(T[:2])],
                                 LOTTO, "Test run" if DRY else f"No fill ({skip.split(':', 1)[-1].strip()})" if skip else "No fill"))
    print("targets", T, "t2", t2)


def held_alert(today):
    """Dec 16 (Titi): Belle's 13:30 to 14:29 alerts are not traded, but they still count as Belle's last call. Raven's log,
    newest one today: (dir, 'HH:MM', symbol) or (0, '', '')."""
    try:
        r = requests.get("https://api.github.com/repos/thetrinmillenia/belle-backtest/contents/results/shadow_signals.csv?ref=main", timeout=15,
                         headers={"Accept": "application/vnd.github.raw", **({"Authorization": f"Bearer {os.environ['GH_TOKEN']}"} if os.environ.get("GH_TOKEN") else {})})
        r.raise_for_status()
        x = [v for v in csv.DictReader(r.text.splitlines()) if v["date"] == str(today) and "start at 14:30" in v["reason"]]
        if x:
            v = max(x, key=lambda z: z["time_et"])
            return (1 if v["side"] == "CALLS" else -1), v["time_et"], v["contract"]
    except Exception as e:
        print("held alerts failed", e)
    return 0, "", ""


def belle_last():
    """Dec 11 (Titi): the EOD bots follow Belle's last alerted trade today (the last Belle buy Penny made, SPX or SPY, or a
    newer 13:30 to 14:29 alert that was held). Returns (dir, 'HH:MM', symbol) or (0, '', '')."""
    if REPLAY or DRY:
        return 0, "", ""
    h = held_alert(day)
    t = belle_bought()
    return h if h[1] > t[1] else t


def belle_bought():
    try:
        start = dt.datetime.combine(day, dt.time(9, 25), ET).astimezone(dt.timezone.utc).isoformat()
        od = requests.get(f"{TRADE}/v2/orders", headers=H, timeout=15,
                          params={"status": "all", "after": start, "direction": "desc", "limit": 200}).json()
        for o in od if isinstance(od, list) else []:
            cid = str(o.get("client_order_id") or "")
            if o.get("side") == "buy" and float(o.get("filled_qty") or 0) > 0 and cid[:6] == "penny-" and cid[6:10].isdigit():
                sym = o["symbol"]; t = dt.datetime.fromisoformat(o["created_at"].replace("Z", "+00:00")).astimezone(ET)
                return (1 if sym[-9] == "C" else -1), f"{t:%H:%M}", sym
    except Exception as e:
        print("belle_last failed", e)
    return 0, "", ""


def ema_trend():
    """Dec 15 (Titi): "we know its a trend day when the 14 and 50 EMA are respected all day", fanned out, not tight.
    ES 5m (Yahoo, overnight included like her chart), closed candles from 10:00 ET to now. Returns (dir, text):
    1 / -1 when the 14 stayed on one side of the 50 for 90%+ of the candles, 15% or fewer closed back through the 50,
    and the gap is at least 1 ATR; else 0. Penny's EOD contracts Oct 20 to Dec 15: with such a trend 16 of 20 reached +100%."""
    try:
        r = es_data.chart("ES=F", "5m", "5d")
        q = r["indicators"]["quote"][0]
        e14 = e50 = None
        rng, today = [], []
        for ts, h, l, c in zip(r["timestamp"], q["high"], q["low"], q["close"]):
            if c is None or h is None or l is None or ts + 300 > time.time():
                continue
            e14 = c if e14 is None else e14 + (c - e14) * 2 / 15
            e50 = c if e50 is None else e50 + (c - e50) * 2 / 51
            rng = (rng + [h - l])[-14:]
            t = dt.datetime.fromtimestamp(ts, ET)
            if t.date() == day and t.hour >= 10:
                today.append((e14 - e50, c - e50))
        if len(today) < 20 or dt.datetime.now(ET) - t > dt.timedelta(minutes=30):
            return 0, "no fresh ES data"
        fan = today[-1][0] / (sum(rng) / len(rng))
        d = 1 if fan > 0 else -1
        share = sum(g * d > 0 for g, _ in today) / len(today)
        brk = sum(c * d < 0 for _, c in today) / len(today)
        txt = f"14/50 on one side {share:.0%}, closes back through the 50 {brk:.0%}, gap {abs(fan):.1f} ATR"
        return (d if share >= 0.9 and brk <= 0.15 and abs(fan) >= 1 else 0), txt
    except Exception as e:
        print("ema trend failed", e)
        return 0, "check failed"


def decide(at):
    """Dec 15 (Titi): each EOD bot decides if she matches Belle. A clear EMA trend day wins; any other day she matches
    Belle's last trade. (0, "") = no trend and no Belle trade: the bot's own read. Never a skip."""
    if REPLAY:
        return 0, ""
    bd, bt, _ = belle_last()
    td, txt = ema_trend()
    print("DECIDE:", "trend", td, "|", txt, "| Belle", bd, bt)
    w = {1: "calls", -1: "puts"}
    if td:
        how = f", same as Belle at {bt} ET" if bd == td else (f", not matching Belle's {w[bd]} at {bt} ET" if bd else "")
        return td, f"EMA trend day, 14 and 50 fanned out: {w[td]} at {at}{how}"
    if bd:
        return bd, f"Matching Belle's last trade ({w[bd]} at {bt} ET): {w[bd]} at {at}"
    return 0, ""


def two_pm(B, upto):
    """Dec 29 (Titi): the 2 PM candle (14:00 ET) up to `upto`: (dir, open, high, low, close). Green = calls, red = puts."""
    c = [b for b in B if 840 <= b["m"] < min(upto, 900)]
    if not c:
        return 0, None, None, None, None
    o, h, l, cl = c[0]["o"], max(b["h"] for b in c), min(b["l"] for b in c), c[-1]["c"]
    return (1 if cl >= o else -1), o, h, l, cl


def lod_hod_rule(B, upto):
    """Dec 30 (Titi, approved): the morning ran one way and the 14:00 hour made a new low of day (high) -> calls (puts)
    only from 15:00 ET. Targets: the 14:00 hour 50%, then the 14:00 open. SPX study Oct 5 to Dec 29: a new LOD in the
    14:00 hour went back to the 50% on 10 of 11 days and to the 14:00 open on 8 of 11; a new HOD on 10 of 10 (both).
    Dec 30 example: sold off all day, new LOD in the 14:00 hour, bounced to the 14:00 open from 15:00; the bots bought puts.
    Returns (dir, targets, why) or (0, None, "")."""
    pre = [b for b in B if b["m"] < 840]
    h = [b for b in B if 840 <= b["m"] < min(upto, 900)]
    if len(pre) < 6 or len(h) < 6:
        return 0, None, ""
    lo, hi, o = min(b["l"] for b in h), max(b["h"] for b in h), h[0]["o"]
    new_l, new_h = lo < min(b["l"] for b in pre), hi > max(b["h"] for b in pre)
    if new_l == new_h:
        return 0, None, ""
    d = 1 if new_l else -1
    px = B[-1]["c"]
    # Dec 31 (Titi, approved after the Oct 5 to Dec 29 test): only when the 2 PM 50% is still ahead of price at entry.
    # Already past it -> the move is used up (5 of 9, -84 pts); the bots keep their old logic that day (no trade is skipped).
    if ((hi + lo) / 2 - px) * d <= 0:
        return 0, None, ""
    T = [(v, n) for v, n in (((hi + lo) / 2, "2 PM 50%"), (o, "2 PM open")) if (v - px) * d > 0]
    why = (f"2 PM candle made a new {'low' if d == 1 else 'high'} of day ({lo if d == 1 else hi:.2f}): "
           f"{'calls' if d == 1 else 'puts'} only from 15:00, back to the 2 PM 50% / open")
    return d, (T or None), why


def locked_targets(d, px):
    """[(SPY price, name)] from the set locked at 14:30 ET, the ones still ahead of price. None when there is no set (the old targets are used)."""
    plan = tp_levels.locked(day, "E2", dt.datetime.combine(day, dt.time(14, 40), ET) if REPLAY else None, save=not (REPLAY or DRY))
    return [(x["spx"] / ratio, x["type"]) for x in tp_levels.ahead(plan, d, px * ratio)] or None


def spx_today(B):
    """Today's 5m candles in SPX points: the real index when Yahoo has the newest candle, else SPY scaled with the newest candle both have."""
    try:
        S = {t.hour * 60 + t.minute: (o, h, lo, c) for t, o, h, lo, c in es_data.candles("^GSPC", "5m", "1d") if t.date() == day}
        if B[-1]["m"] in S:
            return [dict(m=m, o=S[m][0], h=S[m][1], l=S[m][2], c=S[m][3]) for m in sorted(S) if m <= B[-1]["m"]]
        r = next((S[b["m"]][3] / b["c"] for b in reversed(B) if b["m"] in S), ratio)
    except Exception as e:
        print("SPX candles failed", type(e).__name__)
        r = ratio
    return [dict(b, o=b["o"] * r, h=b["h"] * r, l=b["l"] * r, c=b["c"] * r) for b in B]


def spx_pdc():
    try:
        return [c for t, _, _, _, c in es_data.candles("^GSPC", "1d", "1mo") if t.date() < day][-1]
    except Exception as e:
        print("SPX PDC failed", type(e).__name__)
        d = _daily_spy(day)
        return d[-1]["c"] * ratio if d else None


def read_text(S, d, pdc, plan):
    """Dec 31 (Titi, approved layout): the EOD READ, posted at 14:35 ET before Ella."""
    two = [b for b in S if 840 <= b["m"] < 900]
    px, w = S[-1]["c"], {1: ("BULLISH", "🟢"), -1: ("BEARISH", "🔴")}
    rows = [f"**EOD READ: {'CALLS' if d == 1 else 'PUTS'}** {w[d][1]}", f"SPX {px:.2f}"]
    if pdc:
        rows.append(f"{'Above' if px >= pdc else 'Below'} PDC {pdc:.2f} ({px - pdc:+.1f} pts)")
    rows.append(f"2 PM candle: {w[d][0]} {w[d][1]}\nHigh: {max(b['h'] for b in two):.2f}\nLow: {min(b['l'] for b in two):.2f}")
    if plan and plan.get("trend"):
        rows.append("Big trend: {} {}".format(*w[plan["trend"]]))
    rows += [f"TP{x['tp']}: {x['spx']:.2f} ({x['type']})" for x in tp_levels.ahead(plan, d, px)]
    return "\n\n".join(rows)


def eod_read(B):
    """Posts the EOD READ once and marks the day, so the relay does not post Belle's 15:00 read on top of it."""
    d = two_pm(B, 900)[0]
    if not d or B[-1]["m"] < 860:
        print("eod read: the 2 PM candle is not there")
        return
    name = f"eodpost-{day}"
    wl = []
    if not (REPLAY or DRY):
        wl = requests.get(f"{TRADE}/v2/watchlists", headers=H, timeout=10).json()
        wl = wl if isinstance(wl, list) else []
        if any(w.get("name") == name for w in wl):
            print("eod read: already posted")
            return
    plan = tp_levels.locked(day, "E2", dt.datetime.combine(day, dt.time(14, 35), ET) if REPLAY else None, save=not (REPLAY or DRY))
    text = read_text(spx_today(B), d, spx_pdc(), plan)
    print(text)
    hook = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()   # the reports channel, where Belle's read was
    if REPLAY or DRY or not hook:
        return
    if requests.post(hook, json={"content": text[:1900]}, timeout=10).status_code < 300:
        for w in wl:
            if str(w.get("name", "")).startswith("eodpost-"):
                requests.delete(f"{TRADE}/v2/watchlists/{w['id']}", headers=H, timeout=10)
        requests.post(f"{TRADE}/v2/watchlists", headers=H, timeout=10, json={"name": name, "symbols": []})


def run(B, nm):
    if len(B) < 2:
        return

    def hour_rule(bot, m_sig, m_entry, label):
        if bot in done or nm < m_entry:
            return
        if not REPLAY and nm > m_entry + 10:   # Dec 10: started late, a slot entry more than 10 min late is not that trade
            done.add(bot)
            print(f"{bot}: missed the {hm(m_entry)} entry (run started {hm(nm)})")
            return
        sig = [b for b in B if m_sig <= b["m"] < m_sig + 30]
        if len(sig) < 6:
            return
        done.add(bot)
        pre = [b for b in B if b["m"] < m_entry]
        # Dec 29 (Titi): Ella and Eden follow the 2 PM candle (green = calls, red = puts), not Belle's last alert.
        # Dec 29: Belle's EOD READ said "2 PM candle: BULLISH" and calls were right at 14:35; the bots bought puts.
        d, o2, h2, l2, c2 = two_pm(pre, m_entry)
        if d:
            why = f"2 PM candle {'green' if d == 1 else 'red'} (open {o2:.2f}, now {c2:.2f}): {'calls' if d == 1 else 'puts'} at the {hm(m_entry)} open"
        else:
            d, pdtxt = premium_discount(pre, swing=True)
            why = f"Price in the {pdtxt}: {'calls' if d == 1 else 'puts'} at the {hm(m_entry)} open"
        T = None
        if m_entry >= 900:   # Dec 30 (Titi, approved): new LOD (HOD) in the 2 PM hour = calls (puts) only from 15:00
            dl, Tl, wl = lod_hod_rule(pre, m_entry)
            if dl:
                d, T, why = dl, Tl, f"{wl} at the {hm(m_entry)} open"
        T = locked_targets(d, pre[-1]["c"]) or T   # Dec 31 (Titi, approved): the locked targets. The direction rule above is unchanged
        trade(bot, d, why, sig, [b for b in B if b["m"] < m_entry], m_entry, T=T)

    hour_rule("ella", 840, 880, "14:00")   # Dec 29 (Titi): entry after the 14:35 candle closes (14:40 ET). Dec 16: was 14:30
    hour_rule("eden", 870, 900, "14:30")
    # Dec 29 (Titi): Esme at 15:30 ET (was 15:50). Belle's 2 PM trap / break read from 15:00 to 15:30:
    # 2 PM high taken and closed back under = puts, close under the 2 PM low = puts, 2 PM low taken and closed back over = calls,
    # close over the 2 PM high = calls. The latest one wins. None = the 2 PM candle's color.
    if "esme" not in done and nm >= 930:
        done.add("esme")
        pre = [b for b in B if b["m"] < 930]
        d0, o2, h2, l2, c2 = two_pm(pre, 900)
        d, why = 0, ""
        # Belle's own 2 PM TRAP / BREAK message (SPX), saved by the relay as eodread-...-T / -B (both are puts sides)
        try:
            wl = requests.get(f"{TRADE}/v2/watchlists", headers=H, timeout=10).json()
            hits = sorted(w["name"] for w in wl if str(w.get("name", "")).startswith(f"eodread-{day}-")
                          and w["name"].split("-")[-1] in ("T", "B") and w["name"].split("-")[4] < "1530")
            if hits:
                p_ = hits[0].split("-")
                d = 1 if p_[5] == "C" else -1
                why = f"Belle's {'2 PM high TRAP' if p_[6] == 'T' else '2 PM low BREAK'} at {p_[4][:2]}:{p_[4][2:]} ET: {'calls' if d == 1 else 'puts'} at 15:30"
        except Exception as e:
            print("eod read lookup failed", e)
        # no message saved: the same two signals on SPY, the first one wins
        if not d and h2 is not None:
            for b in [b for b in pre if 900 <= b["m"] < 930]:
                if b["h"] > h2 and b["c"] < h2:
                    d, why = -1, f"2 PM high trap at {hm(b['m'] + 5)} (took {h2:.2f}, closed back under): puts at 15:30"
                    break
                if b["c"] < l2:
                    d, why = -1, f"2 PM low break at {hm(b['m'] + 5)} (closed under {l2:.2f}): puts at 15:30"
                    break
        if not d:
            d = d0 or premium_discount(pre, swing=False)[0]
            why = f"No 2 PM trap or break: 2 PM candle {'green' if d == 1 else 'red'}, {'calls' if d == 1 else 'puts'} at 15:30"
        T = None
        dl, Tl, wl = lod_hod_rule(pre, 900)   # Dec 30 (Titi, approved): new LOD (HOD) in the 2 PM hour wins
        if dl:
            d, T, why = dl, Tl, f"{wl}: {'calls' if dl == 1 else 'puts'} at 15:30"
        sig = [b for b in B if 925 <= b["m"] < 930] or B[-1:]
        trade("esme", d, why, sig, pre, 930, T=T)


def hist_closes():
    out = []
    for k in range(1, 6):
        d0 = day - dt.timedelta(days=k)
        if d0.weekday() < 5:
            try:
                out = [b["c"] for b in spy_bars(d0)] + out
            except Exception:
                pass
        if len(out) >= 150:
            break
    return out


evie = {"n": 0, "dirs": [], "seen": -1, "hist": None, "lv": None}


EVIE_ON = False   # Dec 10 (Titi): only the three slot bots trade the afternoon. The setup scan is kept for later


def run_evie(B):
    if not EVIE_ON:
        return
    if not B or B[-1]["m"] == evie["seen"] or evie["n"] >= 4 or not (810 <= B[-1]["m"] <= 950):
        return
    evie["seen"] = B[-1]["m"]
    if evie["hist"] is None:
        evie["hist"], evie["lv"] = hist_closes(), levels()
    s = scan(B, evie["hist"], evie["lv"], None, evie["dirs"])
    if not s:
        return
    if B[-1]["m"] + 5 >= 900:   # Dec 30 (Titi, approved): new LOD (HOD) in the 2 PM hour = calls (puts) only from 15:00
        dl, _, wl = lod_hod_rule(B, 900)
        if dl and s["dir"] != dl:
            print(f"evie: {'puts' if dl == 1 else 'calls'} setup not taken ({wl})")
            return
    evie["n"] += 1
    evie["dirs"].append(s["dir"])
    sig = [s["sig"]] if isinstance(s["sig"], dict) else s["sig"]
    trade("evie", s["dir"], s["why"], sig, B, B[-1]["m"] + 5, stop=s["stop"], T=s["targets"], bot_tag=f"evie{evie['n']}")


ELLA_ON = True   # Dec 15 night (Titi): Ella is on
print("EOD RACE:", " | ".join(f"{i + 1}. {b.title()} {p:+,.0f} dollars, {w} days won" for i, (b, p, w, n, x) in enumerate(standings())))
done = set() if ELLA_ON else {"ella"}
if REPLAY:
    allb = spy_bars(day)
    for nm in range(815, 960, 5):
        Bn = [b for b in allb if b["m"] + 5 <= nm]
        run_evie(Bn)
        if nm == 875:
            eod_read(Bn)
        if nm in (880, 900, 930):
            run(Bn, nm)
    print("replay done")
    sys.exit(0)

READ_TRY = 0
while True:
    n = now()
    nm = n.hour * 60 + n.minute
    if nm >= 956:
        break
    if READ_TRY < 3 and 875 <= nm < 895 and (n.second >= 5 or nm > 875):   # Dec 31 (Titi): the EOD READ at 14:35 ET, before Ella
        READ_TRY += 1
        try:
            eod_read([b for b in spy_bars(day) if b["m"] + 5 <= nm])
            READ_TRY = 3
        except Exception as e:
            print("eod read failed", type(e).__name__, e)
            time.sleep(10)
    sec = nm * 60 + n.second
    if 815 <= nm <= 955 and n.second >= 5 and nm % 5 == 0 and evie["seen"] != nm - 5:
        try:
            run_evie([b for b in spy_bars(day) if b["m"] + 5 <= nm])
        except Exception as e:
            print("evie scan failed", e)
    if not (sec >= 880 * 60 and "ella" not in done) and not (sec >= 900 * 60 and "eden" not in done) \
            and not (sec >= 930 * 60 and "esme" not in done):
        time.sleep(5)
        continue
    try:
        B = spy_bars(day)
    except Exception as e:
        print("bars failed", e)
        time.sleep(10)
        continue
    # Dec 29 (Titi): Esme enters at the 15:30 open (the 15:25 candle closed)
    run([b for b in B if b["m"] + 5 <= nm], nm)
    time.sleep(5)
print("done", sorted(done))
