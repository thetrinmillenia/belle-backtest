"""Order block EOD backtest on real SPXW option prices (Titi, Dec 30 2026: "use order blocks, do EOD especially",
"1m OB on SPX and ES to help", "yes to OB opening and 50%"). Read only: no orders, no Discord. Writes results/ob_eod_bt.md.

Order blocks are rebuilt the LuxAlgo SMC way (tradingview.com/v/CnB3fSph):
  - swing high/low = a bar whose high (low) beats N bars on each side (N = 3)
  - a close through the last swing high makes a bullish OB: the candle with the lowest low between the swing and the break
    (mirror for bearish); candles of 2x ATR(200) or more have high and low swapped (LuxAlgo volatility filter)
  - an OB dies on a close past its far edge; it is traded on its first retest only
Setups tested, entries 15:00 to 15:55 ET, same-day OBs, entry at the OB open (near edge) or its 50% (CE):
  SPX 5m  : OBs on SPX 5m (data/GSPC.csv)
  ES 1m   : OBs on ES 1m (data/archive/ES_*_1m.csv), only when the last SPX 5m break of structure points the same way
  + EMA stack: also needs the SPX 5m EMAs stacked in the trade's direction (14 > 50 > 200 calls, 14 < 50 < 200 puts)
Stop 0.5 pt past the OB (in that chart's points). Exit at the R target, the stop, or 15:59.
Option: 0DTE SPXW about 10 pts OTM from the SPX 5m price, priced from Alpaca 1-minute option bars (indicative feed).
"""
import csv, glob, math, os, datetime as dt, requests
from collections import defaultdict

H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"], "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"]}
LEN, WIN0, WIN1, OTM = 3, 900, 955, 10
D = "$"


def load(path):
    out = defaultdict(list)
    with open(path) as fh:
        for r in csv.DictReader(fh):
            k = {c.lower(): v for c, v in r.items()}
            s = k["datetime"]
            out[s[:10]].append(dict(m=int(s[11:13]) * 60 + int(s[14:16]), o=float(k["open"]), h=float(k["high"]),
                                    l=float(k["low"]), c=float(k["close"])))
    return out


def parse(days):
    atr = prev = None
    for d in sorted(days):
        for x in days[d]:
            p = prev if prev is not None else x["o"]
            tr = max(x["h"] - x["l"], abs(x["h"] - p), abs(x["l"] - p))
            atr = tr if atr is None else (atr * 199 + tr) / 200
            hv = x["h"] - x["l"] >= 2 * atr
            x["ph"], x["pl"] = (x["l"], x["h"]) if hv else (x["h"], x["l"])
            prev = x["c"]


def stream(b):
    """Per bar: (i, OB list, last break of structure direction)."""
    top = bot = None
    obs, bos = [], 0
    for i, x in enumerate(b):
        if i >= 2 * LEN:
            k = i - LEN
            right, left = b[k + 1:i + 1], b[k - LEN:k]
            if b[k]["h"] > max(y["h"] for y in right) and b[k]["h"] >= max(y["h"] for y in left):
                top = dict(y=b[k]["h"], i=k, x=False)
            if b[k]["l"] < min(y["l"] for y in right) and b[k]["l"] <= min(y["l"] for y in left):
                bot = dict(y=b[k]["l"], i=k, x=False)
        if top and not top["x"] and x["c"] > top["y"]:
            top["x"], bos = True, 1
            j = min(range(top["i"], i), key=lambda q: b[q]["pl"])
            obs.append(dict(dir=1, lo=b[j]["pl"], hi=b[j]["ph"], born=i, used=False, dead=False))
        if bot and not bot["x"] and x["c"] < bot["y"]:
            bot["x"], bos = True, -1
            j = max(range(bot["i"], i), key=lambda q: b[q]["ph"])
            obs.append(dict(dir=-1, lo=b[j]["pl"], hi=b[j]["ph"], born=i, used=False, dead=False))
        yield i, obs, bos
        for o in obs:
            if (o["dir"] == 1 and x["c"] < o["lo"]) or (o["dir"] == -1 and x["c"] > o["hi"]):
                o["dead"] = True


spx = load("data/GSPC.csv")
parse(spx)
spx_bos, spx_px = {}, {}
for d, b in spx.items():
    for i, _, bos in stream(b):
        spx_bos[(d, b[i]["m"])] = bos
        spx_px[(d, b[i]["m"])] = b[i]["c"]
