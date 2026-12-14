"""SAGE, the seller (Titi, Nov 8 2026). Paper account only. No Discord posts (Penny already posts her exits).

The account is small, so every option position gets the same exits, whoever opened it:
  - take profit: sell everything at +100%
  - stop: sell at -50%
  - last ten minutes: from 15:50 ET, a position up 20%+ sells on a 10% pullback from its best
  - out by 15:57 ET, whatever the price
  - Nov 8 (Titi): at +100%, Sage checks the last closed 1H candle first. If the trend is strong (SPY 1H candle closed
    in the trade's direction with a body of at least half its range), she keeps the contract with a lock at +50% and
    a trail 30% below the best. Each new 1H close is checked again; a candle that is not strong anymore sells.
Runs on GitHub's schedule in two parts (09:20 to 12:45 ET and 12:40 to 16:00 ET), checks every 5 seconds.
Holding rules (4H direction, last 1H candle) come later.
Nov 10 (Titi): positions bought from 15:30 ET on (the 15:30 and 15:50 EOD entries) only get -50% and +500%, and stay to 15:59 ET.
"""
import datetime as dt
import os
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from penny_common import sweep_setup, trade_post, exit_text, spx_ratio  # noqa: E402  Dec 14 (Titi): Penny's sweep hold
from zoneinfo import ZoneInfo

import requests

ET = ZoneInfo("America/New_York")
TRADE = "https://paper-api.alpaca.markets"   # PAPER endpoint only
DATA = "https://data.alpaca.markets"
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
sweep_seen = {}
_spx_r = {}


def spx_itm(sym):
    """Dec 14 (Titi): SPX in the money is held to the close and left to cash-settle (Penny does the same)."""
    if not sym.startswith("SPXW"):
        return False
    try:
        d0 = now().date()
        if d0 not in _spx_r:
            _spx_r[d0] = spx_ratio(d0)
        spy = (requests.get(f"{DATA}/v2/stocks/SPY/trades/latest", headers=H, params={"feed": "iex"}, timeout=10).json().get("trade") or {}).get("p")
        k = int(sym[-8:]) / 1000
        px = spy * _spx_r[d0]
        return (k - px) > 0 if sym[-9] == "P" else (px - k) > 0
    except Exception:
        return False
belle_sym = {}   # Dec 14 (Titi): Belle's trades are managed by Penny only (one position manager)
TP, SL = 2.00, 0.50          # +100% and -50% of the entry price
LAST10, OUT = 950, 959       # 15:50 and 15:59 ET (Nov 30, Titi: out by 15:59, was 15:57)


def now():
    return dt.datetime.now(ET)


def mins():
    n = now()
    return n.hour * 60 + n.minute


part = os.environ.get("PART", "")
m0 = mins()
if not part:
    part = "am" if m0 < 760 else "pm"
END = 765 if part == "am" else 960        # am part to 12:45 ET, pm part to 16:00 ET
if now().weekday() > 4 or m0 >= END or m0 < 555:
    print(f"sage {part}: not its time ({now():%a %H:%M} ET)")
    sys.exit(0)
cal = requests.get(f"{TRADE}/v2/calendar", headers=H, params={"start": str(now().date()), "end": str(now().date())}, timeout=15).json()
if not cal or cal[0].get("date") != str(now().date()):
    print("market closed today")
    sys.exit(0)
# Nov 25 (Titi): half days. Out 5 minutes before the real close (12:55 ET on a 13:00 close)
CLOSE = int(cal[0]["close"][:2]) * 60 + int(cal[0]["close"][3:5]) if cal[0].get("close") else 960
OUT, LAST10 = min(OUT, CLOSE - 1), min(LAST10, CLOSE - 10)   # Nov 30 (Titi): out 1 minute before the close
END = min(END, CLOSE)


def positions():
    r = requests.get(f"{TRADE}/v2/positions", headers=H, timeout=10).json()
    return [p for p in (r if isinstance(r, list) else []) if p.get("asset_class") == "us_option" and float(p.get("qty", 0)) > 0]


def bid(sym):
    q = requests.get(f"{DATA}/v1beta1/options/quotes/latest", params={"symbols": sym, "feed": "indicative"}, headers=H, timeout=10).json()
    return ((q.get("quotes") or {}).get(sym) or {}).get("bp") or 0.0


