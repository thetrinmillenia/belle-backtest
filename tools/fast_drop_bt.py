"""Fast drop replay (handoff question 1). Test only, no orders. Penny's with-trend SPX mornings since Dec 16, first entries only
(re-entries and against-the-trend trades leave by other rules). 1-minute option bars, sale at the next minute's open, 1 contract."""
import csv, datetime as dt, os, requests
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York")
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"], "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"]}
RED = {"2026-12-16", "2026-12-23", "2026-12-30"}
VIX = {"2026-12-16": 25.40, "2026-12-17": 23.77, "2026-12-18": 20.38, "2026-12-21": 17.39, "2026-12-22": 17.00, "2026-12-23": 17.35,
       "2026-12-24": 15.68, "2026-12-28": 14.82, "2026-12-29": 15.43, "2026-12-30": 15.55}   # the close before the day
mm = lambda t: int(t[:2]) * 60 + int(t[3:5]); hm = lambda m: f"{m // 60}:{m % 60:02d}"

def bars(url, **p):
    out = []
    while True:
        j = requests.get(url, headers=H, params=p, timeout=30).json(); b = j.get("bars") or {}
        out += b if isinstance(b, list) else [x for v in b.values() for x in v]
        if not j.get("next_page_token"): break
        p["page_token"] = j["next_page_token"]
    for b in out: b["T"] = dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(ET); b["m"] = b["T"].hour * 60 + b["T"].minute
    return out

ROWS = [r for r in csv.DictReader(open("tools/fast_drop_in.csv")) if r["ct"] == "0" and r["re"] == "0"]
S5 = [b for b in bars("https://data.alpaca.markets/v2/stocks/SPY/bars", timeframe="5Min", feed="iex", start="2026-11-27T14:00:00Z", end=(dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=16)).isoformat(), limit=10000) if 570 <= b["m"] < 960]
e = None
DAY = defaultdict(list)
for b in S5:
    e = b["c"] if e is None else b["c"] * 2 / 51 + e * 49 / 51; b["e"] = e; DAY[str(b["T"].date())].append(b)
RNG = {d: max(b["h"] for b in v) - min(b["l"] for b in v) for d, v in DAY.items()}

def ctx(day, m, s):
    """What a 5m candle closed by minute m shows: (closed through the IRL, 50 EMA respected since 10:00, last close, ADR level reached)."""
    v = [b for b in DAY[day] if b["m"] + 5 <= m]
    if len(v) < 3: return False, False, None, False
    irl = None
    for i in range(len(v) - 2, 0, -1):
        a, b, c = v[i - 1], v[i], v[i + 1]
        if s == 1 and b["l"] < a["l"] and b["l"] <= c["l"]: irl = b["l"]; break
        if s == -1 and b["h"] > a["h"] and b["h"] >= c["h"]: irl = b["h"]; break
    w = [b for b in v if b["m"] >= 600]
    ok = len(w) >= 3 and (v[-1]["c"] - v[-1]["e"]) * s > 0 and sum((b["c"] - b["e"]) * s < 0 for b in w) / len(w) <= 0.10
    p = sorted(d for d in RNG if d < day)[-10:]; adr = sum(RNG[d] for d in p) / len(p)
    hi, lo = max(b["h"] for b in v), min(b["l"] for b in v)
    return irl is not None and (v[-1]["c"] - irl) * s < 0, ok, v[-1]["c"], hi - lo >= adr and ((v[-1]["c"] - (hi + lo) / 2) * s > 0)