# SPX 5m EMAs 14/50/200 (RTH, like Titi's SPX chart)
_keys = sorted((d, x["m"]) for d in spx for x in spx[d])
_ema, _e = {}, {14: None, 50: None, 200: None}
for key in _keys:
    c = spx_px[key]
    for n in (14, 50, 200):
        _e[n] = c if _e[n] is None else c * 2 / (n + 1) + _e[n] * (1 - 2 / (n + 1))
    _ema[key] = dict(_e)
es = {}
for f in sorted(glob.glob("data/archive/ES_*_1m.csv")):
    d = os.path.basename(f).split("_")[1]
    b = load(f).get(d, [])
    b = [x for x in b if 570 <= x["m"] < 960]
    if len(b) > 300:
        es[d] = b
parse(es)


def last5(d, m):
    """The last closed SPX 5m bar before minute m: (break of structure dir, SPX price, EMA stack dir)."""
    m5 = m - m % 5 - 5
    for k in range(0, 30, 5):
        if (d, m5 - k) in spx_px:
            e = _ema[(d, m5 - k)]
            stack = 1 if e[14] > e[50] > e[200] else (-1 if e[14] < e[50] < e[200] else 0)
            return spx_bos.get((d, m5 - k), 0), spx_px[(d, m5 - k)], stack
    return 0, None, 0


def signals(src, mode):
    days = spx if src.startswith("SPX") else es
    step = 5 if src.startswith("SPX") else 1
    out = []
    for d in sorted(days):
        b = days[d]
        for i, obs, _ in stream(b):
            x = b[i]
            if not (WIN0 <= x["m"] < WIN1):
                continue
            for o in obs:
                if o["dead"] or o["used"] or o["born"] >= i:
                    continue
                e = (o["lo"] + o["hi"]) / 2 if mode == "50%" else (o["hi"] if o["dir"] == 1 else o["lo"])
                hit = (x["l"] <= e < b[i - 1]["l"]) if o["dir"] == 1 else (x["h"] >= e > b[i - 1]["h"])
                if not hit:
                    continue
                o["used"] = True
                bos, px, stack = last5(d, x["m"] + step)
                if src.startswith("ES") and bos != o["dir"]:
                    continue
                if "EMA" in src and stack != o["dir"]:
                    continue
                stop = o["lo"] - 0.5 if o["dir"] == 1 else o["hi"] + 0.5
                risk = abs(e - stop)
                if risk < 1 or px is None:
                    continue
                out.append(dict(day=d, i=i, m=x["m"], step=step, dir=o["dir"], e=e, stop=stop, risk=risk, spx=px, bars=b))
    return out


def chart_exit(s, rr):
    b, e, d, stop = s["bars"], s["e"], s["dir"], s["stop"]
    tgt = e + d * rr * s["risk"]
    for q in range(s["i"], len(b)):
        z = b[q]
        if z["m"] >= 959 - (s["step"] - 1):
            return 959, "15:59"
        sh = z["l"] <= stop if d == 1 else z["h"] >= stop
        th = z["h"] >= tgt if d == 1 else z["l"] <= tgt
        end = z["m"] + s["step"] - 1
        if q == s["i"]:
            if sh and ((z["c"] <= e) if d == 1 else (z["c"] >= e)):
                return end, "stop"
            if th and not sh:
                return end, f"{rr}R"
            continue
        if sh:
            return end, "stop"
        if th:
            return end, f"{rr}R"
    return 959, "15:59"


_cache = {}


def opt_bars(sym, day):
    if sym in _cache:
        return _cache[sym]
    off = 4 if day < "2026-11-02" else 5
    start = dt.datetime.fromisoformat(day) + dt.timedelta(hours=15 + off)
    p = {"symbols": sym, "timeframe": "1Min", "start": start.strftime("%Y-%m-%dT%H:%M:00Z"),
         "end": (start + dt.timedelta(minutes=60)).strftime("%Y-%m-%dT%H:%M:00Z"), "limit": 1000}
    bars = {}
    try:
        j = requests.get("https://data.alpaca.markets/v1beta1/options/bars", headers=H, params=p, timeout=30).json()
        for x in (j.get("bars") or {}).get(sym, []):
            t = dt.datetime.fromisoformat(x["t"].replace("Z", "")) - dt.timedelta(hours=off)
            bars[t.hour * 60 + t.minute] = x["c"]
    except Exception as ex:
        print("bars failed", sym, type(ex).__name__)
    _cache[sym] = bars
    return bars


def px_at(bars, m):
    for k in range(0, 6):
        if m - k in bars:
            return bars[m - k]
    return None


