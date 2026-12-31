"""MAX, the position manager (Titi, Dec 15 2026: "he manages positions for MAX gains"). Alpaca PAPER account only.
Max owns every exit on Penny's positions (Sage only backs up the 15:59 sale). Current rules: the MORNING RULES and
EOD LOTTO blocks below; the notes that follow are history.

Was: PENNY trade manager.

Started by the Penny relay after each entry (one run per contract). It waits for the fill, then:
  - step stop (Titi, Oct 20): +20% raises the stop to -20%, +40% moves it to breakeven
  - posts +20%, +50% (take partial), +100% (stop locks +70%, then steps up every +10%), Target 1 hit
  - exits on: Belle's stop (SPY level), a 43% loss of premium (starting stop, Titi Oct 20), the trail, or 15:59 ET (never later, Titi Oct 25)
  - EOD trades (Window 3, label EOD): no 5 minute scalp timer, tight trail (20% below the best from +30%,
    15% from +100%), sell 1 SPY at Target 1, hold the rest to 15:59 for the $100 to $1,000 run
  - unfilled orders: the limit stays working (pullback to the entry price or better, never chase) up to 10 min,
    canceled at once if SPY hits Belle's stop
  - after a breakeven or 43% stop exit: if SPY breaks the move's high/low within 30 min with Belle's stop intact,
    Window 1 re-enters once by itself; every other window posts a REENTER note (Titi, Oct 19)
  - trail after +50%: 30% below the best price, never giving back more than $50
  - after +100%: trail 20% below the best price, never below +50%
  - after +200%: trail 15% below the best price, never below +100%
  - if Belle fires the other side while this is open: stop tightens to 10% under the current price
Every message is short. The trade is saved to results/paper_trades.csv for Nora.
"""
import csv
import math
import os
import sys
import time
import datetime as dt
from zoneinfo import ZoneInfo

import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import es_data  # noqa: E402  Dec 31: ES candles that always load
import tp_levels  # noqa: E402  Dec 31 (Titi): the locked TP1 to TP5 and the big trend
from penny_common import w1_loss_streak, sweep_setup, trade_post, exit_text, progress_text, contract_name, trim_text, PROGRESS_MS, spx_ratio as _spx_ratio  # noqa: E402  range day guard (Oct 29)

ET = ZoneInfo("America/New_York")
TRADE = "https://paper-api.alpaca.markets"  # PAPER endpoint only
DATA = "https://data.alpaca.markets"
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
HOOK = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
ORDER_ID = os.environ["ORDER_ID"]
SYM = os.environ["SYMBOL"]
LABEL = os.environ.get("LABEL") or SYM
SIDE = os.environ.get("SIDE", "CALLS")
DIR = 1 if SIDE == "CALLS" else -1


def num(name):
    try:
        return float(os.environ.get(name, ""))
    except ValueError:
        return None


SPY_STOP = num("SPY_STOP")
SPY_T1 = num("SPY_T1")
SPY_T2 = num("SPY_T2")
SPY_T3 = num("SPY_T3")
# fib targets (Titi, Oct 25): SPY trims 1 at -0.27 and 1 at -0.62, everything out at -1. SPX holds to -1.
FIB = SPY_T1 is not None and SPY_T2 is not None and SPY_T3 is not None


def post(text):
    print(text, flush=True)
    if HOOK:
        try:
            requests.post(HOOK, json={"content": text[:1900]}, timeout=10)
        except Exception:
            pass


DRAFT = os.environ.get("STUDENT_WEBHOOK_URL", "").strip()
DRAFT_ON = False   # Window 1 SPY only, set after the fill
DRAFT_MS = PROGRESS_MS   # Dec 15 (Titi, approved): same % schedule as the trade channels


def draft(text):
    """BELLE DRAFTS (Titi, Oct 21): Window 1 SPY posts in Titi's voice, to her private #belle-drafts channel.
    She copies them into the community. @everyone is in the text but does not ping in the private channel."""
    # Nov 12 (Titi): Windows 3 and 4 post the SPX trade the same way (same words, SPX in place of SPY)
    if not (DRAFT and DRAFT_ON and ((LABEL.startswith("SPY") and (WIN1 or LATE)) or (LABEL.startswith("SPX") and not WIN1))):   # Dec 14 (Titi): EOD SPY drafts too
        return
    if LABEL.startswith("SPX"):
        text = text.replace("SPY", "SPX")
    try:
        requests.post(DRAFT, json={"content": text[:1900], "allowed_mentions": {"parse": []}}, timeout=10)
    except Exception:
        pass


def money(p):
    return f"${p:.2f}".replace("$0.", "$.")


def now():
    return dt.datetime.now(ET)


def opposite_alert_since(t0):
    """Belle fired the other side after this entry (relay flip watchlist, or an opposite penny- order)."""
    try:
        r = requests.get(f"{TRADE}/v2/orders", headers=H, timeout=10,
                         params={"status": "all", "after": t0, "limit": 50, "direction": "desc"}).json()
    except Exception:
        return False
    my_cp = SYM[-9]
    # the relay skips the new trade and leaves an empty watchlist named penny-flip-<C|P>-<ms>
    try:
        wl = requests.get(f"{TRADE}/v2/watchlists", headers=H, timeout=10).json()
        for w in wl if isinstance(wl, list) else []:
            nm = w.get("name") or ""
            if nm.startswith("penny-flip-") and len(nm) > 11 and nm[11] != my_cp and (w.get("created_at") or "") > t0:
                return True
    except Exception:
        pass
    for o in r if isinstance(r, list) else []:
        cid = o.get("client_order_id") or ""
        sym = o.get("symbol") or ""
        # Dec 31: buys only. A stop order moved on an older trade of the other side is not a flip
        if o.get("side") == "buy" and cid.startswith("penny-") and len(sym) > 9 and sym[-9] in "CP" and sym[-9] != my_cp:
            return True
    return False


EXIT_MIN = 959   # Nov 30 (Titi): every trade is out by 15:59 ET (was 15:57 since Nov 6; the Nov 30 7360P ran +800% from 15:55 to 15:59). Nov 6: out by 15:57 ET (was 15:59, Oct 25). The last spike comes 15:50 to 15:55 and fades by the close
# Nov 25 (Titi): half days. The close time comes from Alpaca's calendar; everything is out 5 minutes before it (12:55 ET on a 13:00 close)
CLOSE = 960
try:
    _cal = requests.get(f"{TRADE}/v2/calendar", headers=H, timeout=15,
                        params={"start": str(dt.datetime.now(ZoneInfo("America/New_York")).date()), "end": str(dt.datetime.now(ZoneInfo("America/New_York")).date())}).json()
    if _cal and _cal[0].get("close"):
        CLOSE = int(_cal[0]["close"][:2]) * 60 + int(_cal[0]["close"][3:5])
except Exception:
    CLOSE = 960
EXIT_MIN = min(EXIT_MIN, CLOSE - 1)   # Nov 30 (Titi): out 1 minute before the close (15:59, 12:59 on a half day)
LATE_OUT = min(959, CLOSE - 1)   # Dec 15 (Titi): after 13:30 everything (SPX and SPY) holds to 15:59. No 15:44 SPY sale; if Alpaca auto-sells an at-risk SPY after 15:45, that sale stands
LAST10 = CLOSE - 10
EOD = "EOD" in LABEL or "SCALP" in LABEL
CT = LABEL.endswith(" CT")   # Nov 25 (Titi): against the daily trend = scalp, take profit +30%, stop -30%
# STALL break on SPX (Titi, Oct 21): hold, no trims, patience pays. Belle's SPY stop, a 60% floor, out at the target
# (50% of the day's swing); after +100% trail 40% below the best. No step stop, breakeven or $50 trail cap.
HOLD = "STALL" in LABEL and LABEL.startswith("SPX") and False   # Nov 3 (Titi): every SPX trade uses Pearl's exit (TIER)


def opt_ask():
    r = requests.get(f"{DATA}/v1beta1/options/quotes/latest", params={"symbols": SYM, "feed": "indicative"}, headers=H, timeout=10).json()
    return ((r.get("quotes") or {}).get(SYM) or {}).get("ap")


def buy(q, lim):
    o = requests.post(f"{TRADE}/v2/orders", headers=H, timeout=10,
                      json={"symbol": SYM, "qty": str(q), "side": "buy", "type": "limit", "limit_price": f"{lim:.2f}",
                            "time_in_force": "day", "client_order_id": f"penny-re-{int(time.time()*1000)}"}).json()
    return o.get("id")


def pos_open():
    """False once the position is gone (Titi closed it with /out or /lockout, Nov 3)."""
    try:
        return requests.get(f"{TRADE}/v2/positions/{SYM}", headers=H, timeout=10).status_code != 404
    except Exception:
        return True


def last_sell_fill():
    try:
        od = requests.get(f"{TRADE}/v2/orders", headers=H, timeout=10,
                          params={"status": "closed", "symbols": SYM, "side": "sell", "direction": "desc", "limit": 10}).json()
        for x in od if isinstance(od, list) else []:
            if x.get("filled_avg_price"):
                return float(x["filled_avg_price"])
    except Exception:
        pass
    return None


def stop_sold():
    """(price, stop) when the newest sale of this contract was a stop order, else None (Dec 16: a stop that filled while it was
    being moved was read as "closed by hand", so SPX got no re-entry watch while SPY did)."""
    try:
        od = requests.get(f"{TRADE}/v2/orders", headers=H, timeout=10,
                          params={"status": "closed", "symbols": SYM, "side": "sell", "direction": "desc", "limit": 10}).json()
        f = sorted((x for x in od if x.get("filled_avg_price") and x.get("filled_at")), key=lambda x: x["filled_at"])
        if f and f[-1].get("type") == "stop":
            return float(f[-1]["filled_avg_price"]), float(f[-1]["stop_price"])
    except Exception as e:
        print("stop check failed", e)
    return None


def get_order(oid):
    for _i in range(4):   # Dec 17: one Alpaca timeout crashed the SPY 715C manager at +200%. Try again instead
        try:
            return requests.get(f"{TRADE}/v2/orders/{oid}", headers=H, timeout=10).json()
        except Exception as e:
            print("order check failed, trying again", type(e).__name__)
            time.sleep(2)
    return {}


def opt_bid():
    r = requests.get(f"{DATA}/v1beta1/options/quotes/latest", params={"symbols": SYM, "feed": "indicative"}, headers=H, timeout=10).json()
    return ((r.get("quotes") or {}).get(SYM) or {}).get("bp")


def spy_price():
    r = requests.get(f"{DATA}/v2/stocks/SPY/trades/latest", params={"feed": "iex"}, headers=H, timeout=10).json()
    return (r.get("trade") or {}).get("p")