def sell(p, why):
    sym, qty = p["symbol"], int(float(p["qty"]))
    # cancel Penny's open orders on this contract (her stop holds the quantity), then sell at market
    od = requests.get(f"{TRADE}/v2/orders", headers=H, params={"status": "open", "symbols": sym}, timeout=10).json()
    for o in od if isinstance(od, list) else []:
        requests.delete(f"{TRADE}/v2/orders/{o['id']}", headers=H, timeout=10)
    time.sleep(1)
    if not any(x["symbol"] == sym for x in positions()):
        print(f"{sym}: already closed")
        return
    r = requests.post(f"{TRADE}/v2/orders", headers=H, timeout=10, json={
        "symbol": sym, "qty": str(qty), "side": "sell", "type": "market", "time_in_force": "day",
        "client_order_id": f"sage-{why}-{int(time.time() * 1000)}"}).json()
    print(f"{now():%H:%M:%S} sold {qty} {sym} ({why}): {r.get('id') or r}")
    # Dec 14 (Titi, approved): Sage's sales post to Discord too, with the % and why
    try:
        time.sleep(2)
        f = requests.get(f"{TRADE}/v2/orders/{r['id']}", headers=H, timeout=10).json()
        px = float(f.get("filled_avg_price") or p.get("current_price") or 0)
        e = float(p["avg_entry_price"])
        od = requests.get(f"{TRADE}/v2/orders", headers=H, timeout=10, params={"status": "closed", "symbols": sym, "side": "buy", "direction": "desc", "limit": 5}).json()
        cid = next((str(o.get("client_order_id") or "") for o in (od if isinstance(od, list) else []) if o.get("filled_at")), "")
        who = "BELLE" if cid[6:10].isdigit() else (cid.split("-")[1].upper() if cid.startswith("penny-") else "")
        k = int(sym[-8:]) / 1000
        lab = f"{'SPX' if sym.startswith('SPXW') else 'SPY'} {k:g}{sym[-9]}" + (f" ×{qty}" if qty > 1 else "")
        m0 = entry_min(sym)
        hm_ = f"{m0 // 60:02d}:{m0 % 60:02d}" if m0 else ""
        w = {"sl50": "the -50% stop", "sl60": "the -60% EOD stop", "be": "came back to the entry after +100% (breakeven rule)",
             "trail30": "dropped 30% from its best after +200%", "1559": "out by the close (15:59)", "1544": "out at 15:44, before Alpaca's 15:45 SPY sell-off", "1557": "out by the close (15:57)",
             "tp100": "+100% taken", "trail": "dropped 30% from its best", "1h": "the 1H candle turned against it",
             "last10": "last 10 minutes, dropped 10% from its best"}.get(why, why)
        if px > 0:
            trade_post(sym, exit_text(f"{lab} · {who} {hm_} {'CALLS' if sym[-9] == 'C' else 'PUTS'}".replace("  ", " "), e, px, w, "", 'CALLS' if sym[-9] == 'C' else 'PUTS'))
    except Exception as ex:
        print("sage post failed", ex)


peak, held, h1_checked, entered = {}, {}, {}, {}
last_entry = {}   # Nov 13 (Titi): entry price of each open position, to spot a new trade on a contract traded earlier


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


def entry_min(sym):
    """Minute (ET) of the latest buy fill on this contract today."""
    if sym not in entered:
        od = requests.get(f"{TRADE}/v2/orders", headers=H, timeout=10,
                          params={"status": "closed", "symbols": sym, "after": f"{now().date()}T13:00:00Z", "limit": 50}).json()
        fills = [o["filled_at"] for o in (od if isinstance(od, list) else []) if o.get("side") == "buy" and o.get("filled_at")]
        _b = [o for o in (od if isinstance(od, list) else []) if o.get("side") == "buy" and o.get("filled_at")]
        if _b:
            _c = str(max(_b, key=lambda o: o["filled_at"]).get("client_order_id") or "")
            belle_sym[sym] = _c[:6] == "penny-" and _c[6:10].isdigit()   # Dec 14 (Titi): Belle's own trade
        t = dt.datetime.fromisoformat(max(fills).replace("Z", "+00:00")).astimezone(ET) if fills else None
        entered[sym] = t.hour * 60 + t.minute if t else 0
    return entered[sym]


