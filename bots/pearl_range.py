"""PEARL'S RANGE TARGETS (Titi, Dec 31 2026): message only. NO ORDERS, she never sells at these.

Two targets each way, from yesterday's SPX close: the VIX1D range and the VIX range (close x VIX / 15.87 / 100).
  watch   09:30 to 16:00 ET. One message the first time SPX reaches each target, whether Pearl is on or off.
  report  after the close. Pearl's report card, then her review: what SPX did after each target, and what each trade did.
Reads only. With Pearl's keys it reads her open position so the message can show the contract. There is no order code in here.
Hits are saved in results/pearl_range_hits.csv, so a restart never posts the same one twice.
DRY=1 prints and posts nothing. DAY=YYYY-MM-DD replays one of the last 5 days (always dry).
"""
import csv
import datetime as dt
import os
import subprocess
import sys
import time
from zoneinfo import ZoneInfo

import requests

ET = ZoneInfo("America/New_York")
DATA, LIVE = "https://data.alpaca.markets", "https://api.alpaca.markets"
HOOK = os.environ.get("PEARL_WEBHOOK_URL", "").strip()
DAY = os.environ.get("DAY", "").strip()
DRY = os.environ.get("DRY", "").strip() == "1" or bool(DAY)
HITS, TRADES = "results/pearl_range_hits.csv", "results/pearl_trades.csv"
COLS = ["date", "time_et", "target", "side", "spx"]


def now():
    return dt.datetime.now(ET)


def both(t):
    return f"{t:%H:%M} ET ({(t.hour - 1) % 24:02d}:{t.minute:02d} CT)"


def pts(x):
    return f"{x:,.0f} pt{'' if round(x) == 1 else 's'}"


def money(x):
    return f"{'+' if x >= 0 else '-'}${abs(x):,.0f}"


def post(text):
    print(text + "\n")
    if DRY:
        return True
    if not HOOK:
        print("no PEARL_WEBHOOK_URL, not posted")
        return False
    try:
        r = requests.post(HOOK, json={"content": text[:1900]}, timeout=15)
        return r.status_code < 300
    except Exception as e:
        print("discord failed", type(e).__name__)
        return False


def yahoo(sym, interval, rng):
    """Candles, oldest first: (time ET, open, high, low, close)."""
    j = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}", params={"interval": interval, "range": rng},
                     headers={"User-Agent": "Mozilla/5.0"}, timeout=15).json()["chart"]["result"][0]
    q = j["indicators"]["quote"][0]
    return [(dt.datetime.fromtimestamp(t, ET), o, h, lw, c) for t, o, h, lw, c in
            zip(j.get("timestamp") or [], q["open"], q["high"], q["low"], q["close"]) if o and h and lw and c]


def last_before(sym, day):
    return [b for b in yahoo(sym, "1d", "1mo") if b[0].date() < day][-1]


def targets(day):
    """[(name, side, level)], nearest first on each side. The three closes must be from the same day."""
    spx, v1, v = (last_before(s, day) for s in ("%5EGSPC", "%5EVIX1D", "%5EVIX"))
    if len({x[0].date() for x in (spx, v1, v)}) != 1:
        raise ValueError(f"closes from different days: {[str(x[0].date()) for x in (spx, v1, v)]}")
    out = []
    for side, d in (("up", 1), ("down", -1)):
        out += sorted(((n, side, spx[4] * (1 + d * x[4] / 1587)) for n, x in (("VIX1D", v1), ("VIX", v))), key=lambda t: t[2] * d)
    return out


def spx_today(day):
    return [b for b in yahoo("%5EGSPC", "1m", "5d") if b[0].date() == day and dt.time(9, 30) <= b[0].time() < dt.time(16, 0)]


def first_hit(bars, side, level):
    return next((b[0] for b in bars if (b[2] >= level if side == "up" else b[3] <= level)), None)


def saved(day):
    if not os.path.exists(HITS):
        return []
    with open(HITS) as fh:
        return [r for r in csv.DictReader(fh) if r["date"] == str(day)]