results = {}
for src in ("SPX 5m", "SPX 5m + EMA stack", "ES 1m", "ES 1m + EMA stack"):
    for mode in ("open", "50%"):
        rows = []
        for s in signals(src, mode):
            k = math.ceil((s["spx"] + OTM) / 5) * 5 if s["dir"] == 1 else math.floor((s["spx"] - OTM) / 5) * 5
            day = s["day"]
            sym = f"SPXW{day[2:4]}{day[5:7]}{day[8:10]}{'C' if s['dir'] == 1 else 'P'}{int(k * 1000):08d}"
            ob = opt_bars(sym, day)
            m_in = s["m"] + s["step"] - 1
            p_in = px_at(ob, m_in)
            if not p_in:
                continue
            r = dict(day=day, t=f"{m_in // 60:02d}:{m_in % 60:02d}", side="CALLS" if s["dir"] == 1 else "PUTS",
                     sym=sym, entry=p_in)
            for name, rr in (("2R", 2), ("1R", 1), ("hold", None)):
                m_out, why = chart_exit(s, rr) if rr else (959, "15:59")
                p_out = px_at(ob, min(m_out, 959)) or 0.0
                r[name] = round((p_out - p_in) * 100)
                r[name + "_why"] = why
            rows.append(r)
        results[(src, mode)] = rows

bot = []
try:
    with open("results/peaks.csv") as fh:
        for x in csv.DictReader(fh):
            if x["source"] != "penny" or not x["contract"].startswith("SPXW") or x["time_et"] < "13:30":
                continue
            try:
                bot.append((float(x["sold"]) - float(x["entry"])) * 100 * int(x["qty"]))
            except ValueError:
                pass
except FileNotFoundError:
    pass


def summ(lst, key):
    n = len(lst)
    if not n:
        return "0 trades"
    tot = sum(x[key] for x in lst)
    w = sum(1 for x in lst if x[key] > 0)
    return f"{n} trades, {round(100 * w / n)}% green, total {D}{tot:,}, avg {D}{round(tot / n):,}"


L = ["# Order block EOD backtest (real SPXW option prices)", "",
     "Entries 15:00 to 15:55 ET on the first retest of a same-day order block (LuxAlgo method, 3-bar swings), "
     "at the OB open or its 50%. ES 1m entries only when the last SPX 5m break of structure agrees. "
     "EMA stack = SPX 5m 14 > 50 > 200 for calls (14 < 50 < 200 for puts). "
     f"1 SPXW about {OTM} pts OTM, Alpaca 1-minute option prices (indicative feed). "
     "Exit at the R target or the stop (set on the chart), else 15:59.", "",
     "| Setup | Entry | 2R target | 1R target | Hold to 15:59 (no stop) |", "|---|---|---|---|---|"]
for (src, mode), rows in results.items():
    L.append(f"| {src} | {mode} | {summ(rows, '2R')} | {summ(rows, '1R')} | {summ(rows, 'hold')} |")
L += ["", "| Setup | Entry | Calls (2R) | Puts (2R) |", "|---|---|---|---|"]
for (src, mode), rows in results.items():
    L.append(f"| {src} | {mode} | {summ([x for x in rows if x['side'] == 'CALLS'], '2R')} | "
             f"{summ([x for x in rows if x['side'] == 'PUTS'], '2R')} |")
if bot:
    w = sum(1 for v in bot if v > 0)
    L += ["", f"EOD bots as traded (results/peaks.csv, SPX from 13:30 ET, Oct 20 to Dec 29): {len(bot)} trades, "
          f"{round(100 * w / len(bot))}% green, total {D}{round(sum(bot)):,}, avg {D}{round(sum(bot) / len(bot)):,}"]
for (src, mode), rows in results.items():
    L += ["", f"## {src}, entry at {mode}", "", "| Day | Entry ET | Side | Contract | Cost | 2R | 1R | Hold |",
          "|---|---|---|---|---|---|---|---|"]
    for x in rows:
        L.append(f"| {x['day']} | {x['t']} | {x['side']} | {x['sym']} | {D}{x['entry']:.2f} | "
                 f"{D}{x['2R']:,} ({x['2R_why']}) | {D}{x['1R']:,} ({x['1R_why']}) | {D}{x['hold']:,} |")
os.makedirs("results", exist_ok=True)
open("results/ob_eod_bt.md", "w").write("\n".join(L) + "\n")
print("\n".join(L[:20]))