def h1_strong(cp):
    """Last closed SPY 1H candle closed in the trade's direction with a body of at least half its range."""
    start = (now() - dt.timedelta(hours=6)).astimezone(dt.timezone.utc).isoformat()
    j = requests.get(f"{DATA}/v2/stocks/SPY/bars", headers=H, timeout=10,
                     params={"timeframe": "1Hour", "start": start, "feed": "iex", "limit": 20}).json()
    bars = [b for b in (j.get("bars") or [])
            if dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")) + dt.timedelta(hours=1) <= dt.datetime.now(dt.timezone.utc)]
    if not bars:
        return False, "no closed 1H candle"
    b = bars[-1]
    rng, body = b["h"] - b["l"], b["c"] - b["o"]
    up = cp == "C"
    ok = rng > 0 and (body > 0 if up else body < 0) and abs(body) >= 0.5 * rng
    return ok, f"1H {b['t'][11:16]} UTC o {b['o']:.2f} c {b['c']:.2f} body {abs(body) / rng * 100 if rng else 0:.0f}% of range"


print(f"sage {part} running until {END // 60:02d}:{END % 60:02d} ET")
while mins() < END:
    try:
        m = mins()
        ps = positions()
        live = {(p["symbol"], float(p["avg_entry_price"])) for p in ps}
        # Nov 13 (Titi): a contract that closed, or came back at a new entry price, starts fresh. The 7575C bought again at $0.55
        # was sold 5 seconds later on the 20% trail because Sage still held the best price of the earlier $1.15 trade.
        for s in [s for s in list(last_entry) if (s, last_entry[s]) not in live]:
            for d in (peak, held, h1_checked, entered, last_entry):
                d.pop(s, None)
        for p in ps:
            sym, entry = p["symbol"], float(p["avg_entry_price"])
            last_entry[sym] = entry
            b = bid(sym)
            if not b or not entry:
                continue
            if sym.startswith("SPXW") and 0 < entry_min(sym) < 810:
                continue   # Nov 12 (Titi): morning SPX belongs to Penny (no sale at +100%, 30% trail)
            if sym.startswith("SPY") and 0 < entry_min(sym) < 810:
                continue   # Nov 12 (Titi): morning SPY belongs to Penny (her scale out and runner). Sage sold these runners early
            entry_min(sym)
            if belle_sym.get(sym) and entry_min(sym) < 810:   # Dec 14 (Titi, idea 6): one manager for Belle's morning trades; EOD unchanged
                continue
            if sym not in sweep_seen and entry_min(sym) < 810:   # Dec 14 (Titi): a morning sweep hold belongs to Penny (hold to PDL / PDH), Sage leaves it
                sweep_seen[sym] = bool(sweep_setup(now().date(), 1 if sym[-9] == "C" else -1))
            if sweep_seen.get(sym):
                continue
            peak[sym] = max(peak.get(sym, entry), b)
            if entered.get("fe") is None:
                entered["fe"] = first_eod_min()
            fe = entered["fe"]
            hold_m = 30 if (fe is not None and entry_min(sym) >= 810 and abs(entry_min(sym) - fe) <= 3) else (15 if entry_min(sym) < 900 else 5)   # Dec 11 (Titi): 30 min hold on the first EOD alert
            if m < CLOSE - 1 and m - entry_min(sym) < hold_m:   # Dec 11 (Titi): same 15 min hold as Penny, SPY and SPX
                continue   # Nov 30 (Titi): SPX hold: Windows 1 and 2 (before 13:30 ET) 30 min, Window 3 (13:30 to 15:00) 15 min, Window 4 (15:00 on) 5 min (Penny keeps a -70% emergency stop)
            if entry_min(sym) >= 810 and spx_itm(sym):   # Dec 14 (Titi): SPX in the money = hold, cash settles at the close
                continue
            if entry_min(sym) >= 810:   # Nov 12 (Titi): afternoon (13:30 ET on), same exit as Penny. Sage is her backup here
                if m >= min(944 if sym.startswith("SPY") else 959, CLOSE - 1):   # Dec 14 (Titi): SPX to 15:59, SPY 15:44 (Alpaca sells SPY at 15:45)
                    sell(p, "1544" if sym.startswith("SPY") else "1559")
                elif sym.startswith("SPY") and peak[sym] >= entry * 2.0 and b <= entry:
                    sell(p, "be")        # Dec 9 (Titi): SPY breakeven from +100%
                elif not sym.startswith("SPY") and peak[sym] >= entry * 2.0 and b <= entry:
                    sell(p, "be")        # Dec 11 (Titi): SPX past +100%, breakeven stop until +200% (same as Penny)
                elif b <= entry * (SL if sym.startswith("SPY") else 0.40):   # Dec 14 (Titi): SPX afternoon -60% after the hold, same as Penny
                    sell(p, "sl50" if sym.startswith("SPY") else "sl60")
                continue
            if m >= OUT:
                sell(p, "1557")
            elif sym in held:
                hour = now().hour
                stop = max(entry * 1.5, peak[sym] * 0.70)   # lock +50%, trail 30% below the best
                if b <= stop:
                    sell(p, "trail"); held.pop(sym, None)
                elif h1_checked.get(sym) != hour and now().minute >= 1:   # a new 1H candle closed
                    h1_checked[sym] = hour
                    ok, why = h1_strong(sym[-9])
                    print(f"{now():%H:%M} {sym} 1H check: {'strong, keep' if ok else 'not strong, sell'} ({why})")
                    if not ok:
                        sell(p, "1h"); held.pop(sym, None)
            elif b >= entry * TP:
                ok, why = h1_strong(sym[-9])
                print(f"{now():%H:%M} {sym} +100%, 1H check: {'strong, keep' if ok else 'sell'} ({why})")
                if ok:
                    held[sym] = True; h1_checked[sym] = now().hour
                else:
                    sell(p, "tp100")
            elif b <= entry * SL:
                sell(p, "sl50")
            elif m >= LAST10 and peak[sym] >= entry * 1.2 and b <= peak[sym] * 0.90:
                sell(p, "last10")
    except Exception as e:
        print("sage error", e)
    time.sleep(5)
print("sage done")