def major_levels(direction):
    """Major SPY levels ahead of the trade (Titi, Nov 2): PDH, PDL, prior week high, low and 50%. Nearest first."""
    try:
        b = requests.get(f"{DATA}/v2/stocks/SPY/bars", headers=H, timeout=10,
                         params={"timeframe": "1Day", "feed": "sip", "start": str(dt.datetime.now(ET).date() - dt.timedelta(days=25)), "limit": 100}).json().get("bars") or []
        today = dt.datetime.now(ET).date()
        days = [(dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00")).astimezone(ET).date(), x) for x in b]
        days = [(d, x) for d, x in days if d < today]
        lv = {}
        if days:
            lv["PDH"], lv["PDL"] = days[-1][1]["h"], days[-1][1]["l"]
        wk = today.isocalendar()[:2]
        prev = [d.isocalendar()[:2] for d, _ in days if d.isocalendar()[:2] < wk]
        if prev:
            xs = [x for d, x in days if d.isocalendar()[:2] == max(prev)]
            hi, lo = max(x["h"] for x in xs), min(x["l"] for x in xs)
            lv["PWH"], lv["PWL"], lv["PW50"] = hi, lo, (hi + lo) / 2
        r = requests.get(f"{DATA}/v2/stocks/SPY/trades/latest", params={"feed": "iex"}, headers=H, timeout=10).json()
        px = (r.get("trade") or {}).get("p")
        if not px:
            return []
        return sorted([(k, v) for k, v in lv.items() if (v - px) * direction > 0.03], key=lambda kv: abs(kv[1] - px))
    except Exception as e:
        print("major levels failed", e)
        return []


def mss(g):
    """Market structure: a candle closes through the last swing (2 candles each side). Returns 1, -1 or None."""
    sh = sl = tr = None
    for j in range(len(g)):
        i = j - 2
        if i >= 2:
            if g[i][0] > max(g[i - 2][0], g[i - 1][0], g[i + 1][0], g[i + 2][0]):
                sh = g[i][0]
            if g[i][1] < min(g[i - 2][1], g[i - 1][1], g[i + 1][1], g[i + 2][1]):
                sl = g[i][1]
        if sl is not None and g[j][2] < sl and tr != -1:
            tr = -1
        elif sh is not None and g[j][2] > sh and tr != 1:
            tr = 1
    return tr


def trend_day(direction):
    """Same as Pearl (Titi, Nov 3): a trend day when the Daily, 4H and 1H structure all agree with the trade."""
    try:
        start = (dt.datetime.now(ET) - dt.timedelta(days=45)).astimezone(dt.timezone.utc).isoformat()
        rows, tok = [], None
        while True:
            p = {"timeframe": "5Min", "feed": "iex", "start": start, "limit": 10000}
            if tok:
                p["page_token"] = tok
            j = requests.get(f"{DATA}/v2/stocks/SPY/bars", headers=H, timeout=15, params=p).json()
            for x in j.get("bars") or []:
                t = dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00")).astimezone(ET)
                if dt.time(9, 30) <= t.time() < dt.time(16, 0) and t + dt.timedelta(minutes=5) <= dt.datetime.now(ET):
                    rows.append((t, x["h"], x["l"], x["c"]))
            tok = j.get("next_page_token")
            if not tok:
                break
        today = dt.datetime.now(ET).date()
        groups, days = {}, {}
        for t, h, l, c in rows:
            for size in (60, 240):
                k = (size, t.date(), (t.hour * 60 + t.minute - 570) // size)
                g = groups.get(k)
                groups[k] = [h, l, c] if g is None else [max(g[0], h), min(g[1], l), c]
            if t.date() < today:
                g = days.get(t.date())
                days[t.date()] = [h, l, c] if g is None else [max(g[0], h), min(g[1], l), c]
        trends = [mss([days[k] for k in sorted(days)]),
                  mss([v for k, v in sorted(groups.items()) if k[0] == 240]),
                  mss([v for k, v in sorted(groups.items()) if k[0] == 60])]
        print("trend Daily, 4H, 1H:", trends)
        return all(x == direction for x in trends)
    except Exception as e:
        print("trend check failed", e)
        return False


def ema200_side():
    """+1 when the last closed 5m ES close is above its 200 EMA, -1 when below. ES like Titi's chart (Nov 3), SPY as the fallback."""
    try:
        r = es_data.chart("ES=F", "5m", "5d")
        now_s = time.time()
        vals = [c for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c is not None and t + 300 <= now_s]
        if len(vals) < 200:
            raise ValueError("not enough ES bars")
        k, m = 2 / 201, None
        for v in vals:
            m = v if m is None else v * k + m * (1 - k)
        return 1 if vals[-1] > m else -1
    except Exception as e:
        print("ES 200 EMA failed, using SPY", e)
        return spy_ema200_side()


def spy_ema200_side():
    """+1 when the last closed 5m SPY close is above its 200 EMA, -1 when below (Titi, Nov 2)."""
    try:
        start = (dt.datetime.now(ET) - dt.timedelta(days=7)).astimezone(dt.timezone.utc).isoformat()
        b = requests.get(f"{DATA}/v2/stocks/SPY/bars", headers=H, timeout=10,
                         params={"timeframe": "5Min", "feed": "iex", "start": start, "limit": 10000}).json().get("bars") or []
        cl = []
        for x in b:
            t = dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00")).astimezone(ET)
            if dt.time(9, 30) <= t.time() < dt.time(16, 0) and t + dt.timedelta(minutes=5) <= dt.datetime.now(ET):
                cl.append(x["c"])
        if len(cl) < 200:
            return None
        k, m = 2 / 201, None
        for v in cl:
            m = v if m is None else v * k + m * (1 - k)
        return 1 if cl[-1] > m else -1
    except Exception as e:
        print("200 EMA failed", e)
        return None


def irl_broken():
    """Morning runner rule (Oct 30): the 3m IRL. Latest confirmed 3 minute swing on SPY (2 candles each side):
    the swing high for puts, the swing low for calls. Broken = SPY trades through it (a wick counts).
    Backtest Oct 16 to 30, morning SPX trades: +$2,828 vs +$2,174 with the old trail. No swing yet = treated as broken."""
    try:
        start = now().replace(hour=9, minute=30, second=0, microsecond=0)
        b = requests.get(f"{DATA}/v2/stocks/SPY/bars", headers=H, timeout=10,
                         params={"timeframe": "1Min", "start": start.isoformat(), "feed": "iex", "limit": 1000}).json().get("bars") or []
        bars3 = []
        for x in b:
            t = dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00")).astimezone(ET)
            k = (t.hour * 60 + t.minute - 570) // 3
            if bars3 and bars3[-1]["k"] == k:
                bars3[-1]["h"] = max(bars3[-1]["h"], x["h"])
                bars3[-1]["l"] = min(bars3[-1]["l"], x["l"])
            else:
                bars3.append({"k": k, "h": x["h"], "l": x["l"]})
        done = bars3[:-1]   # the current 3m candle is still open
        swing = None
        for i in range(2, len(done) - 2):
            w = done[i - 2:i + 3]
            if DIR == -1 and done[i]["h"] == max(c["h"] for c in w) and sum(1 for c in w if c["h"] == done[i]["h"]) == 1:
                swing = done[i]["h"]
            if DIR == 1 and done[i]["l"] == min(c["l"] for c in w) and sum(1 for c in w if c["l"] == done[i]["l"]) == 1:
                swing = done[i]["l"]
        if swing is None or not b:
            return True
        last = b[-1]
        return last["h"] > swing if DIR == -1 else last["l"] < swing
    except Exception as e:
        print("irl check failed", e)
        return True


# REAL STOP ORDER at the broker (Titi, Oct 20, before going live). Logged and posted as "EXIT": a stop order sits at Alpaca and triggers the instant
# the contract trades at the floor, instead of Penny noticing it up to 10 seconds later. Penny moves it up as the floor rises.
STOP_ID = None
STOP_PX = None
STOP_FILL = None   # price if the broker stop order filled


def spy_move_60m():
    """SPY move over the 60 minutes before the fill, in the trade's direction (negative = SPY ran against the trade)."""
    try:
        end = now().replace(second=0, microsecond=0)
        b = requests.get(f"{DATA}/v2/stocks/SPY/bars", headers=H, timeout=10,
                         params={"timeframe": "1Min", "start": (end - dt.timedelta(minutes=60)).isoformat(), "end": end.isoformat(),
                                 "feed": "iex", "limit": 100}).json().get("bars") or []
        return (b[-1]["c"] - b[0]["o"]) * DIR if len(b) >= 30 else 0.0
    except Exception as e:
        print("spy 60m check failed", e)
        return 0.0


def tick_dn(p):
    if SYM.startswith("SPY"):
        return math.floor(p * 100 + 1e-9) / 100
    return math.floor(p * 10 + 1e-9) / 10 if p >= 3 else math.floor(p * 20 + 1e-9) / 20


def place_stop(q, px):
    o = requests.post(f"{TRADE}/v2/orders", headers=H, timeout=10,
                      json={"symbol": SYM, "qty": str(q), "side": "sell", "type": "stop", "stop_price": f"{px:.2f}",
                            "time_in_force": "day", "client_order_id": f"penny-stop-{int(time.time() * 1000)}"}).json()
    if "id" not in o:
        print("stop order rejected", str(o)[:200])
        return None
    return o["id"]


def move_stop(px):
    """Raise the broker stop. Returns False if the old stop already filled."""
    global STOP_ID, STOP_PX
    r = requests.patch(f"{TRADE}/v2/orders/{STOP_ID}", headers=H, timeout=10, json={"stop_price": f"{px:.2f}"}).json()
    if "id" in r:
        STOP_ID, STOP_PX = r["id"], px
        return True
    return not stop_filled()


def stop_filled():
    """True (and STOP_FILL set) if the broker stop order has filled."""
    global STOP_FILL
    if not STOP_ID:
        return False
    x = get_order(STOP_ID)
    if x.get("status") == "filled":
        STOP_FILL = float(x["filled_avg_price"])
        return True
    return False


def cancel_stop():
    """Cancel the broker stop before Penny sells by herself. Returns True if it had already filled."""
    global STOP_ID, STOP_PX
    if not STOP_ID:
        return False
    requests.delete(f"{TRADE}/v2/orders/{STOP_ID}", headers=H, timeout=10)
    for _ in range(10):
        x = get_order(STOP_ID)
        st = x.get("status")
        if st == "filled":
            globals()["STOP_FILL"] = float(x["filled_avg_price"])
            return True
        if st in ("canceled", "expired", "rejected"):
            break
        time.sleep(1)
    STOP_ID, STOP_PX = None, None
    return False


def sell(q=1):
    if cancel_stop():
        return None   # the broker stop already sold everything
    o = requests.post(f"{TRADE}/v2/orders", headers=H, timeout=10,
                      json={"symbol": SYM, "qty": str(q), "side": "sell", "type": "market", "time_in_force": "day"}).json()
    if "id" not in o:
        post(f"PENNY {LABEL}: sell rejected, check Alpaca")
        return None
    for _ in range(30):
        x = get_order(o["id"])
        if x.get("status") == "filled":
            return float(x["filled_avg_price"])
        time.sleep(2)
    return None


def save(entry, exitp, peak, reason):
    os.makedirs("results", exist_ok=True)
    path = "results/paper_trades.csv"
    new = not os.path.exists(path)
    pct = "" if exitp is None else f"{(exitp / entry - 1) * 100:.0f}"
    with open(path, "a") as fh:
        if new:
            fh.write("date,time_in,time_out,contract,side,entry,exit,best,pct,reason\n")
        fh.write(f"{now().date()},{T_IN},{now():%H:%M},{LABEL},{SIDE},{entry:.2f},{'' if exitp is None else f'{exitp:.2f}'},{peak:.2f},{pct},{reason}\n")
    # full log for Nora's loss library (Titi, Oct 19): adds the contract count and Belle's reason
    os.makedirs("results/penny", exist_ok=True)
    path2 = f"results/penny/{now():%Y-%m-%d}-{ORDER_ID[:8]}.csv"   # one file per trade, no push clashes (Titi, Oct 20)
    new2 = not os.path.exists(path2)
    with open(path2, "a", newline="") as fh:
        w = csv.writer(fh)
        if new2:
            w.writerow(["date", "time_in", "time_out", "contract", "side", "qty", "entry", "exit", "best", "reason", "why"])
        w.writerow([str(now().date()), T_IN, f"{now():%H:%M}", LABEL, SIDE, QTY, f"{entry:.2f}",
                    "" if exitp is None else f"{exitp:.2f}", f"{peak:.2f}", reason, os.environ.get("WHY", "")])
    # Dec 17 (Titi): Belle's strike next to Penny's on every trade, to see whose pick is the better target. Log only
    os.makedirs("results/strikes", exist_ok=True)
    with open(f"results/strikes/{now():%Y-%m-%d}-{ORDER_ID[:8]}.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["date", "time_in", "root", "side", "belle_strike", "penny_strike", "entry", "exit", "best", "reason"])
        w.writerow([str(now().date()), T_IN, "SPX" if SYM.startswith("SPXW") else "SPY", SIDE, os.environ.get("BELLE_K", ""), f"{int(SYM[-8:]) / 1000:g}",
                    f"{entry:.2f}", "" if exitp is None else f"{exitp:.2f}", f"{peak:.2f}", reason])


def cancel_buy(oid):
    """Cancel a buy and wait until Alpaca confirms it. Returns the final order, or None if it is still not final."""
    requests.delete(f"{TRADE}/v2/orders/{oid}", headers=H, timeout=10)
    for _ in range(20):
        x = get_order(oid)
        if x.get("status") in ("filled", "canceled", "expired", "rejected"):
            return x
        time.sleep(1)
    return None


def bought(o):
    """Contracts really bought on this order (a canceled order can still be part filled)."""
    return float((o or {}).get("filled_qty") or 0) > 0


def wait_fill(oid, secs=600, last=True):
    """Waits for the buy. Returns the order once anything is bought, None when the trade is off, or "waiting" when secs are over
    and last is False (the order is still working then). Canceled at once if SPY hits Belle's stop or it is EXIT_MIN or later."""
    start = time.time()
    while True:
        o = get_order(oid)
        st = o.get("status")
        if st == "filled":
            return o
        if st in ("canceled", "expired", "rejected"):
            if bought(o):
                return o
            post(f"PENNY {LABEL}: not filled ({st})")
            return None
        try:
            spy = spy_price()
        except Exception:
            spy = None
        late = now().hour * 60 + now().minute >= EXIT_MIN
        broke = spy and SPY_STOP and (spy - SPY_STOP) * DIR <= 0
        over = time.time() - start > secs
        if over and not (broke or late or last):
            return "waiting"
        if over or broke or late:
            x = cancel_buy(oid)
            if x is None:   # not confirmed: keep watching, it could still fill
                continue
            if bought(x):
                return x
            why = "Belle's stop hit first" if broke else ("too late in the day" if late else "no fill in 10 min")
            post(f"PENNY {LABEL}: not filled, canceled ({why})")
            return None
        time.sleep(5)


# Dec 31 (Titi): "make sure alpaca stop missing the first trade of the day and if the strike price is missed look at the same strike
# or one more ITM". Belle's buys only (not ORB, the EOD bots or re-entries). Not filled in 30 seconds: the same strike again at the
# price now, then one strike closer to the money. The old order must be confirmed canceled with nothing bought before a new one goes in,
# so there are never two positions. Same price limits as the relay's: SPX $2.80 (before 13:30 ET, Titi Dec 31) or $2.00, SPY $1.00 a contract.
RETRY_SECS = 30


def retry_cid(n):
    return f"penny-{now():%Y-%m-%d}-{'SPX' if SYM.startswith('SPXW') else 'SPY'}-r{n}-{ORDER_ID[:8]}"   # fixed name: Alpaca refuses a second one


def by_cid(cid):
    r = requests.get(f"{TRADE}/v2/orders:by_client_order_id", headers=H, timeout=10, params={"client_order_id": cid})
    x = r.json() if r.status_code == 200 else {}
    return x if x.get("id") else None


def use_contract(sym):
    """The trade is now on this contract: the symbol and the name Max uses from here on."""
    global SYM, LABEL
    if sym != SYM:
        LABEL = LABEL.replace(f"{int(SYM[-8:]) / 1000:g}{SYM[-9]}", f"{int(sym[-8:]) / 1000:g}{sym[-9]}", 1)
        SYM = sym
        print(f"RETRY_SYMBOL: {SYM}", flush=True)


def retry_price(sym, old=0.0):
    """Limit for a new try: the ask now (never under the missed limit) plus one tick, or None without a quote or over the price limit."""
    r = requests.get(f"{DATA}/v1beta1/options/quotes/latest", params={"symbols": sym, "feed": "indicative"}, headers=H, timeout=10).json()
    ask = ((r.get("quotes") or {}).get(sym) or {}).get("ap")
    if not ask:
        return None
    spx, m = sym.startswith("SPXW"), now().hour * 60 + now().minute
    n = 20 if spx else 100
    lim = round((math.ceil(max(float(ask), old) * n - 1e-6) + 1) / n, 2)
    return lim if lim <= ((2.80 if m < 810 else 2.00) if spx else 1.00) else None


def open_syms():
    """Contracts Penny holds or has a working order on."""
    p = requests.get(f"{TRADE}/v2/positions", headers=H, timeout=10).json()
    w = requests.get(f"{TRADE}/v2/orders", headers=H, timeout=10, params={"status": "open", "limit": 500}).json()
    return {x["symbol"] for x in p} | {x["symbol"] for x in w}


def buy_missed(oid):
    """wait_fill, with up to two new tries. Returns the filled (or part filled) order or None."""
    first = get_order(oid)
    cid = str(first.get("client_order_id") or "")
    if not (cid.startswith("penny-") and cid[6:10].isdigit()):
        return wait_fill(oid)
    cur, n0 = first, 0
    for n in (1, 2):   # Max restarted: carry on with the newest try
        x = by_cid(retry_cid(n))
        if x:
            cur, n0 = x, n
    use_contract(cur["symbol"])
    for n in range(n0 + 1, 3):
        o = wait_fill(cur["id"], RETRY_SECS, last=False)
        if o != "waiting":
            return o
        try:
            sym = SYM
            if n == 2:
                sym = f"{SYM[:-8]}{int(SYM[-8:]) - DIR * (5000 if SYM.startswith('SPXW') else 1000):08d}"
                if sym in open_syms():
                    print("RETRY: the next strike in is already held, the order keeps waiting")
                    break
            lim = retry_price(sym, float(cur.get("limit_price") or 0) if n == 1 else 0.0)
        except Exception as e:
            print("RETRY: check failed, the order keeps waiting", type(e).__name__)
            break
        if not lim:
            print(f"RETRY: no price for {sym} inside the limit, the order keeps waiting")
            break
        x = cancel_buy(cur["id"])
        if x is None:
            print("RETRY: cancel not confirmed, no new order")
            break
        if bought(x):
            return x
        body = {"symbol": sym, "qty": str(first["qty"]), "side": "buy", "type": "limit", "limit_price": f"{lim:.2f}",
                "time_in_force": "day", "client_order_id": retry_cid(n)}
        try:
            new = requests.post(f"{TRADE}/v2/orders", headers=H, timeout=10, json=body).json()
        except Exception:
            new = {}
        if not new.get("id"):   # the answer can get lost although the order went in
            print("RETRY: no order id", str(new)[:200])
            time.sleep(2)
            new = by_cid(retry_cid(n))
            if not new:
                post(f"PENNY {LABEL}: not filled, canceled (retry rejected)")
                return None
        print(f"RETRY {n}: {sym} at {lim:.2f} ({'same strike' if sym == SYM else 'one strike closer to the money'})", flush=True)
        cur = new
        use_contract(sym)
    return wait_fill(cur["id"])


o = buy_missed(ORDER_ID)
if not o:
    sys.exit(0)
entry = float(o["filled_avg_price"])
T_IN = f"{now():%H:%M}"
T_FILL = time.time()   # Nov 30 (Titi): SPX positions are held at least 15 minutes from the fill
try:   # Dec 16: count from the real fill, so a manager that starts late does not hold the trade longer
    T_FILL = min(T_FILL, dt.datetime.fromisoformat(str(o["filled_at"])[:19] + "+00:00").timestamp())
except Exception as e:
    print("fill time not read", e)
# Dec 17: picking up a trade that is already running (the first manager crashed). Counts the contracts that are really left.
RESUME = os.environ.get("MAX_RETRY", "") == "1" or time.time() - T_FILL > 240
_t0m = dt.datetime.fromtimestamp(T_FILL, ZoneInfo("America/New_York")) if RESUME else now()
MIN_IN = _t0m.hour * 60 + _t0m.minute   # entry minute: a resumed trade keeps the rules it was bought with
SPX15 = SYM.startswith("SPXW")
HOLD_SECS = (lambda m: 900 if m < 900 else 300)(MIN_IN)   # Dec 10 (Titi): "both held for 15m, 15m is clean": SPX and SPY held 15 min (was 30 min before 13:30), Window 4 (15:00 on) 5 min
HOLD_ANY = SYM.startswith("SPXW") or SYM.startswith("SPY")   # Dec 10 (Titi): SPY gets the same hold as SPX   # Nov 30 (Titi): SPX hold: Windows 1 and 2 (before 13:30 ET) 30 min, Window 3 (13:30 to 15:00) 15 min, Window 4 (15:00 on) 5 min
def first_eod_min():
    """Dec 11 (Titi): minute (ET) of Belle's first EOD trade today (first Belle buy at or after 13:30), or None."""
    try:
        d0 = dt.datetime.now(ZoneInfo("America/New_York")).date()
        od = requests.get(f"{TRADE}/v2/orders", headers=H, timeout=10,
                          params={"status": "all", "after": f"{d0}T13:00:00Z", "direction": "asc", "limit": 500}).json()
        ms = []
        for o in od if isinstance(od, list) else []:
            cid = str(o.get("client_order_id") or "")
            if o.get("side") == "buy" and float(o.get("filled_qty") or 0) > 0 and cid[:6] == "penny-" and cid[6:10].isdigit():
                t = dt.datetime.fromisoformat(o["created_at"].replace("Z", "+00:00")).astimezone(ZoneInfo("America/New_York"))
                if t.hour * 60 + t.minute >= 810:
                    ms.append(t.hour * 60 + t.minute)
        return min(ms) if ms else None
    except Exception:
        return None


_FM, _NM = first_eod_min(), MIN_IN
if _FM is not None and _NM >= 810 and abs(_NM - _FM) <= 3:   # Dec 11 (Titi): "a 30m hold at the first alert EOD" (Dec 11 13:30 puts were stopped at 15 min, then ran +270%)
    HOLD_SECS = max(HOLD_SECS, min(1800, (955 - _NM) * 60))
    print(f"first EOD alert: held {HOLD_SECS // 60} min")
if " ELLA EOD" in LABEL.upper():   # Dec 31 (Titi): "14:40 should have at least a 30 m hold"
    HOLD_SECS = max(HOLD_SECS, 1800)
    print(f"Ella: held {HOLD_SECS // 60} min")
WIN1 = MIN_IN <= 750
# Nov 10 (Titi): EOD entries from 15:30 ET (the 15:30 and 15:50 entries). -50% stop, no +100% cap, no trims or trails,
# take +500%, otherwise out at 15:59 ET. Nov 9 7555P: 15:30 entry 0.67, dipped -40%, peaked +646% at 15:59.
LATE = MIN_IN >= 810   # Nov 12 (Titi): Windows 3 and 4 (13:30 ET on) share one afternoon exit
DRAFT_ON = True   # Nov 12: SPY in Window 1, SPX in Windows 3 and 4 (checked in draft)
SIDE_W = "CALLS" if DIR == 1 else "PUTS"
# Window 3 reversal hold, SPX only (Titi, Oct 30: "she just needs to know when to hold"). When the EOD alert is a reversal
# (SPY moved $1.00+ against the trade in the 60 minutes before the fill), SPX is held: 35% floor, no trail until 3x,
# then 25% below the best, an opposite alert = out, out at 15:55 ET. SPY keeps the normal trail.
# Backtest, Window 3 SPX Oct 16 to 30: those 4 trades +$892 held vs +$262 trailed; the other 8 trades stay on the trail.
REV_HOLD = False   # Nov 3 (Titi): the Window 3 reversal hold is replaced by Pearl's exit for every SPX trade (TIER)
# Nov 3 (Titi): Penny's 1 SPX contract tests Pearl's exit (78 alerts Oct 19 to Nov 2): -40% safety or a 5m close back
# across the 200 EMA; at +200% the stop moves to +15%; the trail (half of the best from +100%, 75% from +300%) starts
# only once SPY tags the first major level ahead (PDH, PDL, PWH, PWL, PW50), or from the start when none is ahead.
# SPY, the stall hold and the Window 3 reversal hold keep their own rules.
TIER = SYM.startswith("SPXW") and not HOLD and not REV_HOLD
LV_AHEAD = major_levels(DIR) if TIER else []
TREND = trend_day(DIR) if TIER else False
# Dec 10 (Titi): CT (against the daily trend, +30% scalp) only when the Daily, 4H and 1H do NOT all agree with the trade.
# Dec 10 SPY 707P / SPX 7050P were tagged CT on a trend down day (D, 4H, 1H all bearish) and sold at +33% / +104%.
if CT and (TREND if TIER else trend_day(DIR)):
    CT = False
    LABEL = LABEL[:-3]
    print("CT dropped: Daily, 4H and 1H all agree with the trade, normal exits")
EMA_PREV = ema200_side() if TIER else None   # Nov 3: the 200 EMA exit needs a real cross after the entry, not just the wrong side   # Nov 3 (Titi): choppy day (D, 4H, 1H do not agree) = sell at +100%, like Pearl
LV_TAG = None
EMA_MIN = -1
if TIER:
    print("levels ahead:", LV_AHEAD, "| trend day:", TREND)
if REV_HOLD:
    print("reversal hold on", SYM)
PM_SCALP = LABEL.startswith("SPX") and not WIN1   # Dec 10 (Titi): afternoon SPX drafts say it is a scalp, take the 100%
(print if RESUME else draft)((f"JUST FILLED IN SPX @ {money(entry)} avg\nEOD LOTTO: small size, only money you're OK losing. No stop.\n" if PM_SCALP else f"JUST FILLED IN @ {money(entry)} avg\n") + "@everyone")   # Dec 10 (Titi): the scalp note only on the first post
# scale out (Titi, Oct 17): SPY buys 3 contracts. Sell 1 at +50%, 1 at +100%, the last one rides the stop.
QTY = max(1, int(float(o.get("filled_qty") or 1)))
left = QTY
banked = []   # (price, qty) already sold
FILL_AT = o.get("filled_at") or dt.datetime.now(dt.timezone.utc).isoformat()
if RESUME:
    _p = requests.get(f"{TRADE}/v2/positions/{SYM}", headers=H, timeout=15).json()
    left = min(QTY, int(float(_p.get("qty") or 0)))
    if left < 1:
        print("RESUME: nothing left of", SYM, "- done")
        sys.exit(0)
    _od = requests.get(f"{TRADE}/v2/orders", headers=H, timeout=15, params={"status": "all", "symbols": SYM, "side": "sell", "after": FILL_AT, "direction": "asc", "limit": 100}).json()
    for _x in _od if isinstance(_od, list) else []:
        if _x.get("filled_avg_price") and float(_x.get("filled_qty") or 0) > 0 and sum(q for _, q in banked) < QTY - left:
            banked.append((float(_x["filled_avg_price"]), int(float(_x["filled_qty"]))))
        elif _x.get("type") == "stop" and _x.get("status") in ("new", "accepted", "held", "pending_new"):
            STOP_ID, STOP_PX = _x["id"], float(_x["stop_price"])
    print(f"RESUME {SYM}: {left} of {QTY} left, sold {banked}, broker stop {STOP_PX if STOP_ID else 'none'}")
warned = False
last_chk = 0.0
pos_chk = 0.0
warn_stop = 0.0

# Dec 14 (Titi): sweep hold. When the prior day's high (RTH and ETH) was swept or wicked and the trade is puts (calls:
# the prior day's low), hold the whole position and target the other side (PDL / PDH) until it is hit. No % stop, trail,
# trim or +200% sale; only the -70% emergency stop, ES back past the sweep extreme (setup failed), or 15:57.
# Dec 14: Belle's 10:50 SPX 7030P / SPY 705P were stopped at -50% at 11:18, then ran +755% / +535% to PDL.
try:
    SWEEP = None if LATE else sweep_setup(now().date(), DIR, spy_price())   # Dec 14 (Titi): morning only, EOD keeps its rules
except Exception as e:
    print("sweep check failed", e); SWEEP = None
try:
    _sp0 = spy_price()
except Exception:
    _sp0 = None
if SWEEP and _sp0 and (_sp0 - SWEEP["target"]) * DIR >= 0:   # Dec 14 bug fix: PDL already hit before the fill (12:30 puts sold in 13 s on "PDL hit")
    print("sweep target already passed at the fill, no sweep hold:", SWEEP["txt"])
    SWEEP = None
if SWEEP:
    print("SWEEP HOLD:", SWEEP["txt"], "| SPY target", round(SWEEP["target"], 2), "| fails past SPY", round(SWEEP["bad"], 2))

# Dec 14 (Titi): "stop is not really important for the first two trades. We need to trust the targets and the trigger."
# (Extended the same day to every Belle trade with the 5m-close chart stop, see TGT_HOLD.) No -50% stop, trail, trim or
# +200% sale. Only the -70% emergency stop; at Target 1 the stop moves to breakeven; at Target 2 all out; else 15:57.
BELLE = False
BELLE_NO = 0
try:
    _cid = str(o.get("client_order_id") or "")
    BELLE = _cid.startswith("penny-") and _cid[6:10].isdigit()
    if BELLE:
        _t0 = dt.datetime.combine(now().date(), dt.time(9, 25), ET).astimezone(dt.timezone.utc).isoformat()
        _od = requests.get(f"{TRADE}/v2/orders", headers=H, timeout=15, params={"status": "all", "after": _t0, "direction": "asc", "limit": 500}).json()
        _ts = sorted(dt.datetime.fromisoformat(x["created_at"].replace("Z", "+00:00")) for x in (_od if isinstance(_od, list) else [])
                     if x.get("side") == "buy" and str(x.get("client_order_id") or "")[:6] == "penny-" and str(x.get("client_order_id") or "")[6:10].isdigit()
                     and float(x.get("filled_qty") or 0) > 0)
        _me = dt.datetime.fromisoformat(o["created_at"].replace("Z", "+00:00"))
        _grp = []
        for t in _ts:
            if not _grp or (t - _grp[-1]).total_seconds() > 120:
                _grp.append(t)
            if t <= _me:
                BELLE_NO = len(_grp)
except Exception as e:
    print("first-2 check failed", e)
# Dec 14 (Titi, ideas 1 + 6): every Belle trade. One manager (Penny; Sage hands off). The stop is on the chart, not the
# option: out only when a 5m SPY candle CLOSES past Belle's stop level (wicks do not count). -70% emergency stop.
# Target 1: stop to breakeven. Target 2: all out. Else 15:57.
try:
    TDAY = bool(TREND) if TIER else trend_day(DIR)
except Exception:
    TDAY = False
if SWEEP and not TDAY:   # Dec 14 (Titi): the new holds only on trend days (Dec 8-11 test: chop days lost holding)
    SWEEP = None
TGT_HOLD = BELLE and SPY_STOP is not None and not SWEEP and not LATE and TDAY   # Dec 14 (Titi): "EOD is different": morning only, EOD (13:30+) keeps its own rules


def close5():
    """Last completed SPY 5m candle close (IEX), or None."""
    try:
        st = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=30)).isoformat()
        bb = requests.get("https://data.alpaca.markets/v2/stocks/SPY/bars", headers=H, timeout=10,
                          params={"timeframe": "5Min", "start": st, "feed": "iex", "limit": 20}).json().get("bars") or []
        # Dec 30 (Titi): only a fully closed candle, read 45 seconds after its close so the feed has finished filling it
        done = [b for b in bb if dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")) + dt.timedelta(minutes=5, seconds=45) <= dt.datetime.now(dt.timezone.utc)]
        return (done[-1]["c"], done[-1]["t"]) if done else (None, None)
    except Exception:
        return None, None
# Dec 15 night (Titi): morning exit overhaul. Every morning trade (before 13:30 ET) with a Belle chart stop.
# Sells only on the chart (a 5m SPY candle CLOSING past Belle's stop), never on an option-price breakeven.
# WITH the daily trend: SPX: the ADR level tightens the pullback to 50% (Dec 17; was: sells all) (only if the day had not used its full ADR at the entry); +100%
#   that makes no new high for 10 minutes sells (stall); past +200% no stall, no lock: chart stop, -70% or 15:59.
#   SPY: sells 1 at +50% and 1 at +100%; the runner only on the chart stop, -70% or 15:59 (Titi: "always keep this").
# AGAINST the trend (CT): a 5m close back through the IRL (last 5m swing low for calls / high for puts before the
#   entry) sells; on the contract: +50% sells, and once up +25% the stop sits at +20% (Dec 16, Titi).
# The -70% emergency stop stays. Replaces the target hold, the sweep hold and the older morning stops.
# Test (Dec 14-15 replay, results/exit_rules_bt.md): see the commit.
def _spy5(start, end):
    out, tok = [], None
    while True:
        p = {"timeframe": "5Min", "feed": "iex", "start": start.isoformat(), "end": end.isoformat(), "limit": 10000}
        if tok:
            p["page_token"] = tok
        j = requests.get(f"{DATA}/v2/stocks/SPY/bars", headers=H, timeout=15, params=p).json()
        out += j.get("bars") or []
        tok = j.get("next_page_token")
        if not tok:
            break
    for b in out:
        b["T"] = dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(ET)
    return [b for b in out if dt.time(9, 30) <= b["T"].time() < dt.time(16, 0)]


AM = SPY_STOP is not None and not LATE
AM_WITH = not CT
AM_ADR = AM_HI = AM_LO = AM_IRL = None
AM_ADR_ON = False
if AM:
    SWEEP, TGT_HOLD = None, False
    try:
        _d0 = now().date()
        _hist = _spy5(dt.datetime.combine(_d0 - dt.timedelta(days=21), dt.time(9, 30), ET), dt.datetime.combine(_d0, dt.time(9, 0), ET))
        _rng = {}
        for _b in _hist:
            _h, _l = _rng.get(_b["T"].date(), (_b["h"], _b["l"]))
            _rng[_b["T"].date()] = (max(_h, _b["h"]), min(_l, _b["l"]))
        _last = [h - l for _, (h, l) in sorted(_rng.items())][-10:]
        AM_ADR = sum(_last) / len(_last) if _last else None
        _tday = _spy5(dt.datetime.combine(_d0, dt.time(9, 30), ET), dt.datetime.now(ET))
        if _tday:
            AM_HI, AM_LO = max(b["h"] for b in _tday), min(b["l"] for b in _tday)
        AM_ADR_ON = bool(AM_ADR and AM_HI and (AM_HI - AM_LO) < AM_ADR)
        _done = [b for b in _tday if b["T"] + dt.timedelta(minutes=5) <= dt.datetime.now(ET)]
        for _i in range(len(_done) - 2, 0, -1):
            if DIR == 1 and _done[_i]["l"] < _done[_i - 1]["l"] and _done[_i]["l"] <= _done[_i + 1]["l"]:
                AM_IRL = _done[_i]["l"]; break
            if DIR == -1 and _done[_i]["h"] > _done[_i - 1]["h"] and _done[_i]["h"] >= _done[_i + 1]["h"]:
                AM_IRL = _done[_i]["h"]; break
    except Exception as e:
        print("morning rules setup failed", e)
    _adr_lv = (AM_LO + AM_ADR if DIR == 1 else AM_HI - AM_ADR) if AM_ADR and AM_HI else None
    print(f"MORNING RULES | {'with' if AM_WITH else 'against'} the trend | chart stop SPY {SPY_STOP} (5m close) | "
          f"ADR {AM_ADR and round(AM_ADR, 2)} level {_adr_lv and round(_adr_lv, 2)} {'on' if AM_ADR_ON else 'off (ADR already used)'} | IRL {AM_IRL}")
TGT_BOT0 = next((b for b in ("ELLA", "EDEN", "ESME") if f" {b} EOD" in LABEL), "")
AM_BEST, AM_BEST_T, AM_LAST5 = 0.0, time.time(), None
# Dec 16 (Titi): "hold morning trades today for 15m, our stops arent big enough today, too volatile". Today only: for 15 minutes
# after the fill no chart stop, no IRL exit and no step stop on a morning trade. Profit sales and the -70% emergency stop stay.
# (The 10:10 calls: +10% moved the stop to breakeven at 10:12 and both were sold within 30 seconds.)
AM_HOLD = AM and now().date() == dt.date(2026, 12, 16)
# Dec 16 (Titi): "stops are allowed after 15m" (today), and "no trade should be held for less than 5m" (every day): a morning
# trade sells nothing in its first 5 minutes, winner or loser. Only the -70% emergency stop can end it sooner.
AM_HOLD_S = 900 if AM_HOLD else 300
if AM:
    print(f"MORNING HOLD: no chart stop for {AM_HOLD_S // 60} minutes after the fill, only the option stop; nothing else sells in the first 5")

# MAX at EOD (Titi, Dec 15 night). Entries from 13:30 ET, paper only. Still no stop.
#   SPY, 3 contracts: sell 1 at +50%, 1 at +100%; the runner sells at the next gamma wall or flip, or on a 5m engulfing candle
#   against the trade, else 15:59.
#   SPX, entered 13:30 to 13:59: out at +100%. 188 days: held averaged -59%, sold at +100% averaged -16%.
#   SPX, entered later: the lotto, rides to 15:59.
# Gamma levels: the GEX Dash call walls, put walls and flip ahead of the entry.
MAX_EOD = LATE
MAX_1330 = MAX_EOD and T_IN < "14:00"


class Take:
    """Dec 17 (Titi): one pullback rule. No stop order, Max watches the price: sell when the GAIN is 100% under its best.
    Up 150% -> sold at +50%, up 300% -> +200%. (Percent of the entry price, not SPX points.)
    SPX all day (not the 13:30 entries, they sell at +100%): on once it was up +150%. Read at the end of each minute, so a quick wick does not sell.
    SPX once up +500%: more room, sold when the gain is 300% under its best (up 500% -> +200%, up 800% -> +500%), until +1,000%. Titi said yes
    Dec 17: 183 SPX trades averaged +7% with the room vs -6% without it, 4 of 17 sold near or over +1,000% vs 0.
    Last 10 minutes, SPX and SPY: on once it was up +100% in those minutes.
    SPX at the ADR level (Titi, Dec 17: "teach max"): the level no longer sells by itself. From there the room is tight: once up +50%,
    sold when the gain is 50% under its best. 24 SPX trades on 10 days hit the level: +172% this way vs +162% selling right there.
    1,000%+, SPX and SPY: same rule, also sold the moment it slips back under +1,000%, and at +3,000%.
    Dec 31 (Titi): "just removed pull back stop thingy that took us out this AM". pull=False (SPX bought before 13:30 ET): no pullback
    sale and no ADR tightening until the last 10 minutes of the day. The +1,000% sale stays. 111 with-trend SPX mornings: +$25,635
    without the pullback rule, +$6,814 with it."""

    def __init__(self, entry, last10, spx, pull=True):
        self.e, self.t, self.spx = entry, last10, spx
        self.best = self.lb = 0.0
        self.prev, self.min = None, 0
        self.adr = False   # SPX: True once SPY reached the ADR level
        self.pull = pull

    def step(self, minute, bid, early=False):
        """"" or the reason to sell. early = the first 5 minutes of the trade (only 1,000%+ sells there)."""
        e = self.e
        was, self.best = self.best, max(self.best, bid)   # was = the best before this price: a jump up is not a drop (Dec 17 fix)
        if self.best >= e * 11.0 and (bid >= e * 31.0 or bid < e * 11.0 or bid <= self.best - e):
            return "+1,000% taken"
        hit = ""
        back = e * 3.0 if self.spx and was >= e * 6.0 else e
        if self.prev and minute != self.min:
            if self.pull and self.spx and was >= e * 2.5 and self.prev <= was - back:
                hit = "fast drop off the high"
            if self.pull and self.adr and was >= e * 1.5 and self.prev <= was - e * 0.5:
                hit = "ADR level"
            if self.lb >= e * 2.0 and self.prev <= self.lb - (e * 3.0 if self.spx and self.lb >= e * 6.0 else e):
                hit = "fast drop off the high"
        if minute >= self.t:
            self.lb = max(self.lb, bid)
        self.prev, self.min = bid, minute
        return "" if early else hit


try:   # Dec 17 (Titi): Max's 1,000% goal with the morning read, Belle's reports, missed trades and stops. Log only
    from max_brief import brief as _brief
    print(_brief(SYM, SIDE, entry, now().date(), T_IN))
except Exception as _e:
    print("max brief failed", _e)
LOTTO_1000 = SYM.startswith("SPXW") and " ESME EOD" in LABEL   # Dec 17 (Titi): "no stop, just take 1000+% every time. Be comfy losing it, it's a lotto"
TAKE = Take(entry, 9999 if LOTTO_1000 else LAST10, SYM.startswith("SPXW") and (AM or LATE) and not MAX_1330 and not LOTTO_1000, pull=not (AM and SPX15))   # Esme: only the 1,000%+ sale, or 15:59


# ---------- Dec 31 (Titi, approved): locked targets, the big trend and the two hour hold ----------
# SPX bought before 13:30 ET. The trend = the last 1H close against the last major ES 4H high / low (tp_levels.py), read at the fill.
#   WITH it: held two hours. In that time only Belle's chart stop (5m close), the -60% option stop or Belle flipping sides sells
#   (and the +1,000% sale). At two hours: sold if TP2 was already hit, else held and sold at TP2. Out by 15:59.
#   AGAINST it: still taken. Sells at +50%, or at +20% if it fades first. Same stops.
# Replaces the Dec 30 IRL exit and "first two trades" hold: every with-trend SPX morning trade has the hold now.
# Ella and Eden: sell at TP1 against the trend, at TP2 with it. No option stop, out by 15:59. Their other rules stay.
# SPY keeps its own exits (1 at +50%, 1 at +100%, the runner), only its emergency stop with the trend is -60% now (was -70%).
HOLD2_S = 7200
TP_EOD = LATE and SPX15 and TGT_BOT0 in ("ELLA", "EDEN")
TP_DIR, TP_ES, TPS, TP_N, TP_R, TP_EXT = 0, None, [], 2, None, None
_at = dt.datetime.fromtimestamp(T_FILL, ET)
if SPX15 and (AM or TP_EOD):
    TP_DIR, TP_ES = tp_levels.trend_now(_at)
    _plan = tp_levels.locked(_at.date(), tp_levels.kind_for(MIN_IN))
    if not TP_DIR and _plan:
        TP_DIR = _plan["trend"]
    if AM and TP_DIR:
        AM_WITH = TP_DIR == DIR
    try:
        _b5 = _spy5(dt.datetime.combine(_at.date(), dt.time(9, 30), ET), dt.datetime.now(ET))
        TP_R = tp_levels.spx_per_spy({b["T"]: b["c"] for b in _b5}) or _spx_ratio(_at.date())
        _pre = [b for b in _b5 if b["T"] + dt.timedelta(minutes=5) <= _at]
        _px = (_pre[-1]["c"] if _pre else spy_price()) * TP_R
        TPS = tp_levels.ahead(_plan, DIR, _px)
        if RESUME:   # what price did since the fill, so a target hit before a restart still counts
            _aft = [b for b in _b5 if b["T"] >= _at]
            if _aft:
                TP_EXT = max(b["h"] for b in _aft) if DIR == 1 else min(b["l"] for b in _aft)
    except Exception as e:
        print("targets failed", type(e).__name__, e)
    TP_N = 2 if (AM or TP_DIR == DIR) else 1
    if TP_EOD and not TPS and SPY_T1 and TP_R:   # no locked set: Ella's and Eden's own two targets
        TPS = [{"tp": i, "spx": round(v * TP_R, 2), "type": "from the entry"} for i, v in ((1, SPY_T1), (2, SPY_T2)) if v]
    print(f"BIG TREND: {({1: 'BULLISH', -1: 'BEARISH'}).get(TP_DIR, 'not known')} (ES {TP_ES}) | this trade is {'WITH' if TP_DIR == DIR else 'AGAINST'} it"
          f" | targets ahead: {', '.join('TP%s %.2f %s' % (x['tp'], x['spx'], x['type']) for x in TPS) or 'none'}")
TP_SELL = TPS[TP_N - 1] if len(TPS) >= TP_N else None   # not enough targets ahead: nothing sells at a target
FLIP_CHK, HOLD_SAID = 0.0, False


def tp_hit(spy):
    """True once price reached the target this trade sells at (any time since the fill)."""
    global TP_EXT
    if spy:
        TP_EXT = spy if TP_EXT is None else (max(TP_EXT, spy) if DIR == 1 else min(TP_EXT, spy))
    return bool(TP_SELL and TP_R and TP_EXT and (TP_EXT * TP_R - TP_SELL["spx"]) * DIR >= 0)


TURN_ON = SYM.startswith("SPXW") and 840 <= MIN_IN < 945   # SPX bought 14:00 to 15:44 ET. Not the last entry of the day (Titi, Dec 17): no stop on that one
TURN_SEEN = -1


def highs_held(bars, direction, minute):
    """Dec 17 (Titi): "remember the rule about the highs not getting broken in the last hour". bars = [(minute, high, low, close)] 1m of today.
    Calls: price in the top half of the day, the high of the day tapped 2+ times in 90 minutes (within about 3.5 SPX points), not broken,
    and the 5m closed about 5 SPX points or more under it. Puts: the same at the lows."""
    pre = [b for b in bars if b[0] < minute]
    if len(pre) < 60:
        return False
    hi, lo, px = max(b[1] for b in pre), min(b[2] for b in pre), pre[-1][3]
    if hi <= lo or ((px - lo) if direction == 1 else (hi - px)) / (hi - lo) < 0.5:
        return False
    tol, taps, last = px * 0.0005, 0, -99
    for m, h, l, _c in pre:
        if m >= minute - 91 and ((h >= hi - tol) if direction == 1 else (l <= lo + tol)):
            taps += m - last >= 5
            last = m
    return taps >= 2 and ((hi - px) if direction == 1 else (px - lo)) >= px * 0.0007


def last_hour_turn():
    """Once per closed 5m candle from 15:05 ET. A failed check never sells."""
    global TURN_SEEN
    t = now()
    m = t.hour * 60 + t.minute
    k = m - m % 5
    if not TURN_ON or k < 905 or k == TURN_SEEN or (m == k and t.second < 4) or time.time() - T_FILL < 360:
        return False
    TURN_SEEN = k
    try:
        st = dt.datetime.combine(t.date(), dt.time(9, 30), ET)
        bb = requests.get(f"{DATA}/v2/stocks/SPY/bars", headers=H, timeout=15,
                          params={"timeframe": "1Min", "feed": "iex", "start": st.isoformat(), "limit": 1000}).json().get("bars") or []
        rows = []
        for b in bb:
            bt = dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(ET)
            rows.append((bt.hour * 60 + bt.minute, b["h"], b["l"], b["c"]))
        return highs_held(rows, DIR, k)
    except Exception as e:
        print("last hour turn check failed", type(e).__name__)
        return False


def max_levels(direction):
    """[(SPY level, name)] ahead of the entry by 0.30 or more, nearest first. A source that fails is left out."""
    lv, day_ = {}, now().date()
    try:
        b = requests.get(f"{DATA}/v2/stocks/SPY/bars", headers=H, timeout=15,
                         params={"timeframe": "1Day", "feed": "sip", "start": str(day_ - dt.timedelta(days=30)), "end": str(day_ - dt.timedelta(days=1)), "limit": 100}).json().get("bars") or []
        ds = [(dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00")).astimezone(ET).date(), x) for x in b]
        pd_ = ds[-1][1]
        lv.update({"PDH": pd_["h"], "PDL": pd_["l"], "PDC": pd_["c"], "PD 50%": (pd_["h"] + pd_["l"]) / 2})
        mon = day_ - dt.timedelta(days=day_.weekday())
        pw = [x for d, x in ds if mon - dt.timedelta(days=7) <= d < mon]
        if pw:
            hi, lo = max(x["h"] for x in pw), min(x["l"] for x in pw)
            lv.update({"PW high": hi, "PW low": lo, "PW 50%": (hi + lo) / 2})
        wk = [x for d, x in ds if d >= mon]
        if wk:
            lv["Weekly open"] = wk[0]["o"]
        adr = sum(x["h"] - x["l"] for _, x in ds[-10:]) / 10
        td = _spy5(dt.datetime.combine(day_, dt.time(9, 30), ET), dt.datetime.now(ET))
        hi, lo = max(x["h"] for x in td), min(x["l"] for x in td)
        if hi - lo < adr:
            lv["ADR"] = lo + adr if direction == 1 else hi - adr
    except Exception as e:
        print("max levels failed", e)
    try:
        import gex_dash
        g = gex_dash.levels("SPY", day_)
        for k, nm in (("C1", "Call wall 1"), ("C2", "Call wall 2"), ("C3", "Call wall 3"), ("P1", "Put wall 1"), ("P2", "Put wall 2"), ("P3", "Put wall 3"), ("hvl", "Gamma flip")):
            if g.get(k) not in (None, ""):
                lv[nm] = float(g[k])
    except BaseException as e:   # gex_dash raises SystemExit when a close is missing
        print("gex levels failed", e)
    px = None
    try:
        px = spy_price()
    except Exception:
        pass
    if not px:
        return []
    return sorted([(v, k) for k, v in lv.items() if (v - px) * direction >= 0.30], key=lambda x: abs(x[0] - px))


ENG_CHK, ENG_SEEN = 0.0, None
ENG_PEND = None


def ENG_PEND_SET(v):
    global ENG_PEND
    ENG_PEND = v


def engulfs(a, b, direction):
    """True when 5m candle b engulfs candle a against the trade (red over green for calls, green over red for puts)."""
    if direction == 1:
        return a["c"] > a["o"] and b["c"] < b["o"] and b["c"] <= a["o"] and b["o"] >= a["c"] - 0.02
    return a["c"] < a["o"] and b["c"] > b["o"] and b["c"] >= a["o"] and b["o"] <= a["c"] + 0.02


def reversal(a, b, c, direction):
    """Dec 15 night (Titi's candle charts): the name of the 5m reversal that c completes against the trade, or ""."""
    if engulfs(b, c, direction):
        return "engulfing candle"
    body, rg = abs(c["c"] - c["o"]), (c["h"] - c["l"]) or 0.01
    up, lo = c["h"] - max(c["o"], c["c"]), min(c["o"], c["c"]) - c["l"]
    if direction == 1 and up >= 2 * max(body, 0.02) and up >= 0.6 * rg and c["h"] >= max(a["h"], b["h"]):
        return "shooting star"
    if direction == -1 and lo >= 2 * max(body, 0.02) and lo >= 0.6 * rg and c["l"] <= min(a["l"], b["l"]):
        return "hammer"
    ab, mid = abs(a["c"] - a["o"]), (a["o"] + a["c"]) / 2
    if ab > 0.1 and abs(b["c"] - b["o"]) <= 0.35 * ab and (a["c"] - a["o"]) * direction > 0 > (c["c"] - c["o"]) * direction and (c["c"] - mid) * direction < 0:
        return "evening star" if direction == 1 else "morning star"
    return ""


def reversal_against():
    """Dec 15 night (Titi): a reversal candle gets the runner out. The last closed SPY 5m candles, each read once.
    189 days of EOD SPX that reached +100%: +102% kept with these exits, +67% held to 15:59."""
    global ENG_CHK, ENG_SEEN
    if time.time() - ENG_CHK < 20:
        return ""
    ENG_CHK = time.time()
    try:
        # Dec 30 (Titi): "it didnt close like that, it went bullish for a second bc a new candle opened". Only a candle that
        # closed at least 45 seconds ago counts (the feed can still be filling it right at the close), and the reversal must
        # still be there on a second read 20+ seconds later before Max sells
        b = [x for x in _spy5(now() - dt.timedelta(minutes=30), dt.datetime.now(ET)) if x["T"] + dt.timedelta(minutes=5, seconds=45) <= dt.datetime.now(ET)]
    except Exception as e:
        print("candle check failed", e)
        return ""
    if len(b) < 3 or b[-1]["t"] == ENG_SEEN or b[-1]["T"].timestamp() + 300 <= T_FILL:
        return ""
    r = reversal(b[-3], b[-2], b[-1], DIR)
    if not r:
        ENG_SEEN = b[-1]["t"]
        return ""
    if ENG_PEND != b[-1]["t"]:
        ENG_PEND_SET(b[-1]["t"])
        print(f"{r} on the {b[-1]['T']:%H:%M} 5m candle (o {b[-1]['o']} h {b[-1]['h']} l {b[-1]['l']} c {b[-1]['c']}), checking it again before selling")
        return ""
    ENG_SEEN = b[-1]["t"]
    print(f"{r} confirmed on the {b[-1]['T']:%H:%M} 5m candle (o {b[-1]['o']} h {b[-1]['h']} l {b[-1]['l']} c {b[-1]['c']})")
    return r


MAX_LV = [(v, k) for v, k in max_levels(DIR) if "wall" in k or "Gamma" in k] if MAX_EOD and SYM.startswith("SPY") else []
if MAX_EOD:
    print("MAX EOD:", "13:30 SPX, out at +100%" if MAX_1330 and not SYM.startswith("SPY") else f"gamma levels ahead {[(round(v, 2), k) for v, k in MAX_LV]}")

if BELLE:
    print(f"Belle trade #{BELLE_NO} today | target hold: {TGT_HOLD} | T1 {SPY_T1} T2 {SPY_T2}")
try:
    from penny_common import spx_ratio  # noqa: E402
    SPX_R = spx_ratio(now().date())
except Exception:
    SPX_R = 10.0
ALERT_HM = f"{now():%H:%M}"


TGT_BOT = next((b for b in ("ELLA", "EDEN", "ESME") if f" {b} EOD" in LABEL), "BELLE" if BELLE else "")


def tgt_post(k, spy):
    """Dec 14 (Titi, approved): Belle's Target 1 / Target 2 posts, also after Penny is out."""
    try:
        b = opt_bid()
    except Exception:
        b = None
    c = f"\nContract ${b:.2f} ({(b / entry - 1) * 100:+.0f}% from ${entry:.2f} entry)" if b else ""
    trade_post(SYM, f"{'🎯' * k} {TGT_BOT} TARGET {k} HIT\n{ALERT_HM} {SIDE} · {LABEL}\nSPX {spy * SPX_R:,.2f} reached{c}")   # Dec 14: to #spx-trades / #spy-trades


# 2) manage
peak = entry
said = set()
if RESUME:   # what was already posted is not posted again
    try:
        _b, _s = opt_bid() or 0, spy_price()
        peak = max(peak, _b)
        said.update(f"{_c}{_k}" for _c in "pd" for _k in PROGRESS_MS if _b >= entry * (1 + _k / 100))
        if _s and SPY_T1 and (_s - SPY_T1) * DIR >= 0:
            said.add("t1")
        if _s and ((_s * SPX_R if SYM.startswith("SPXW") else _s) - int(SYM[-8:]) / 1000) * DIR > 0:
            said.add("itm")
    except Exception as e:
        print("resume state failed", e)
reason = ""
spy_worst = None
spy_best = None   # the move's high (calls) or low (puts) on SPY while in the trade, for the REENTER rule
while True:
    n = now()
    if n.hour * 60 + n.minute >= (LATE_OUT if LATE else EXIT_MIN):
        reason = "15:57"
        break
    if REV_HOLD and n.hour * 60 + n.minute >= min(955, CLOSE - 5):
        reason = "hold 15:55"
        break
    if stop_filled():
        reason = "EXIT"
        break
    if (AM or MAX_EOD) and time.time() - pos_chk > 15:   # Dec 17: after /out Max stops managing the trade (these trades never checked)
        pos_chk = time.time()
        if not pos_open():
            reason = "/out"
            break
    try:
        bid = opt_bid()
        spy = spy_price()
    except Exception:
        bid, spy = None, None
    if spy:
        spy_best = spy if spy_best is None else (max(spy_best, spy) if DIR == 1 else min(spy_best, spy))
        spy_worst = spy if spy_worst is None else (min(spy_worst, spy) if DIR == 1 else max(spy_worst, spy))   # Dec 14: for the stop-out note
    if spy and SPY_STOP and not AM and not SWEEP and not TGT_HOLD and (spy - SPY_STOP) * DIR <= 0 and not REV_HOLD and not WIN1 and not LATE and not (HOLD_ANY and time.time() - T_FILL < HOLD_SECS and peak < entry * 2.0):   # Nov 4 (Titi): morning trades skip Belle's SPY stop (only -50%)
        reason = "stop"
        break
    if FIB and spy and not LATE:
        # Dec 11 (Titi): "it sold early". The ORB fib levels are now heads-up posts only; the ORB trade sells by the normal
        # SPY rules (15 min hold, sell 1 at +50%, 1 at +100%, the runner rides). Dec 11 SPY 711C: the fib sold 1 at +7%,
        # 1 at +64% and the last at +129%, while the contract kept going.
        for key, lv, nm in (("f1", SPY_T1, "Target 1 (-0.27)"), ("f2", SPY_T2, "Target 2 (-0.62)"), ("f3", SPY_T3, "Symmetrical Price (-1)")):
            if key not in said and (spy - lv) * DIR >= 0:
                said.update({key, "t1"})
                trade_post(SYM, f"{LABEL} fib {nm} hit, holding")   # Dec 14: to the trade channel
    if spy and SPY_T1 and "t1" not in said and (spy - SPY_T1) * DIR >= 0:
        said.add("t1")
        if HOLD:
            trade_post(SYM, f"{LABEL} target hit: 50% of the day's swing, taking profit")
            reason = "target"
            break
        if TGT_BOT:
            tgt_post(1, spy)
        else:
            msg = f"{LABEL} Target 1 hit"
            trade_post(SYM, msg)
    if TGT_BOT and spy and SPY_T2 and "t1" in said and "t2" not in said and (spy - SPY_T2) * DIR >= 0:
        said.add("t2")
        tgt_post(2, spy)
    if bid:
        peak = max(peak, bid)
        _hit = [m for m in DRAFT_MS if (bid / entry - 1) * 100 >= m and f"d{m}" not in said]
        if _hit:   # Dec 14 (Titi): Belle drafts get the % for EOD too, every +20% to +200% then the bigger steps; before the hold blocks so nothing skips it
            said.update(f"d{m}" for m in _hit)
            draft(progress_text(SYM, SIDE, bid, (bid / entry - 1) * 100))   # Dec 15 (Titi): #belle-drafts gets the % updates too
        if spy and "itm" not in said:   # Dec 14 (Titi, approved): one post when the contract goes in the money. Post only, no trading change
            _k0 = int(SYM[-8:]) / 1000
            _px = spy * SPX_R if SYM.startswith("SPXW") else spy
            if (_px - _k0) * DIR > 0:
                said.add("itm")
                _root = "SPX" if SYM.startswith("SPXW") else "SPY"
                trade_post(SYM, f"{money(bid)} HERE ON {_root} {SIDE_W}\nIN THE MONEY 💰  UP +{(bid / entry - 1) * 100:.0f}%\n"
                                f"{_root} {_px:,.2f} is past the {_k0:g} strike\n({LABEL})\n@everyone")
        _ph = [_k for _k in PROGRESS_MS if bid >= entry * (1 + _k / 100) and f"p{_k}" not in said]
        if _ph:   # Dec 15 night (Titi): the real price and % right now, one post even when it jumps past several steps
            said.update(f"p{_k}" for _k in PROGRESS_MS if _k <= max(_ph))
            trade_post(SYM, progress_text(SYM, SIDE, bid, (bid / entry - 1) * 100))
    _tk = TAKE.step(n.hour * 60 + n.minute, bid, time.time() - T_FILL < 300) if bid else ""   # Dec 17 (Titi): the 100% pullback rule, see Take
    if _tk:
        try:
            _b2 = opt_bid()   # one bad quote never sells: ask again
        except Exception:
            _b2 = None
        print(f"MAX take: {_tk}, best {TAKE.best}, now {bid}, again {_b2}")
        if _b2 and (_b2 >= entry * 25.0 if bid >= entry * 31.0 else _b2 <= bid * 1.05):
            reason = _tk
            break
    if bid and last_hour_turn():   # Dec 17 (Titi): last hour, the highs (or lows) held and price turned: Max sells the late SPX
        print(f"MAX: the {'highs' if DIR == 1 else 'lows'} held in the last hour and price turned, selling at {bid}")
        reason = "last hour turn"
        break
    if AM:   # MAX (Titi, Dec 15 night): morning rules, see the setup above
        _spy3 = SYM.startswith("SPY") and QTY >= 2 and AM_WITH   # SPY: sell 1 at +50%, 1 at +100%, the runner rides
        _h5, _h15 = time.time() - T_FILL < 300, time.time() - T_FILL < AM_HOLD_S
        if not _h5 and "h5" not in said and bid:   # the +20% lock counts from here, not from a pop in the first 5 minutes
            said.add("h5")
            if not AM_WITH:
                AM_BEST, AM_BEST_T = bid, time.time()
        if spy and AM_HI is not None:
            AM_HI, AM_LO = max(AM_HI, spy), min(AM_LO, spy)
        c5, t5 = close5()
        if c5 is not None and t5 != AM_LAST5 and not _h15:
            AM_LAST5 = t5
            if (c5 - SPY_STOP) * DIR <= 0:   # Dec 31 (Titi): SPX mornings have the chart stop again (off since Dec 16)
                print(f"5m close {c5} past Belle's stop {SPY_STOP} ({t5})")
                reason = "chart stop (5m close)"
                break
            if not AM_WITH and not SPX15 and AM_IRL is not None and (c5 - AM_IRL) * DIR < 0:   # Dec 16 (Titi): "we dont need this for spx" (the 10:50 6975C sold 0.90 on it, then 15.90 at 13:52). SPY keeps it
                print(f"5m close {c5} back through the IRL {AM_IRL} ({t5})")
                reason = "IRL (5m close)"
                break
        if AM_WITH and not SPX15 and not _h5 and not _spy3 and AM_ADR_ON and spy and ((DIR == 1 and spy >= AM_LO + AM_ADR) or (DIR == -1 and spy <= AM_HI - AM_ADR)):
            reason = "ADR level"
            break
        if bid and bid > AM_BEST:
            AM_BEST, AM_BEST_T = bid, time.time()
        # Dec 31 (Titi, approved): morning option stop -60%, SPX too (Dec 16 to 30 SPX had none). SPY against the trend keeps -70%.
        st = entry * (0.40 if SPX15 or AM_WITH else 0.30)
        if _spy3:
            # Dec 15 night (Titi): "always keep this" — SPY sells 1 at +50% and 1 at +100%; the runner's stop is as long as
            # possible: only Belle's chart stop (5m close), the -70% emergency stop or 15:59
            _held = time.time() - T_FILL < HOLD_SECS and peak < entry * 2.0
            for _lvl, _n in ((1.5, 1), (2.0, 2)):
                if bid and bid >= entry * _lvl and not _held and left >= 2 and (QTY - left) < _n:
                    px = sell(1)
                    if px:
                        banked.append((px, 1))
                        left -= 1
                        STOP_ID, STOP_PX = None, 0.0
                        _t = trim_text(SYM, QTY - left, QTY, px, left)
                        draft(_t)
                        trade_post(SYM, _t)
        elif SPX15 and AM_WITH:   # Dec 31 (Titi): the two hour hold, then TP2
            _hit, _two = tp_hit(spy), time.time() - T_FILL >= HOLD2_S
            if _hit and _two:
                reason = f"TP{TP_SELL['tp']} hit"
                break
            if _hit and not HOLD_SAID:
                HOLD_SAID = True
                print(f"MAX: TP{TP_SELL['tp']} {TP_SELL['spx']} hit inside the two hours at {bid}. Holding, sells at two hours")
            if time.time() - FLIP_CHK > 30:
                FLIP_CHK = time.time()
                if opposite_alert_since(FILL_AT):
                    reason = "flip"
                    break
        elif AM_WITH:
            # Dec 15 night (Titi): 0DTE, hold to the close until the chart stop breaks.
            # Dec 17 (Titi): the "+100% stalls for 10 minutes" sale is off for SPX ("i think this is messing it up"); Take protects the gains.
            if entry * 2.0 <= AM_BEST < entry * 3.0 and time.time() - AM_BEST_T >= 600:
                reason = "+100% stall (10 min, no new high)"
                break
        else:
            if bid and bid >= entry * 1.5 and not _h5:
                reason = "+50% (against the trend)"
                break
            # Dec 16 (Titi): "they should sell at 20% if 50% isnt reached". Once up +25% the stop sits at +20%; no breakeven at +10%
            # any more (was +10% -> 0, +20% -> +10%, +30% -> +20%, +40% -> +30%). On from minute 5, also during today's 15 minute hold:
            # the 10:50 calls had no profit lock during the hold and were sold at -51% and -45% when it ended.
            if AM_BEST >= entry * 1.25 and not _h5:
                st = max(st, entry * 1.2)
        sp = tick_dn(st)
        if STOP_ID is None and left > 0 and sp > 0:
            STOP_ID, STOP_PX = place_stop(left, sp), sp
        elif STOP_ID and sp > STOP_PX + 1e-9:
            if not move_stop(sp):
                reason = "EXIT"
                break
        if bid and st >= entry and bid <= st:
            reason = "step stop"
            break
        time.sleep(5)
        continue
    if MAX_EOD and bid:   # MAX at EOD (Titi, Dec 15 night), see the setup above
        # Dec 17 (Titi): 1,000%+ is taken above, OTM or ITM (was: only while OTM, Dec 15)
        if MAX_1330 and SYM.startswith("SPXW") and bid >= entry * 2.0:
            reason = "+100% taken"
            break
        if TP_EOD and tp_hit(spy):   # Dec 31 (Titi): Ella and Eden sell at TP1 against the trend, TP2 with it
            reason = f"TP{TP_SELL['tp']} hit"
            break
        if SYM.startswith("SPY") and QTY >= 2:
            # Dec 15 night (Titi): "sell one at 50, sell one at 100, hold runner and sell when gamma wall hit after we
            # already sold the other two"
            for _lvl, _n in ((1.5, 1), (2.0, 2)):
                if bid >= entry * _lvl and left >= 2 and (QTY - left) < _n and f"x{_n}" not in said:
                    said.add(f"x{_n}")   # one try each
                    px = sell(1)
                    if px:
                        banked.append((px, 1))
                        left -= 1
                        _t = trim_text(SYM, QTY - left, QTY, px, left)
                        draft(_t)
                        trade_post(SYM, _t)
            if spy and left == 1 and QTY - left >= 2:
                _hit = [(v, k) for v, k in MAX_LV if abs(spy - v) <= 0.10 or ((spy - v) * DIR > 0 and (spy - v) * DIR <= 0.25)]
                if _hit:
                    print("MAX: gamma level reached", _hit, "SPY", spy)
                    reason = f"gamma level {_hit[0][0]:g} hit"
                    break
                _rv = reversal_against()
                if _rv:
                    reason = f"5m {_rv} against the trade"
                    break
        time.sleep(1 if now().hour * 60 + now().minute >= LATE_OUT - 1 and now().second >= 50 else 5)   # 5 s keeps us under Alpaca's 200 calls a minute; every second from 15:58:50 so the sale goes out at 15:59:00 (Titi: out by 15:59:10)
        continue
    if SWEEP:   # Dec 14 (Titi): sweep hold, see above
        if spy and (spy - SWEEP["target"]) * DIR >= 0:
            reason = "PDL hit" if DIR == -1 else "PDH hit"
            break
        c5, t5 = close5()
        if c5 is not None and (c5 - SWEEP["bad"]) * DIR <= 0:   # Dec 14: a 5m close past the sweep extreme, not a wick
            reason = "sweep failed (5m close)"
            break
        sp = tick_dn(entry * 0.30)
        if STOP_ID is None and left > 0 and sp > 0:
            STOP_ID, STOP_PX = place_stop(left, sp), sp
        time.sleep(10)
        continue
    if TGT_HOLD:   # Dec 14 (Titi): Belle trades, chart stop on 5m closes, trust the targets
        if "t2" in said:
            reason = "Target 2"
            break
        c5, t5 = close5()
        if c5 is not None and (c5 - SPY_STOP) * DIR <= 0:
            print(f"5m close {c5} past Belle's stop {SPY_STOP} ({t5})")
            reason = "chart stop (5m close)"
            break
        st = entry if "t1" in said else entry * 0.30
        sp = tick_dn(st)
        if STOP_ID is None and left > 0 and sp > 0:
            STOP_ID, STOP_PX = place_stop(left, sp), sp
        elif STOP_ID and sp > STOP_PX + 1e-9:
            if not move_stop(sp):
                reason = "EXIT"
                break
        if bid and bid <= st and "t1" in said:
            reason = "breakeven"
            break
        time.sleep(10)
        continue
        gain = bid / entry - 1
        levels = ((0.20, "+20%"), (0.50, "+50%"), (1.00, "+100%, take partial"))
        if EOD:   # EOD (Titi, Oct 27): take partials at +100% and +200%, the trail is 15% below the best after +100%
            levels = ((0.20, "+20%"), (0.50, "+50%"), (1.00, "+100%, take partial, trail now 15% below the best"), (2.00, "+200%, take partial"))
        if REV_HOLD:
            levels = ((0.20, "+20%"), (0.50, "+50%"), (1.00, "+100%"), (2.00, "+200%"))
        W1_RUN = WIN1 and not EOD   # Nov 12 (Titi): Window 1 SPY keeps all 3 to +100%, sells 2 there, the last one runs
        if W1_RUN:
            levels = ((0.20, "+20%"), (0.50, "+50%"), (1.00, "+100%"))
        if LATE:   # Nov 12: afternoon trades never trim, the +100% post is made by the afternoon exit below
            levels = ((0.20, "+20%"), (0.50, "+50%"))
        if SYM.startswith("SPY") and not CT and 1.00 not in [x[0] for x in levels]:   # Dec 9: every SPY trade checks +100%
            levels = tuple(levels) + ((1.00, "+100%"),)
        for lvl, msg in levels:
            if gain >= lvl and lvl not in said:
                if SYM.startswith("SPY") and not CT and lvl in (0.50, 1.00) and time.time() - T_FILL < HOLD_SECS and peak < entry * 2.0:
                    continue   # Dec 10 (Titi): SPY 15 min hold, the trim waits until the hold ends
                said.add(lvl)
                # Dec 9 (Titi): SPY sells 1 at +50% and 1 at +100%, the last one is the runner (all windows, ORB included).
                # A sale already made (an ORB fib target) counts, so the runner is always kept. Scalps keep their +30% rule.
                spy_trim = SYM.startswith("SPY") and not CT and not (time.time() - T_FILL < HOLD_SECS and peak < entry * 2.0) and lvl in (0.50, 1.00) and left >= 2 and (QTY - left) < (1 if lvl == 0.50 else 2)
                if spy_trim or (not SYM.startswith("SPY") and lvl in ((1.00, 2.00) if EOD else (1.00,)) and left >= 2 and not FIB and not LATE and not CT):
                    n_sell = 1   # Nov 25 (Titi): SPY sells 1 at +100%, the other 2 ride (10 trades Nov 12 to 25: +$780; the 709C ran +1,967% after 2 were sold at +104%)
                    px = sell(n_sell)
                    if px:
                        banked.append((px, n_sell))
                        left -= n_sell
                        msg += f", sold {n_sell} of {QTY} at {px:.2f}, {left} left"
                        draft(trim_text(SYM, QTY - left, QTY, px, left))
                        trade_post(SYM, trim_text(SYM, QTY - left, QTY, px, left))   # Dec 14 (Titi): trims go to all three channels
                post(f"{LABEL} {msg}")
        stop = entry * (0.60 if W1_RUN and SYM.startswith("SPY") else 0.50 if EOD or WIN1 else 0.57)   # Nov 12 (Titi): Window 1 SPY stop -40% (87 trade test)   # starting stop 43% (Oct 20); Window 3 50% (Oct 29 backtest: +$212 vs +$19); Nov 4 (Titi): morning -50%
        trail = None
        if EOD and peak >= entry * 1.60 and not HOLD and not REV_HOLD and not TIER and not LATE:   # Window 3 (unchanged): breakeven at +60%
            stop = max(stop, entry)
            if "be" not in said:
                said.add("be")
                print(f"{LABEL} +60%, stop moved to breakeven {entry:.2f}")   # Dec 14 (Titi): no Discord post, log only
                draft(f"Stop moved to breakeven on SPY {SIDE_W} ({money(entry)}). No risk left on this one.\n@everyone")
        if not EOD and not HOLD and not TIER and not LATE and peak >= entry * 2.0:
            # morning runner rule (Oct 30): from +100% the broker stop holds breakeven plus a third of the best gain.
            # The 30% trail below the best only sells if the 3m IRL is broken (checked below), so pullbacks in a trend are held.
            stop = max(stop, entry, entry + (peak - entry) / 3)
            trail = peak * 0.70
            if "be" not in said:
                said.add("be")
                print(f"{LABEL} stop moved to {stop:.2f}")   # Dec 14 (Titi): no Discord post, log only
                draft(f"Stop moved to breakeven on SPY {SIDE_W} ({money(entry)}). No risk left on this one.\n@everyone")
        if EOD and not REV_HOLD and not TIER:   # EOD trail (Titi, Oct 27): fast spikes. 20% below the best from +30%, 15% below the best from +100%
            if peak >= entry * 1.30:
                stop = max(stop, peak * 0.80)
            if peak >= entry * 2.0:
                stop = max(stop, peak * 0.85)
        if HOLD:
            stop = entry * 0.40 if peak < entry * 2.0 else max(entry * 0.40, peak * 0.60)
        if REV_HOLD:
            stop = entry * 0.35 if peak < entry * 3.0 else max(entry * 0.35, peak * 0.75)
        if TIER:
            if LV_TAG is None and LV_AHEAD:
                sp_now = spy_price()
                if sp_now and (sp_now - LV_AHEAD[0][1]) * DIR >= 0:
                    LV_TAG = LV_AHEAD[0][0]
                    print(f"{LABEL}: SPY tagged the {LV_TAG} {LV_AHEAD[0][1]:.2f}, trail on")
            stop = entry * (0.50 if WIN1 else 0.60)   # Nov 4 (Titi): morning SPX stop -50% (dips of -46% and -48% ran to +74% and +122%); later -40%
            if peak >= entry * 3.0:
                stop = max(stop, entry * 1.15)
            if peak >= entry * 2.0:   # Nov 12 (Titi): no sale at +100%. The stop trails 30% below the best price, never under +40% (87 trade test: +$4,181 vs +$1,976)
                stop = max(stop, peak * 0.70)
                if "tier2.0" not in said and not LATE and not SPX15:   # Dec 10: SPX now locks +100% (message draft waiting for Titi)
                    said.add("tier2.0")
                    print(f"{LABEL} +100%\n\nHolding. Sells if it drops 30% from its best")   # Dec 14 (Titi): no Discord post, log only
            m5 = n.hour * 60 + n.minute
            if m5 % 5 == 0 and m5 != EMA_MIN:   # a 5m candle just closed
                EMA_MIN = m5
                side_now = ema200_side()
                if side_now == -DIR and EMA_PREV == DIR and not WIN1 and not LATE and not (SPX15 and time.time() - T_FILL < HOLD_SECS and peak < entry * 2.0):   # Nov 4 (Titi): no 200 EMA exit on morning trades
                    reason = "200 EMA"
                    break
                if side_now is not None:
                    EMA_PREV = side_now
        if time.time() - pos_chk > 30:   # Nov 3: Titi can close it from Discord with /out
            pos_chk = time.time()
            if not pos_open():
                reason = "/out"
                break
        # opposite Belle alert while this trade is open (Titi, Oct 16): no new trade, tighten this one
        if not warned and time.time() - last_chk > 30:
            last_chk = time.time()
            if opposite_alert_since(FILL_AT):
                if REV_HOLD:
                    reason = "flip"
                    break
                warned = True
                print(f"{LABEL}: Belle flipped sides, stop tightened to 10% under the current price")   # Dec 14 (Titi): no Discord post, log only
        if warned and not TIER and not WIN1:   # Nov 4 (Titi): morning trades do not tighten on an opposite alert. Nov 3 (Titi): the SPX test trade rides the full move, an opposite alert does not tighten it
            warn_stop = max(warn_stop, bid * 0.90)   # ratchets up only
            stop = max(stop, warn_stop)
        # Nov 6 (Titi): last ten minutes, sell at peak profit. From 15:50 ET, a trade up 20%+ sells on a 10% pullback from its best
        # (Nov 6: the 7380P ran from 1.15 to 7.40 between 15:50 and 15:55 ET, then closed at 2.65)
        if n.hour * 60 + n.minute >= LAST10 and peak >= entry * 1.2:
            stop = max(stop, peak * 0.90)
        if LATE:   # Nov 12 (Titi): afternoon exit, 13:30 ET on. -50% stop until +100%. Past +100% no sale: the stop trails
            # 20% below the best price (69 afternoon trades: kept +92% on average vs +70% with the 30% trail). Out at 15:59.
            stop, trail = entry * (0.40 if SYM.startswith("SPXW") else 0.50), None   # Dec 14 (Titi): SPX afternoon stop -60% after the hold (filter test: +$534 vs +$259 at -50%)
            if peak >= entry * 2.0:
                # Dec 14 (Titi): "we need all the gains till 15:59". No 20% trail in EOD any more; breakeven only (below)
                if "aft100" not in said and not SPX15:   # Dec 10: SPX now locks +100% (message draft waiting for Titi)
                    said.add("aft100")
                    print(f"{LABEL} +100%\n\nHolding. Sells if it drops 20% from its best")   # Dec 14 (Titi): no Discord post, log only
        HOLD15 = HOLD_ANY and time.time() - T_FILL < HOLD_SECS and peak < entry * 2.0   # Dec 1 (Titi): the hold ends once the trade reaches +100%, so the 30% trail is live (Dec 1 SPX 7300P passed +100% during the hold and gave it back)
        if HOLD15:   # Nov 30 (Titi): "hold all SPX positions at least 15m, they are selling too soon". No stop, trail or take profit in the first 15 minutes; only a -70% emergency stop
            stop, trail = entry * 0.30, None
        if CT and not HOLD15 and not LATE:   # Nov 25 (Titi): scalp against the daily trend. -30% stop, all out at +30% (Dec 15: not EOD)
            stop, trail = entry * 0.70, None
            if bid >= entry * 1.30:
                reason = "scalp +30%"
                break
        if SPX15 and peak >= entry * 2.0:   # Dec 10 (Titi): "sell at 100 for SPX, but if it pushes past, sell at 200%". All day.
            # Once SPX reaches +100% the stop locks at +100% (a pullback sells there); if it keeps going, all out at +200%.
            # (Our SPX trades that reached +100%: Penny's average exit was +82% morning, +56% EOD.)
            stop = max(stop, entry)   # Dec 11 15:00 (Titi): "leave the stop at break even until we see 200%". After +100% the stop is breakeven, then all out at +200%
            if "spx100" not in said:   # Dec 10: draft approved by Titi
                said.add("spx100")
                print(f"{LABEL} +100%\n\nStop moved to breakeven.")   # Dec 14 (Titi): no Discord post, log only
            # Dec 14 (Titi): "remove the 200%". No all-out at +200% any more; the runner rides on the breakeven stop
            # (and the +1,000% floor past +1,500%). Dec 14 Eden SPX 7010P sold +221%, kept going to +265%.
        if SYM.startswith("SPY") and not CT:   # Dec 9 (Titi): SPY stop, all day: -50% to start, breakeven at +100%,
            # from +200% trail hard 30% below the best. Replaces the older SPY stops above. The opposite-alert tightening
            # and the last-ten-minutes rule still apply.
            stop = entry * 0.50
            if peak >= entry * 2.0:
                stop = max(stop, entry)
            if peak >= entry * 3.0 and not LATE:   # Dec 14 (Titi): EOD keeps the gains to the exit time, no 30% trail
                stop = max(stop, peak * 0.70)
            if warned and not WIN1:
                stop = max(stop, warn_stop)
            if n.hour * 60 + n.minute >= LAST10 and peak >= entry * 1.2:
                stop = max(stop, peak * 0.90)
            if HOLD15:   # Dec 10 (Titi): SPY held 15 min like SPX, only the -70% emergency stop
                stop = entry * 0.30
        if peak >= entry * 16.0:   # Nov 25 (Titi): past +1,500% the stop never goes under +1,000%
            stop = max(stop, entry * 11.0)
        if LATE:   # Dec 15 (Titi): "EOD is a lotto". From 13:30 ET no stop at all, SPX and SPY: held to 15:59
            stop, trail = 0.0, None
        # keep the broker stop at the floor, only ever moving it up
        sp = tick_dn(stop)
        if STOP_ID is None and left > 0 and sp > 0:
            STOP_ID, STOP_PX = place_stop(left, sp), sp
        elif STOP_ID and sp > STOP_PX + 1e-9:
            if not move_stop(sp):
                reason = "EXIT"
                break
        if trail and stop < bid <= trail and irl_broken():
            reason = "trail"
            break
        if bid <= stop:
            reason = "flip" if warned and stop == warn_stop else ("trail" if peak >= entry * 1.3 and stop > entry else ("breakeven" if stop >= entry else ("step stop" if stop >= entry * 0.80 - 1e-9 else "43% stop")))
            break
    time.sleep(2 if EOD or CT or n.hour * 60 + n.minute >= LAST10 else 10)   # EOD and the last ten minutes check every 2 seconds (Titi, Oct 27, Nov 6)

# 3) exit
if STOP_FILL is None and (reason == "/out" or not pos_open()):
    _ss = stop_sold()
    if _ss:
        STOP_FILL, STOP_PX = _ss
        reason = "EXIT"
if STOP_FILL is None and (reason == "/out" or not pos_open()):   # closed from Discord with /out or /lockout
    reason, exitp = "/out", last_sell_fill()
elif reason == "EXIT" or STOP_FILL is not None:
    exitp = STOP_FILL
    if reason != "EXIT":
        reason = "EXIT"
else:
    exitp = sell(left)
    if exitp is None and STOP_FILL is not None:   # the stop filled while Penny was cancelling it
        exitp, reason = STOP_FILL, "EXIT"
if exitp is not None and banked:
    exitp = (sum(p * q for p, q in banked) + exitp * left) / QTY   # average exit over all contracts
best = (peak / entry - 1) * 100
if exitp is None:
    post(f"PENNY {LABEL}: exit not confirmed, check Alpaca ({reason})")
else:
    # Dec 14 (Titi, approved): ✅ / ➖ / 🛑 with the % and why. A sale by Sage is posted by Sage.
    _sage = False
    if reason == "/out":
        try:
            _od = requests.get(f"{TRADE}/v2/orders", headers=H, timeout=10, params={"status": "closed", "symbols": SYM, "side": "sell", "direction": "desc", "limit": 5}).json()
            _sage = any(str(x.get("client_order_id") or "").startswith("sage-") for x in (_od if isinstance(_od, list) else [])[:1])
        except Exception:
            pass
    _sp = f"SPY {SPY_STOP:.2f}" if SPY_STOP else "Belle's stop"
    if reason == "EXIT":
        _w = ("the option stop" if AM and STOP_PX and STOP_PX <= entry * 0.45 else   # Dec 31 (Titi): students are told -50%, the bots' number is not posted
              "the -70% emergency stop" if STOP_PX and STOP_PX <= entry * 0.31 else
              "came back to the entry after +100% (breakeven rule)" if STOP_PX and abs(STOP_PX - entry) <= 0.05 else
              f"dropped from its best, trail stop at ${STOP_PX:.2f}" if STOP_PX and STOP_PX > entry else
              f"the {round((1 - (STOP_PX or entry * 0.5) / entry) * 100)}% stop")
    else:
        _w = {"last hour turn": "fast drop off the high", "15:57": "out by the close", "hold 15:55": "out by the close", "stop": f"SPY crossed Belle's stop {_sp}",
              "trail": "dropped from its best (trail)", "breakeven": "came back to the entry after Target 1 (breakeven)",
              "chart stop (5m close)": f"a 5m candle closed past Belle's stop {_sp}", "sweep failed (5m close)": "a 5m candle closed back past the sweep high",
              "PDL hit": "sweep target PDL hit", "PDH hit": "sweep target PDH hit", "Target 2": "Target 2 hit", "target": "Target hit",
              "flip": "Belle alerted the other way", "scalp +30%": "scalp, +30% taken", "/out": "closed by hand (/out)"}.get(reason, reason)
    if not _sage:
        trade_post(SYM, exit_text(LABEL, entry, exitp, _w, LATE, bool(banked)))
save(entry, exitp, peak, reason)
if exitp is not None:
    pct = (exitp / entry - 1) * 100
    draft(exit_text(LABEL, entry, exitp, _w, LATE, bool(banked)))   # Dec 15 night (Titi, approved)
    if pct < 0 and best < 20:
        tail = f"Setup failed, stopped at {pct:+.0f}%. Risk was managed."
    else:
        tail = (f"Setup delivered, max profits were {best:.0f}%. 🧀" if best > 100 else
                f"Solid setup, max profits were {best:.0f}%." if best >= 50 else
                f"Not satisfied with setup as max profits were {best:.0f}% only.")
    draft(f"Just a note. I am fully hands off here. No active position remaining in SPY.\n\nI will let markets settle before alerting the next setup.\n\n{tail}\n@everyone")

# 4) re-entry removed Nov 12 (Titi): it only fired after the old breakeven and 43% stops, and the 87 trade test lost (2 wins in 18).
# Dec 15 night (Titi): re-entry is back for the new morning rules. "reentry on pops if stops isnt hit or off EMAs".
# After a morning trade is sold for profit-taking (stall, step stop, +50%, IRL, +100% lock), Penny buys again when a 5m SPY
# candle tags the 13 or 50 EMA and closes back in the trade's direction, as long as Belle's chart stop has not broken
# (a 5m close past it ends the watch). At most 2 re-entries per setup, none after 15:45 ET. Same stop and targets.
# Not after the chart stop, the -70% emergency stop or the ADR level (target reached).
import re as _re  # noqa: E402


def reentry_text(sym, first, px, t_first, pct, direction, stop, targets, spy, ratio, ct=False, late=False):
    """Dec 17 (Titi, approved): tight like #belle-drafts. SPX trades show SPX numbers. Only a target price has not reached yet."""
    spx = sym.startswith("SPXW")
    name = lambda y: f"{'SPX' if y.startswith('SPXW') else 'SPY'} {int(y[-8:]) / 1000:g}{y[-9]}"
    lv = lambda v: f"SPX {v * ratio:,.0f}" if spx else f"SPY {v:.2f}"
    nxt = next((t for t in targets if t and (t - spy) * direction > 0), None)
    plan = "Out at +50%, or +20% if it pulls back" if ct else ("Sell 1 at +50%, 1 at +100%, hold the last one" if not spx else "Holding, out by 15:59 ET")
    same = "same strike" if sym == first else f"new strike (first was {name(first)})"
    L = ["RE-ENTRY \U0001F501", f"{name(sym)} @ {money(px)}", f"Same trade from {t_first} ET, {same}", f"First one {'UP +' if pct >= 0 else ''}{pct:.0f}%", "@everyone", "",
         f"Stop: {lv(stop)[:3]} {'under' if direction == 1 else 'over'} {lv(stop)[4:]}"]
    if nxt:
        L.append(f"Target: {lv(nxt)}")
    return "\n".join(L + [plan] + (["Small size, only money you're OK losing"] if late else []))


def re_taken(root, cp, minutes=5):
    """True when any re-entry on the same root and side was bought in the last few minutes. A failed check never blocks."""
    try:
        t0 = dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=minutes)
        od = requests.get(f"{TRADE}/v2/orders", headers=H, timeout=10,
                          params={"status": "all", "direction": "desc", "limit": 100, "after": t0.strftime("%Y-%m-%dT%H:%M:%SZ")}).json()
        return any(str(o.get("client_order_id") or "").startswith("penny-re-") and o.get("side") == "buy" and o["symbol"].startswith(root)
                   and o["symbol"][-9] == cp and o.get("status") not in ("canceled", "rejected", "expired") for o in od if isinstance(o, dict))
    except Exception as e:
        print("re-entry check failed", type(e).__name__)
        return False


_RE_N = int((_re.search(r" RE(\d)", LABEL) or [None, "0"])[1])
_RE_OK = reason in ("+100% stall (10 min, no new high)", "step stop", "+100% lock", "+50% (against the trend)", "IRL (5m close)", "fast drop off the high") or (
    reason == "EXIT" and STOP_PX and STOP_PX >= entry - 1e-9)
# Dec 16 (Titi): "max should work all times of day". An afternoon trade sold for profit can be bought back the same way.
_RE_OK = _RE_OK or (MAX_EOD and (reason in ("+100% taken", "+1,000% taken") or reason.startswith("gamma level") or reason.endswith("against the trade")))
if (AM or MAX_EOD) and exitp is not None and _RE_OK and _RE_N < 2 and SPY_STOP:
    from penny_common import pick as _pick, buy as _buy, tick as _tick, dispatch as _dispatch, quotes as _quotes  # noqa: E402
    print(f"re-entry watch #{_RE_N + 1}: 5m tag of the 13/50 EMA, stop SPY {SPY_STOP}")
    _seen = None
    while now().hour * 60 + now().minute < 945:
        try:
            _bb = _spy5(dt.datetime.combine(now().date(), dt.time(9, 30), ET), dt.datetime.now(ET))
            _done = [b for b in _bb if b["T"] + dt.timedelta(minutes=5) <= dt.datetime.now(ET)]
        except Exception:
            _done = []
        if len(_done) >= 15 and _done[-1]["t"] != _seen:
            _seen = _done[-1]["t"]
            _b = _done[-1]
            if (_b["c"] - SPY_STOP) * DIR <= 0:
                print("chart stop broke on a 5m close, no re-entry")
                break
            _cl = [b["c"] for b in _done]
            def _ema(n):
                k, e = 2 / (n + 1), _cl[0]
                for c in _cl[1:]:
                    e = c * k + e * (1 - k)
                return e
            _tag = None
            for _n in (13, 50):
                _e = _ema(_n)
                if (DIR == 1 and _b["l"] <= _e < _b["c"]) or (DIR == -1 and _b["h"] >= _e > _b["c"]):
                    _tag = _n
                    break
            if _tag:
                _root = "SPXW" if SYM.startswith("SPXW") else "SPY"
                if _root == "SPY" and now().hour * 60 + now().minute >= 810:   # Dec 30 (Titi): EOD is SPX only (was from 14:30 ET)
                    print("no SPY from 13:30 ET, no re-entry")
                    break
                _late = now().hour * 60 + now().minute >= 810
                _lo, _hi = (0.30, 0.60) if _root == "SPY" else ((0.70, 2.00) if _late else (0.70, 2.80))   # Dec 31 (Titi): $280 before 13:30 ET
                _px = _b["c"] * SPX_R if _root == "SPXW" else _b["c"]
                # Dec 15 night (Titi): "same contracts same pricing": the same contract again, same quantity, while its
                # price is in Penny's band; otherwise Penny's strike rule inside the same band
                _a = ((_quotes([SYM]) or {}).get(SYM) or {}).get("ap")
                _c = {"sym": SYM, "k": float(SYM[-8:]) / 1000, "ask": _a} if _a and _lo <= _a <= _hi else \
                    _pick(now().date(), _root, SYM[-9], _px, _lo, _hi, 5 if _root == "SPXW" else 1)
                if not _c:
                    print("re-entry: nothing in the price band, still watching")
                    time.sleep(30)
                    continue
                # Dec 29 (Titi, approved): one signal, one buy. Several Max runs can see the same 5m tag (Dec 18, 23 and 28 bought it 2 or 3 times)
                time.sleep(int(os.environ.get("GITHUB_RUN_ID", "0") or 0) % 6 * 2)   # runs do not check at the same second
                if re_taken(_root, SYM[-9]):
                    print("re-entry: another run just bought this signal, skipping")
                    break
                _lim = _tick(_c["ask"], "SPX" if _root == "SPXW" else "SPY")
                _oid = _buy("re", _c["sym"], QTY, _lim, "SPX" if _root == "SPXW" else "SPY")
                if _oid:
                    _base = _re.sub(r" RE\d", "", LABEL).replace(" CT", "")
                    _lab = f"{_base.split(' ')[0]} {_c['k']:g}{SYM[-9]}" + (" ORB" if " ORB" in _base else "") + f" RE{_RE_N + 1}" + (" CT" if CT else "")
                    _why = f"Re-entry {_RE_N + 1}: 5m tag of the {_tag} EMA, Belle's stop SPY {SPY_STOP:.2f} not hit"
                    trade_post(_c["sym"], reentry_text(_c["sym"], SYM, _lim, T_IN, (exitp / entry - 1) * 100, DIR, SPY_STOP, (SPY_T1, SPY_T2, SPY_T3), _b["c"], SPX_R, (not AM_WITH) if AM and SPX15 else CT, _late))
                    _dispatch("re", _oid, _c["sym"], _lab, SIDE_W, SPY_STOP, SPY_T1 or 0.0, _why,
                              SPY_T2 if SPY_T3 else None, SPY_T3 if SPY_T3 else None)
                    print("re-entry bought:", _lab, _lim)
                break
        time.sleep(30)


# Dec 14 (Titi): Belle's targets still get their Discord post after Penny is out (Dec 14 10:50 puts: stopped at 11:18,
# Target 1 hit after). Watch SPY until 15:59 ET.
if TGT_BOT and SPY_T1 and not ("t1" in said and (not SPY_T2 or "t2" in said)):
    while now().hour * 60 + now().minute < 959:
        try:
            spy = spy_price()
        except Exception:
            spy = None
        if spy and "t1" not in said and (spy - SPY_T1) * DIR >= 0:
            said.add("t1"); tgt_post(1, spy)
        if spy and SPY_T2 and "t1" in said and "t2" not in said and (spy - SPY_T2) * DIR >= 0:
            said.add("t2"); tgt_post(2, spy)
        if "t1" in said and (not SPY_T2 or "t2" in said):
            break
        time.sleep(20)
