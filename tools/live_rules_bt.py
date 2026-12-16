"""Full-history test of the rules live on Dec 16 2026. Read only: no orders, no Discord, writes nothing.
Every Penny trade in results/peaks.csv (Oct 20 to Dec 15) is replayed on 1-minute option bars with Max's current exits
(bots/belle_manage.py) and a few alternatives. Prints one CSV line per trade; the summary is done offline."""
import collections, csv, datetime as dt, os, time
import requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York")
D = "https://data.alpaca.markets"
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
def et(s): return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(ET)
def get(path, p, sym=None):
    out, tok = [], None
    while True:
        q = dict(p, limit=10000)
        if tok: q["page_token"] = tok
        for _try in range(8):   # free plan: 200 calls a minute, so wait and ask again
            time.sleep(0.31)
            r = requests.get(D + path, headers=H, params=q, timeout=60)
            if r.status_code == 200: break
            time.sleep(10)
        j = r.json()
        b = j.get("bars") or []
        out += (b.get(sym) or []) if isinstance(b, dict) else b
        tok = j.get("next_page_token")
        if not tok: return out
def mss(g):
    sh = sl = tr = None
    for j in range(len(g)):
        i = j - 2
        if i >= 2:
            if g[i][0] > max(g[i-2][0], g[i-1][0], g[i+1][0], g[i+2][0]): sh = g[i][0]
            if g[i][1] < min(g[i-2][1], g[i-1][1], g[i+1][1], g[i+2][1]): sl = g[i][1]
        if sl is not None and g[j][2] < sl and tr != -1: tr = -1
        elif sh is not None and g[j][2] > sh and tr != 1: tr = 1
    return tr or 0
def ema(v, n):
    k, m = 2 / (n + 1), v[0]
    for x in v[1:]: m = x * k + m * (1 - k)
    return m
S5 = [dict(b, T=et(b["t"])) for b in get("/v2/stocks/SPY/bars", {"timeframe": "5Min", "feed": "iex", "start": "2026-09-01T00:00:00Z", "end": "2026-12-16T01:00:00Z"})]
S5 = [b for b in S5 if dt.time(9, 30) <= b["T"].time() < dt.time(16, 0)]
DAY = [dict(b, d=b["t"][:10]) for b in get("/v2/stocks/SPY/bars", {"timeframe": "1Day", "feed": "iex", "start": "2026-08-15T00:00:00Z", "end": "2026-12-16T01:00:00Z"})]
tg = collections.defaultdict(list)
for r in csv.DictReader(open("data/penny_targets_all.csv")):
    if r["symbol"]: tg[(et(r["created"]).date(), r["symbol"])].append((et(r["created"]), r["spy_stop"], r["label"]))
for r in csv.DictReader(open("results/exit_rules_inputs.csv")):
    d0 = dt.date.fromisoformat(r["date"]); h, m = map(int, r["time_et"].split(":"))
    tg[(d0, r["contract"])].append((dt.datetime.combine(d0, dt.time(h, m), ET), r["stop_spy"], ""))
