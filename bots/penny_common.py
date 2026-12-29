"""Shared pieces for Penny's watcher bots (ORB and stall). Alpaca PAPER only.

One copy of: time helpers, Discord posting, the SPX/SPY ratio, contract picking, paper orders,
starting Penny's manager and handing a setup to Pearl. Pearl (live) keeps her own code on purpose.
"""
import datetime as dt
import os
import sys
import time
from zoneinfo import ZoneInfo

import requests

ET = ZoneInfo("America/New_York")
TRADE = "https://paper-api.alpaca.markets"   # PAPER endpoint only. Never change it.
DATA = "https://data.alpaca.markets"
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
HOOK = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
GH = os.environ.get("GH_TOKEN", "").strip()
REPO = os.environ.get("GITHUB_REPOSITORY", "thetrinmillenia/belle-backtest")
REPLAY = os.environ.get("REPLAY", "").strip()   # test: YYYY-MM-DD, replays that day bar by bar, no orders
DRY = os.environ.get("DRY") == "1" or bool(REPLAY)
FORCE = os.environ.get("FORCE") == "1" or bool(REPLAY)


def now():
    return dt.datetime.now(ET)


def post(text):
    print(text)
    if REPLAY:
        return   # test runs print to the GitHub log only, nothing goes to Discord (Titi, Oct 25)
    if HOOK:
        try:
            requests.post(HOOK, json={"content": text[:1900]}, timeout=10)
        except Exception as e:
            print("discord failed", e)


def et(ts):
    return dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(ET)


def ct(m):
    return f"{(m // 60 - 1) % 24:02d}:{m % 60:02d}"


def hm(m):
    return f"{m // 60:02d}:{m % 60:02d}"


def market_day(start_hour, name):
    """The trading day to work on. Live runs only start in their ET hour on a weekday (two UTC start times
    cover daylight saving, the extra one exits here). Exits when the market is closed."""
    n0 = now()
    if not FORCE and not (n0.weekday() < 5 and n0.hour == start_hour):
        print(f"{name}: not the {start_hour:02d}:00 ET hour on a weekday, skipping")
        sys.exit(0)
    day = dt.date.fromisoformat(REPLAY) if REPLAY else n0.date()
    cal = requests.get(f"{TRADE}/v2/calendar", headers=H, params={"start": str(day), "end": str(day)}, timeout=15).json()
    if not cal or cal[0].get("date") != str(day):
        print("market closed today")
        sys.exit(0)
    return day


def spy_bars(day):
    start = dt.datetime.combine(day, dt.time(9, 30), ET)
    end = dt.datetime.combine(day, dt.time(16, 0), ET)
    b = requests.get(f"{DATA}/v2/stocks/SPY/bars", headers=H, timeout=15,
                     params={"timeframe": "5Min", "start": start.isoformat(), "end": end.isoformat(), "feed": "iex",
                             "limit": 1000}).json().get("bars") or []
    out = []
    for x in b:
        t = et(x["t"])
        out.append({"m": t.hour * 60 + t.minute, "o": x["o"], "h": x["h"], "l": x["l"], "c": x["c"], "v": x.get("v", 0)})
    return out


def _daily_spy(day):
    return requests.get(f"{DATA}/v2/stocks/SPY/bars", headers=H, timeout=15,
                        params={"timeframe": "1Day", "start": str(day - dt.timedelta(days=10)), "end": str(day - dt.timedelta(days=1)),
                                "feed": "sip"}).json().get("bars") or []


def spx_ratio(day):
    """SPX / SPY ratio from the prior day's closes (Yahoo ^GSPC and Alpaca SPY), so it is right before the open
    and in replays. Fallback 10.03."""
    try:
        r = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/%5EGSPC", params={"interval": "1d", "range": "3mo"},
                         headers={"User-Agent": "Mozilla/5.0"}, timeout=15).json()["chart"]["result"][0]
        spx = {dt.datetime.fromtimestamp(t, ET).date(): c for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c}
        for b in reversed(_daily_spy(day)):
            k = et(b["t"]).date()
            if k in spx and 9.5 < spx[k] / b["c"] < 10.5:
                return spx[k] / b["c"]
    except Exception as e:
        print("ratio fallback", e)
    return 10.03