def save(day, t, name, side, level):
    if DRY:
        return
    new = not os.path.exists(HITS)
    with open(HITS, "a", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(COLS)
        w.writerow([day, f"{t:%H:%M}", name, side, f"{level:.2f}"])
    for cmd in (["git", "add", HITS], ["git", "commit", "-m", "Pearl range target hit"], ["git", "pull", "--rebase"], ["git", "push"]):
        if subprocess.run(cmd).returncode:
            print("could not save the hit:", " ".join(cmd))
            return


def name_of(sym):
    return f"SPX {int(sym[-8:]) / 1000:g}{sym[-9]}"


def holding():
    """Pearl's open SPX contract, read only: 'SPX 7310C 15.20 (+769%)'. Empty when she has none or has no keys."""
    k, s = os.environ.get("PEARL_KEY_ID", "").strip(), os.environ.get("PEARL_SECRET_KEY", "").strip()
    if not (k and s):
        return ""
    try:
        ps = requests.get(f"{LIVE}/v2/positions", headers={"APCA-API-KEY-ID": k, "APCA-API-SECRET-KEY": s}, timeout=15).json()
        for p in ps if isinstance(ps, list) else []:
            if p.get("symbol", "").startswith("SPXW"):
                a, b = float(p["current_price"]), float(p["avg_entry_price"])
                return f"{name_of(p['symbol'])} {a:.2f} ({a / b * 100 - 100:+.0f}%)"
    except Exception as e:
        print("position not read", type(e).__name__)
    return ""


def hit_text(name, side, level, t, tg, hold):
    d = 1 if side == "up" else -1
    ahead = [x for x in tg if x[1] == side and (x[2] - level) * d > 0]
    s = [f"**PEARL TARGET HIT** · {both(t)}", f"{name} range {'high' if d > 0 else 'low'}: SPX {level:,.0f}"]
    if ahead:
        s.append(f"Next: {ahead[0][0]} range {'high' if d > 0 else 'low'} {ahead[0][2]:,.0f}")
    s.append(f"Pearl holds {hold}" if hold else "Pearl has no trade open")
    return "\n".join(s)


def watch():
    day = dt.date.fromisoformat(DAY) if DAY else now().date()
    if not DAY:
        n = now()
        if n.weekday() > 4 or not dt.time(9, 0) <= n.time() < dt.time(16, 0):
            print("not market hours, skipping")
            return
        end = dt.time(12, 50) if n.time() < dt.time(12, 0) else dt.time(16, 1)   # two runs cover the day, GitHub stops a job at 6 hours
    tg = targets(day)
    print("targets:", [(a, b, round(c, 2)) for a, b, c in tg])
    done = {(r["target"], r["side"]) for r in saved(day)}
    while True:
        try:
            bars = spx_today(day)
        except Exception as e:
            print("SPX read failed", type(e).__name__)
            bars = []
        if not DAY and not bars and now().time() > dt.time(10, 0):
            print("no SPX candles today, market closed or feed down")
            return
        if bars and not DAY and now() - bars[-1][0] > dt.timedelta(minutes=5) and now().time() < dt.time(15, 55):
            print("SPX feed is behind, last candle", bars[-1][0])
        new = [(first_hit(bars, s, lv), n, s, lv) for n, s, lv in tg if (n, s) not in done]
        for t, n, s, lv in sorted((x for x in new if x[0]), key=lambda x: x[0]):
            if post(hit_text(n, s, lv, t, tg, "" if DAY else holding())):
                done.add((n, s))
                save(day, t, n, s, lv)
        if DAY or now().time() >= end:
            return
        time.sleep(20)


def option_bars(sym, day):
    h = {"APCA-API-KEY-ID": os.environ.get("ALPACA_KEY_ID", "").strip(), "APCA-API-SECRET-KEY": os.environ.get("ALPACA_SECRET_KEY", "").strip()}
    j = requests.get(f"{DATA}/v1beta1/options/bars", headers=h, timeout=20, params={
        "symbols": sym, "timeframe": "1Min", "limit": 1000,
        "start": dt.datetime.combine(day, dt.time(9, 30), ET).isoformat(), "end": dt.datetime.combine(day, dt.time(16, 0), ET).isoformat()}).json()
    return [(dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(ET), b["h"], b["c"]) for b in (j.get("bars") or {}).get(sym) or []]


def report(bars=None, trades=None, opt=option_bars):
    day = dt.date.fromisoformat(DAY) if DAY else now().date()
    if not DAY and not DRY and not dt.time(16, 5) <= now().time() < dt.time(17, 20):
        print("not after the close, skipping")
        return
    bars = bars or spx_today(day)
    if not bars:
        print("no SPX candles today, no report")
        return
    tg = targets(day)
    hits = sorted(((first_hit(bars, s, lv), n, s, lv) for n, s, lv in tg if first_hit(bars, s, lv)), key=lambda x: x[0])
    if trades is None:
        trades = []
        if os.path.exists(TRADES):
            with open(TRADES) as fh:
                trades = [r for r in csv.DictReader(fh) if r["date"] == str(day)]
    head = f"{day:%a %b} {day.day}"
    card, rev = [f"**PEARL REPORT CARD · {head}**"], [f"**PEARL REVIEW · {head}**"]
    on = os.environ.get("PEARL_ON", "").strip() == "true"
    if trades:
        pl = [float(r["pl"]) for r in trades]
        card.append(f"{len(pl)} trade{'s' if len(pl) > 1 else ''}  |  {sum(x > 0 for x in pl)} win{'' if sum(x > 0 for x in pl) == 1 else 's'}  |  {money(sum(pl))}")
        top = max(trades, key=lambda r: float(r["best"]) / float(r["entry"]))
        card.append(f"Best while she held: {name_of(top['contract'])} {float(top['best']) / float(top['entry']) * 100 - 100:+,.0f}%")
    else:
        card.append("No trades" if on else "Pearl is off, no trades")
    card.append(f"Range targets hit: {len(hits)} of {len(tg)}")
    card += [f"• {n} {'high' if s == 'up' else 'low'} {lv:,.0f} at {both(t)}" for t, n, s, lv in hits]
    close = bars[-1][4]
    for t, n, s, lv in hits:
        d = 1 if s == "up" else -1
        after = [b for b in bars if b[0] >= t]
        far = max((b[2] - lv) if d > 0 else (lv - b[3]) for b in after)
        back = max((lv - b[3]) if d > 0 else (b[2] - lv) for b in after)
        end = (close - lv) * d
        rev.append(f"**{n} {'high' if d > 0 else 'low'} {lv:,.0f}**\nWent {pts(far)} past it, came back {pts(max(back, 0))} inside, "
                   f"closed {pts(abs(end))} {'past' if end >= 0 else 'inside'}")
    for r in trades:
        e, x = float(r["entry"]), float(r["exit"])
        s = [f"**{name_of(r['contract'])}** · {r['time_in']} to {r['time_out']} ET\nBought {e:.2f}, average sale {x:.2f} ({x / e * 100 - 100:+.0f}%), {money(float(r['pl']))}, out on: {r['reason']}"]
        try:
            ob = [b for b in opt(r["contract"], day) if f"{b[0]:%H:%M}" >= r["time_in"]]
            up = r["contract"][-9] == "C"
            for t, n, sd, lv in hits:
                at = [b for b in ob if b[0] >= t]
                if (sd == "up") == up and f"{t:%H:%M}" >= r["time_in"] and at:
                    s.append(f"At the {n} target: {at[0][2]:.2f} ({at[0][2] / e * 100 - 100:+,.0f}%)" + ("" if f"{t:%H:%M}" <= r["time_out"] else ", after she was out"))
            if ob:
                top = max(ob, key=lambda b: b[1])
                s.append(f"Best of the day: {top[1]:.2f} ({top[1] / e * 100 - 100:+,.0f}%) at {both(top[0])}")
        except Exception as ex:
            print("option prices not read", type(ex).__name__)
        rev.append("\n".join(s))
    if len(rev) == 1:
        rev.append("No range target was hit and Pearl had no trades")
    post("\n".join(card))
    post("\n\n".join(rev))


if __name__ == "__main__":
    {"watch": watch, "report": report}[sys.argv[1]]()