def sim(r, B, how):
    day, s, e, t0, stop = r["date"], 1 if r["sym"][-9] == "C" else -1, float(r["entry"]), mm(r["time"]), float(r["stop"])
    ks = [m for m in sorted(B) if m > t0]; best = lb = 0.0; adr = False; v0 = ctx(day, t0, s)[3]
    for i, m in enumerate(ks):
        if m >= 959: return B[m]["o"], m, "15:59"
        b = B[m]; was = best = max(best, b["h"]); px = b["c"]; nx = ks[i + 1] if i + 1 < len(ks) else m; out = (B[nx]["o"], nx)
        if best >= e * 11 and (px >= e * 31 or px < e * 11 or px <= best - e): return (*out, "+1,000%")
        if m >= 950: lb = max(lb, b["h"])
        if m - t0 < 5 or how == "hold": continue
        irl, ema, c5, ad = ctx(day, m + 1, s)
        if how == "c":
            end = 600 if m < 600 else 840 if m < 840 else 1080; lft = end - m
            if m % 5 == 4 and c5 and (c5 - stop) * s <= 0: return (*out, "chart stop")
            if lft > 120:
                if m % 5 == 4 and irl: return (*out, "IRL")
            elif was >= e * 2 and px <= was - (was - e) * (0.5 if lft > 60 else 0.3 if lft > 15 else 0.2): return (*out, "gave back")
            elif lft == 1:
                o4 = next((x["o"] for x in DAY[day] if x["m"] >= end - 240), None)
                if o4 and c5 and (c5 - o4) * s < 0: return (*out, "4H closed against")
            continue
        if ad and not v0: adr = True
        back = e * 3 if was >= e * 6 else e
        hit = (was >= e * 2.5 and px <= was - back) or (adr and was >= e * 1.5 and px <= was - e * 0.5) or (lb >= e * 2 and px <= lb - (e * 3 if lb >= e * 6 else e))
        if not hit: continue
        if how == "a" and not irl: continue
        if how in ("b17", "b18") and day in RED and VIX[day] < int(how[1:]): continue
        if how == "d" and ema: continue
        return (*out, "fast drop")
    m = ks[-1]; return B[m]["c"], m, "last bar"

def one(r):
    d = r["date"]
    return r, {b["m"]: b for b in bars("https://data.alpaca.markets/v1beta1/options/bars", symbols=r["sym"], timeframe="1Min", start=f"{d}T14:30:00Z", end=f"{d}T21:01:00Z", limit=10000)}

DATA = list(ThreadPoolExecutor(6).map(one, ROWS))
HOW = {"now": "Now", "a": "a) needs an IRL break", "b17": "b) news day, VIX under 17", "b18": "b) news day, VIX under 18", "c": "c) 4H time left", "d": "d) 50 EMA respected", "hold": "No early sale at all"}
L = ["# Fast drop replay", "", "| Date | Time | Contract | Paid | Really sold $ | " + " | ".join(HOW.values()) + " |", "|---" * (5 + len(HOW)) + "|"]; T = {h: [] for h in HOW}; real = []; miss = []
for r, B in DATA:
    e = float(r["entry"])
    if not [m for m in B if m > mm(r["time"])]: miss.append(r["date"] + " " + r["sym"]); continue
    real.append((r["date"], (float(r["sold"]) - e) * 100 if float(r["sold"]) else (list(B.values())[-1]["c"] - e) * 100)); cells = []
    for h in HOW:
        x, m, why = sim(r, B, h); p = (x - e) * 100; T[h].append((r["date"], p)); cells.append(f"{p:+.0f} ({hm(m)} {why})")
    L.append(f"| {r['date']} | {r['time']} | {r['sym'][-9:]} | {e:.2f} | {real[-1][1]:+.0f} | " + " | ".join(cells) + " |")
L += ["", "| Rule | Trades | Won | Total $ | Without best trade | Without best day | Dec 16-22 | Dec 23-30 |", "|---" * 8 + "|"]
for n, v in [("Really sold", real)] + [(HOW[h], T[h]) for h in HOW]:
    p = [x for _, x in v]; dd = defaultdict(float)
    for d, x in v: dd[d] += x
    L.append(f"| {n} | {len(p)} | {sum(x > 0 for x in p)} | {sum(p):+.0f} | {sum(p) - max(p):+.0f} | {sum(p) - max(dd.values()):+.0f} | {sum(x for d, x in v if d < '2026-12-23'):+.0f} | {sum(x for d, x in v if d >= '2026-12-23'):+.0f} |")
L += ["", "No bars yet: " + (", ".join(miss) or "none")]
open("results/fast_drop_bt.md", "w").write("\n".join(L) + "\n"); print("\n".join(L))