def pdc_spy(day):
    try:
        d = _daily_spy(day)
        return d[-1]["c"] if d else None
    except Exception:
        return None


def occ(day, root, cp, k):
    return f"{root}{day:%y%m%d}{cp}{int(round(k * 1000)):08d}"


def quotes(syms):
    return requests.get(f"{DATA}/v1beta1/options/quotes/latest", headers=H, timeout=15,
                        params={"symbols": ",".join(syms), "feed": "indicative"}).json().get("quotes") or {}


def pick(day, root, cp, px, lo, hi, step):
    """Closest strike to the money whose ask is inside [lo, hi], walking out of the money."""
    base = (int(px // step) * step) if cp == "P" else (int(px // step) * step + step)
    ks = [base - i * step if cp == "P" else base + i * step for i in range(60)]   # Dec 16 (Titi): "I need BOTH for every trade". Was 12 strikes (60 SPX points), so ORB found no SPX contract in budget on Dec 9, 10, 11, 14, 15 and 16
    syms = [occ(day, root, cp, k) for k in ks]
    q = quotes(syms)
    near = None   # Nov 5 (Titi): never skip for price. The quote closest to the band is bought when nothing fits
    for k, s in zip(ks, syms):
        a = (q.get(s) or {}).get("ap")
        if not a:
            continue
        d = a - hi if a > hi else (lo - a if a < lo else 0)
        if near is None or d < near[0]:
            near = (d, {"sym": s, "k": k, "ask": a})
        if a > hi:
            continue
        if a < lo:
            break   # further out is only cheaper
        return {"sym": s, "k": k, "ask": a}
    # Dec 29 (Titi): contracts in the band were there but skipped. Nothing further out fits: walk closer to the money, up to 10 strikes
    ks = [base + i * step if cp == "P" else base - i * step for i in range(1, 11)]
    syms = [occ(day, root, cp, k) for k in ks]
    q, got = quotes(syms), None
    for k, s in zip(ks, syms):
        a = (q.get(s) or {}).get("ap")
        if not a or a < lo:
            continue
        if a > hi:
            break
        got = {"sym": s, "k": k, "ask": a}
        if root != "SPY":
            break   # SPY keeps going to the price nearest the top of the band (about $150 to $200 for three)
    if got:
        return got
    return None   # Nov 6 (Titi): stay inside the price band, the outside-band fallback is removed


def tick(p, root):
    if root == "SPY":
        return round(p + 0.004, 2)
    return round(-(-p // 0.05) * 0.05, 2) if p < 3 else round(-(-p // 0.10) * 0.10, 2)


def buy(bot, sym, qty, lim, tag):
    o = requests.post(f"{TRADE}/v2/orders", headers=H, timeout=10,
                      json={"symbol": sym, "qty": str(qty), "side": "buy", "type": "limit", "limit_price": f"{lim:.2f}",
                            "time_in_force": "day", "client_order_id": f"penny-{bot}-{tag}-{int(time.time() * 1000)}"}).json()
    return o.get("id")


def _start(workflow, inputs):
    return requests.post(f"https://api.github.com/repos/{REPO}/actions/workflows/{workflow}/dispatches", timeout=15,
                         headers={"Authorization": f"Bearer {GH}", "Accept": "application/vnd.github+json"},
                         json={"ref": "main", "inputs": inputs})


def dispatch(bot, order_id, sym, label, side, spy_stop, spy_t1, why, spy_t2=None, spy_t3=None):
    """Start Penny's manager for a filled paper order."""
    if not GH:
        post(f"{bot.upper()}: no GitHub token, the Penny manager was not started. Check the trade in Alpaca.")
        return
    inputs = {"order_id": order_id, "symbol": sym, "label": label, "side": side,
              "spy_stop": f"{spy_stop:.2f}", "spy_t1": f"{spy_t1:.2f}", "why": why[:200]}
    if spy_t2 and not spy_t3:   # Dec 15 night: Target 2 for the hit posts
        inputs["spy_t2"] = f"{spy_t2:.2f}"
    if spy_t3:
        inputs.update({"spy_t2": f"{spy_t2:.2f}", "spy_t3": f"{spy_t3:.2f}"})
    r = _start("belle-manage.yml", inputs)
    print("dispatch", r.status_code, r.text[:200])


def pearl_go(source, side, spy_stop, spy_t3, why):
    """Hand a setup to Pearl (LIVE). Pearl checks PEARL_ON and all her own rules."""
    if not GH:
        return
    r = _start("pearl.yml", {"side": side, "source": source, "spy_stop": f"{spy_stop:.2f}", "spy_t3": f"{spy_t3:.2f}",
                             "why": why[:200], "sent": str(int(time.time()))})
    print("pearl dispatch", r.status_code)


def already_traded(bot, day):
    """True when Penny already bought for this bot today (client order id penny-BOT-...), so a second start of the
    same bot can never trade the same setup twice."""
    try:
        start = dt.datetime.combine(day, dt.time(0, 0), ET).isoformat()
        orders = requests.get(f"{TRADE}/v2/orders", headers=H, timeout=15,
                              params={"status": "all", "after": start, "limit": 500}).json()
        return any(str(o.get("client_order_id", "")).startswith(f"penny-{bot}-") for o in orders if isinstance(o, dict))
    except Exception as e:
        print("order check failed", e)
        return False


def holding():
    try:
        pos = requests.get(f"{TRADE}/v2/positions", headers=H, timeout=10).json()
        return [p["symbol"] for p in pos if len(p.get("symbol", "")) > 15]
    except Exception:
        return []


def w1_loss_streak(day):
    """Range day guard (Oct 29): how many Window 1 (10:00 to 12:30 ET) trades in a row lost today, counting back
    from the last closed one. Buys of the same side within 5 minutes are one trade (SPX + SPY). 2 or more = Penny waits
    for Window 3. Backtest Oct 16 to 29: only Oct 29 triggered, saved $426, blocked no winner."""
    try:
        start = dt.datetime.combine(day, dt.time(0, 0), ET).isoformat()
        od = requests.get(f"{TRADE}/v2/orders", headers=H, timeout=15,
                          params={"status": "closed", "after": start, "direction": "asc", "limit": 500}).json()
        od = sorted([o for o in od if isinstance(o, dict) and o.get("filled_at") and len(o.get("symbol", "")) > 15],
                    key=lambda o: o["filled_at"])
        lots, groups = {}, []
        for o in od:
            s, q, p = o["symbol"], float(o["filled_qty"]), float(o["filled_avg_price"])
            t = et(o["filled_at"])
            if o["side"] == "buy":
                g = next((g for g in reversed(groups) if g["cp"] == s[-9] and (t - g["t"]).total_seconds() < 300), None)
                if not g:
                    g = {"t": t, "cp": s[-9], "pl": 0.0, "open": 0.0}
                    groups.append(g)
                g["open"] += q
                lots.setdefault(s, []).append([q, p, g])
            else:
                while q > 0 and lots.get(s):
                    lot = lots[s][0]
                    m = min(q, lot[0])
                    lot[2]["pl"] += m * (p - lot[1]) * 100
                    lot[2]["open"] -= m
                    lot[0] -= m
                    q -= m
                    if lot[0] <= 0:
                        lots[s].pop(0)
        streak = 0
        for g in groups:
            if not (600 <= g["t"].hour * 60 + g["t"].minute <= 750) or g["open"] > 0:
                continue
            streak = streak + 1 if g["pl"] < 0 else 0
        return streak
    except Exception as e:
        print("loss streak check failed", e)
        return 0


def sweep_setup(day, d, spy_now=None):
    """Dec 14 (Titi): "after PDH ETH and RTH are swept or wicked at the highs, we hold and target PDL until it is hit"
    (calls: PDL ETH and RTH swept, target PDH). Read on ES (Yahoo ES=F 5m with extended hours).
    PDH RTH = prior day 09:30-16:00 ET high, PDH ETH = prior Globex session (18:00 the day before to 17:00) high.
    Swept = today's RTH high reached both (within 1 point, a wick counts) and ES is back under them now.
    Returns None, or {"target": SPY level, "bad": SPY level (back past the sweep extreme = setup failed), "txt": ...}."""
    try:
        # the contract TradingView's ES1! shows: the quarterly contract that has not expired yet (3rd Friday)
        exp = None
        for y in (day.year, day.year + 1):
            for mo in (3, 6, 9, 12):
                f = dt.date(y, mo, 15); f += dt.timedelta(days=(4 - f.weekday()) % 7)   # 3rd Friday
                if f >= day and exp is None:
                    exp = (y, mo)
        sym = f"ES{'HMUZ'[(exp[1] // 3) - 1]}{exp[0] % 100:02d}.CME"
        j = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}", timeout=15,
                         params={"interval": "5m", "range": "5d", "includePrePost": "true"},
                         headers={"User-Agent": "Mozilla/5.0"}).json()["chart"]["result"][0]
        q = j["indicators"]["quote"][0]
        B = [(dt.datetime.fromtimestamp(t, ET), h, l, c) for t, h, l, c in zip(j["timestamp"], q["high"], q["low"], q["close"]) if h and l and c]
        prev = max(b[0].date() for b in B if b[0].date() < day and dt.time(9, 30) <= b[0].time() < dt.time(16, 0))
        pprev = prev - dt.timedelta(days=3 if prev.weekday() == 0 else 1)
        rth = [b for b in B if b[0].date() == prev and dt.time(9, 30) <= b[0].time() < dt.time(16, 0)]
        eth = [b for b in B if dt.datetime.combine(pprev, dt.time(18), ET) <= b[0] < dt.datetime.combine(prev, dt.time(17), ET)]
        today = [b for b in B if b[0].date() == day and dt.time(9, 30) <= b[0].time() < dt.time(16, 0)]
        if not (rth and eth and today):
            return None
        es_now = today[-1][3]
        if d == -1:
            lv_r, lv_e = max(b[1] for b in rth), max(b[1] for b in eth)
            ext = max(b[1] for b in today)
            ok = ext >= max(lv_r, lv_e) - 1.0 and es_now < max(lv_r, lv_e)
            tgt = min(b[2] for b in rth)   # PDL (RTH)
            names = ("PDH RTH", "PDH ETH", "PDL")
        else:
            lv_r, lv_e = min(b[2] for b in rth), min(b[2] for b in eth)
            ext = min(b[2] for b in today)
            ok = ext <= min(lv_r, lv_e) + 1.0 and es_now > min(lv_r, lv_e)
            tgt = max(b[1] for b in rth)   # PDH (RTH)
            names = ("PDL RTH", "PDL ETH", "PDH")
        if not ok:
            return None
        r = es_now / spy_now if spy_now else 10.0
        return {"target": tgt / r, "bad": (ext - d * 1.0) / r,
                "txt": f"{names[0]} {lv_r:.2f} and {names[1]} {lv_e:.2f} swept (ES {ext:.2f}), target {names[2]} ES {tgt:.2f}"}
    except Exception as e:
        print("sweep_setup failed", e)
        return None



def trade_hook(sym):
    """Dec 14 (Titi): SPX posts to #spx-trades, SPY to #spy-trades once those webhooks exist; else the usual channel."""
    k = "SPX_WEBHOOK_URL" if str(sym).startswith("SPXW") else "SPY_WEBHOOK_URL"
    return os.environ.get(k, "").strip() or os.environ.get("DISCORD_WEBHOOK_URL", "").strip()


def trade_post(sym, text):
    print(text, flush=True)
    h = trade_hook(sym)
    if h and not REPLAY:
        try:
            requests.post(h, json={"content": text[:1900]}, timeout=10)
        except Exception:
            pass


def contract_name(sym):
    """Dec 14 (Titi): SPXW261214P07030000 -> SPX 7030P, SPY261214P00705000 -> SPY 705P."""
    sym = str(sym)
    root = "SPX" if sym.startswith("SPXW") else "SPY"
    try:
        return f"{root} {int(sym[-8:]) / 1000:g}{sym[-9]}"
    except Exception:
        return root


def _money(v):
    return "$" + f"{v:.2f}".lstrip("0") if v < 1 else f"${v:.2f}"


def exit_text(head, entry, exitp, why, eod=False, avg=False):
    """Dec 15 night (Titi, approved): the ALL OUT post, one idea per line with a blank line between.
    head starts with the contract (SPX 6910P ...). avg=True when part of it was sold earlier."""
    pct = (exitp / entry - 1) * 100
    k = " ".join(str(head).split()[:2])
    closed, at = "out by the close" in why, f"{now():%H:%M}"   # Titi: we hold to 15:59, not to the close
    w = why[:1].upper() + why[1:]
    if pct > 0:
        last = (f"Held to {at} ET. That is the EOD lotto." if eod else f"Held to {at} ET.") if closed else f"{w}."
        rows = ["ALL OUT 💰", f"{k} @ {_money(exitp)}{' avg' if avg else ''}", f"UP +{pct:,.0f}% from {_money(entry)}", last]
    else:
        last = f"Out at {at} ET" if closed else w
        rows = ["ALL OUT", f"{k} @ {_money(exitp)}{' avg' if avg else ''}", f"{pct:,.0f}% from {_money(entry)}", f"{last}. Small size, next trade."]
    return "\n\n".join(rows + ["@everyone"])


PROGRESS_MS = (20, 50, 80, 100, 150, 200) + tuple(range(300, 5001, 100))   # Dec 15 (Titi, approved): +20/50/80/100/150/200, then every whole 100%


def progress_text(sym, side, px, k):
    """Dec 15 night (Titi): $3.46 HERE ON SPX PUTS / UP +123% ☢️ / @everyone, then a blank line and the contract with its price."""
    c = contract_name(sym)
    w = side if side in ("CALLS", "PUTS") else ("CALLS" if c.endswith("C") else "PUTS")
    return f"{_money(px)} HERE ON {c.split()[0]} {w}\nUP +{k:.0f}% {'☢️' if k >= 100 else '🔥'}\n@everyone\n\n{c} {_money(px)}"


def trim_text(sym, sold, qty, px, left):
    """Dec 17 (Titi, approved): the trim post, tight lines, the contract at the bottom."""
    return f"TRIMMING 🚨\n{sold}/{qty} SOLD @ {_money(px)}\n{left} left, {'they ride' if left > 1 else 'the last one rides'}\n@everyone\n\n{contract_name(sym)}"


LOTTO = "EOD LOTTO: small size, only money you're OK losing. No stop."   # Dec 15 night (Titi): the one EOD line, used everywhere


def entry_text(day, root, k, side, lim, bullets, plan, nofill="No fill"):
    """Dec 15 night (Titi): every bot's entry post looks like Belle's."""
    m = _money(lim) + " Entry" if lim else nofill
    # Dec 28 (Titi): spaced like #belle-drafts: the contract block, the bullets, then the plan
    top = "\n".join([f"${root}", f"${k:g} {side}", f"EXPIRATION {day.month}/{day.day}/{day.year}", m, "@everyone"])
    return "\n\n".join(x for x in (top, "\n".join(f"• {b}" for b in bullets), plan) if x)