cache = {}
print("ROW,date,time,sym,side,qty,entry,actual_pct,live_pct,live_why,hold_pct,s50_pct,be100_pct,trail30_pct,tp100_pct,tp200_pct,trim_pct,peak_pct,otm,dtrend,ct,vs_open,vs_pdc,ema1450,m1h,m4h,adr_used,stop_known,md")
for p in csv.DictReader(open("results/peaks.csv")):
    if p["source"] != "penny" or not p["entry"] or not p["sold"]: continue
    day = dt.date.fromisoformat(p["date"]); hh, mm = map(int, p["time_et"].split(":"))
    te = dt.datetime.combine(day, dt.time(hh, mm), ET); m0 = hh * 60 + mm
    sym, e, q = p["contract"], float(p["entry"]), int(float(p["qty"] or 1))
    d = 1 if sym[-9] == "C" else -1; spx = sym.startswith("SPXW"); k = int(sym[-8:]) / 1000
    c = sorted(tg.get((day, sym), []), key=lambda z: abs((z[0] - te).total_seconds()))
    c = c[0] if c and abs((c[0][0] - te).total_seconds()) <= 600 else None
    stop = None
    try: stop = float(c[1]) if c else None
    except ValueError: pass
    if day not in cache:
        t0, t1 = dt.datetime.combine(day, dt.time(9, 30), ET), dt.datetime.combine(day, dt.time(16, 0), ET)
        s1 = [dict(b, T=et(b["t"])) for b in get("/v2/stocks/SPY/bars", {"timeframe": "1Min", "feed": "iex", "start": t0.isoformat(), "end": t1.isoformat()})]
        cache[day] = {b["T"]: b for b in s1}
    s1 = cache[day]
    hist = [b for b in S5 if b["T"] + dt.timedelta(minutes=5) <= te]
    tday = [b for b in hist if b["T"].date() == day]
    px = tday[-1]["c"] if tday else hist[-1]["c"]
    opn = next(b["o"] for b in S5 if b["T"].date() == day)
    prev = [b for b in DAY if b["d"] < str(day)]
    pdc = prev[-1]["c"]
    tr, n = 0, 0
    for b in reversed(prev):
        x = 1 if b["c"] > b["o"] else -1
        if not tr: tr = x
        if x != tr: break
        n += 1
    if n < 2: tr = 0
    tod = 1 if px > opn else (-1 if px < opn else 0)
    rng = collections.OrderedDict()
    for b in hist:
        if b["T"].date() < day:
            r = rng.get(b["T"].date(), [b["h"], b["l"]]); rng[b["T"].date()] = [max(r[0], b["h"]), min(r[1], b["l"])]
    adr = sum(h - l for h, l in list(rng.values())[-10:]) / 10
    g60, g240, gd = collections.OrderedDict(), collections.OrderedDict(), collections.OrderedDict()
    for b in hist:
        i = b["T"].hour * 60 + b["T"].minute - 570
        for g, key in ((g60, (b["T"].date(), i // 60)), (g240, (b["T"].date(), i // 240)), (gd, b["T"].date())):
            if g is gd and key == day: continue
            x = g.get(key); g[key] = [b["h"], b["l"], b["c"]] if x is None else [max(x[0], b["h"]), min(x[1], b["l"]), b["c"]]
    m1, m4, md = mss(list(g60.values())), mss(list(g240.values())), mss(list(gd.values()))
    ct = m0 < 900 and tr != 0 and tr != d and tod != d and not (m1 == m4 == md == d)
    cl = [b["c"] for b in hist][-300:]
    ema_ok = (ema(cl, 14) - ema(cl, 50)) * d > 0
    hi = max([b["h"] for b in tday] or [px]); lo = min([b["l"] for b in tday] or [px])
    adr_on = (hi - lo) < adr; used = (hi - lo) / adr
    irl = None
    for i in range(len(tday) - 2, 0, -1):
        if d == 1 and tday[i]["l"] < tday[i-1]["l"] and tday[i]["l"] <= tday[i+1]["l"]: irl = tday[i]["l"]; break
        if d == -1 and tday[i]["h"] > tday[i-1]["h"] and tday[i]["h"] >= tday[i+1]["h"]: irl = tday[i]["h"]; break
    ob = [dict(b, T=et(b["t"])) for b in get("/v1beta1/options/bars", {"symbols": sym, "timeframe": "1Min", "start": te.isoformat(), "end": dt.datetime.combine(day, dt.time(16, 0), ET).isoformat()}, sym)]
    ob = [b for b in ob if b["T"] > te]   # first full minute after the fill
    if not ob: print('NOBARS', day, p['time_et'], sym); continue
    last = ([b for b in ob if b["T"].time() <= dt.time(15, 59)] or ob)[-1]["c"]
    out = {}
    # simple alternatives
    def walk(kind):
        best, left, bank = e, q, 0.0
        for b in ob:
            if b["T"].time() >= dt.time(15, 59): return (bank + b["c"] * left) / q
            lo_b, hi_b = min(b["o"], b["c"]), max(b["o"], b["c"])
            l = b["l"] if b["l"] >= lo_b * .5 else lo_b; h = b["h"] if b["h"] <= hi_b * 2 else hi_b
            st = 0.0; held = (b["T"] - te).total_seconds() < 900
            if kind == "s50": st = .3 * e if held else .5 * e
            if kind == "be100" and best >= 2 * e: st = e
            if kind == "trail30":
                st = .3 * e if held and best < 2 * e else .5 * e
                if best >= 2 * e: st = max(e, best * .7)
            if st and l <= st: return (bank + min(st, b["o"]) * left) / q
            if kind == "tp100" and h >= 2 * e: return 2 * e
            if kind == "tp200" and h >= 3 * e: return 3 * e
            if kind == "trim":
                for lv, nn in ((1.5, 1), (2.0, 2)):
                    if h >= lv * e and left >= 2 and q - left < nn: bank += lv * e; left -= 1
            best = max(best, h)
        return (bank + last * left) / q
    def live():
        if m0 >= 810: return last, "15:59"
        best, best_t, left, bank, H_, L_, lock = e, te, q, 0.0, hi, lo, .3 * e
        spy3 = not spx and q >= 2 and not ct
        for b in ob:
            t = b["T"]
            if t.time() >= dt.time(15, 59): return (bank + b["c"] * left) / q, "15:59"
            lo_b, hi_b = min(b["o"], b["c"]), max(b["o"], b["c"])
            l = b["l"] if b["l"] >= lo_b * .5 else lo_b; h = b["h"] if b["h"] <= hi_b * 2 else hi_b
            if l <= lock: return (bank + min(lock, b["o"]) * left) / q, ("-70%" if lock <= .31 * e else "step stop")
            s = s1.get(t)
            if s:
                H_, L_ = max(H_, s["h"]), min(L_, s["l"])
                if t.minute % 5 == 4:
                    if stop and (s["c"] - stop) * d <= 0: return (bank + b["c"] * left) / q, "chart stop"
                    if ct and irl is not None and (s["c"] - irl) * d < 0: return (bank + b["c"] * left) / q, "IRL"
                if not ct and not spy3 and adr_on and ((d == 1 and s["h"] >= L_ + adr) or (d == -1 and s["l"] <= H_ - adr)): return b["c"], "ADR"
            if h > best: best, best_t = h, t
            if spy3:
                if (t - te).total_seconds() >= 900 or best >= 2 * e:
                    for lv, nn in ((1.5, 1), (2.0, 2)):
                        if h >= lv * e and left >= 2 and q - left < nn: bank += lv * e; left -= 1
            elif not ct:
                if 2 * e <= best < 3 * e and (t - best_t).total_seconds() >= 600: return b["c"], "stall"
            else:
                if h >= 1.5 * e: return 1.5 * e, "+50%"
                for a_, k_ in ((1.4, 1.3), (1.3, 1.2), (1.2, 1.1), (1.1, 1.0)):
                    if best >= a_ * e: lock = max(lock, k_ * e); break
        return (bank + last * left) / q, "15:59"
    lv, why = live()
    pc = lambda v: f"{(v / e - 1) * 100:.0f}"
    peak = max(b["h"] if b["h"] <= max(b["o"], b["c"]) * 2 else max(b["o"], b["c"]) for b in ob)
    otm = (k - px * (10.03 if spx else 1)) * d * (1 if spx else 10)
    print(",".join(map(str, ["ROW", day, p["time_et"], sym, "C" if d == 1 else "P", q, e, pc(float(p["sold"])), pc(lv), why, pc(last), pc(walk("s50")), pc(walk("be100")), pc(walk("trail30")), pc(walk("tp100")), pc(walk("tp200")), pc(walk("trim")), pc(peak), f"{otm:.0f}", tr * d, int(ct), tod * d, 1 if (px - pdc) * d > 0 else -1, 1 if ema_ok else -1, m1 * d, m4 * d, f"{used:.2f}", int(stop is not None), md * d])), flush=True)
