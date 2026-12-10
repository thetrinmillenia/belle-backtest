"""Which direction rule wins each EOD slot (14:00, 15:00, 15:50 ET)? SPY 5m, last ~55 days (Titi, Dec 10).
Win = SPY moves WIN_PTS her way before it moves WIN_PTS against her, by 15:59 (about +100% on a 0DTE contract)."""
import datetime as dt, os, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York")
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"], "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"]}
def get(sym, tf, start):
    out, tok = [], None
    while True:
        p = {"timeframe": tf, "start": start, "feed": "iex" if tf == "5Min" else "sip", "limit": 10000}
        if tok: p["page_token"] = tok
        j = requests.get(f"https://data.alpaca.markets/v2/stocks/{sym}/bars", headers=H, params=p, timeout=30).json()
        out += j.get("bars") or []; tok = j.get("next_page_token")
        if not tok: return out
def t_et(s): return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(ET)
start = (dt.date.today() - dt.timedelta(days=85)).isoformat()
D = {}
for x in get("SPY", "5Min", start):
    t = t_et(x["t"]); m = t.hour * 60 + t.minute
    if 570 <= m < 960: D.setdefault(t.date(), []).append({"m": m, "o": x["o"], "h": x["h"], "l": x["l"], "c": x["c"]})
daily = {t_et(x["t"]).date(): x for x in get("SPY", "1Day", start)}
# ES daily open (18:00 ET the evening before) from Yahoo, 60 days
esopen = {}; esbar = {}
try:
    r = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/ES%3DF", params={"interval": "5m", "range": "60d"},
                     headers={"User-Agent": "Mozilla/5.0"}, timeout=30).json()["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    for i, ts in enumerate(r["timestamp"]):
        if q["open"][i] is None: continue
        t = dt.datetime.fromtimestamp(ts, ET); m = t.hour * 60 + t.minute
        esbar[(t.date(), m)] = (q["open"][i], q["close"][i])
        if m == 1080: esopen[t.date() + dt.timedelta(days=1)] = q["open"][i]
except Exception as e:
    print("yahoo failed", e)
def es_open_for(day):
    for k in range(1, 4):
        if (day - dt.timedelta(days=k) + dt.timedelta(days=1)) in esopen and k == 1: return esopen[day]
    # Monday: Sunday 18:00
    return esopen.get(day) or esopen.get(day - dt.timedelta(days=2) + dt.timedelta(days=1))

def pivots(B):
    hi, lo = [], []
    for i in range(2, len(B) - 2):
        if B[i]["h"] >= max(B[j]["h"] for j in (i - 2, i - 1, i + 1, i + 2)): hi.append((B[i]["m"], B[i]["h"]))
        if B[i]["l"] <= min(B[j]["l"] for j in (i - 2, i - 1, i + 1, i + 2)): lo.append((B[i]["m"], B[i]["l"]))
    return hi, lo

def last_sweep(B, pdh, pdl):
    """Most recent liquidity sweep before now: -1 buy side swept (go short), +1 sell side swept (go long), 0 none."""
    hi, lo = pivots(B)
    ev = 0
    for i, b in enumerate(B):
        hs = [v for (m, v) in hi if m < b["m"] - 10] + [pdh]
        ls = [v for (m, v) in lo if m < b["m"] - 10] + [pdl]
        prior = B[:i]
        hs = [v for v in hs if not prior or max(x["h"] for x in prior) < v or v == max(x["h"] for x in prior)]
        ls = [v for v in ls if not prior or min(x["l"] for x in prior) > v or v == min(x["l"] for x in prior)]
        if any(b["h"] > v and b["c"] < v for v in hs): ev = -1
        if any(b["l"] < v and b["c"] > v for v in ls): ev = 1
    return ev

def rules(B, day, E, pd):
    pre = [b for b in B if b["m"] + 5 <= E]
    sig = [b for b in pre if E - 30 <= b["m"] < E]
    px = pre[-1]["c"]; hod = max(b["h"] for b in pre); lod = min(b["l"] for b in pre)
    out = {}
    eo = es_open_for(day); ec = esbar.get((day, E - 5))
    out["A 30m vs ES daily open"] = (-1 if ec[1] < eo else 1) if (eo and ec) else 0
    out["B 30m vs 09:30 open"] = -1 if sig[-1]["c"] < pre[0]["o"] else 1
    liq = last_sweep(pre, pd["h"], pd["l"])
    out["C last liquidity sweep"] = liq
    out["D discount/premium (day range)"] = 1 if px < (hod + lod) / 2 else -1
    hi, lo = pivots(pre)
    if hi and lo:
        rh, rl = hi[-1][1], lo[-1][1]
        out["E discount/premium (last swing range)"] = 1 if px < (max(rh, rl) + min(rh, rl)) / 2 else -1
    else: out["E discount/premium (last swing range)"] = 0
    out["F sweep, else discount/premium"] = liq or out["D discount/premium (day range)"]
    out["G sweep + discount/premium agree, else 30m vs ES open"] = liq if liq and liq == out["D discount/premium (day range)"] else out["A 30m vs ES daily open"]
    out["H 30m candle color"] = 1 if sig[-1]["c"] >= sig[0]["o"] else -1
    out["I with the day (vs 09:30 open)"] = 1 if px > pre[0]["o"] else -1
    return out, px

WIN = {840: 0.80, 900: 0.80, 950: 0.40}
res = {}; days = sorted(D)
for i, day in enumerate(days[1:], 1):
    B = D[day]; p = daily.get(days[i - 1])
    if not p or len(B) < 75: continue
    for E in (840, 900, 950):
        rs, px = rules(B, day, E, {"h": p["h"], "l": p["l"]})
        after = [b for b in B if b["m"] >= E]
        for name, d in rs.items():
            if not d: continue
            win, best = False, 0.0
            for b in after:
                fav = (b["h"] - px) if d == 1 else (px - b["l"]); adv = (px - b["l"]) if d == 1 else (b["h"] - px)
                best = max(best, fav)
                if adv >= WIN[E] and fav < WIN[E]: break
                if fav >= WIN[E]: win = True; break
            x = res.setdefault((E, name), [0, 0, 0.0]); x[0] += 1; x[1] += win; x[2] += best
txt = "# EOD direction rules by slot\n\nWin = SPY moves 0.80 her way before 0.80 against by the close (15:50 slot: 0.40).\n"
for E in (840, 900, 950):
    txt += f"\n## {E // 60}:{E % 60:02d} ET\n\n| rule | days | wins | win % | avg best move |\n|---|---|---|---|---|\n"
    for (e, name), x in sorted(res.items(), key=lambda kv: -kv[1][1] / max(kv[1][0], 1)):
        if e == E: txt += f"| {name} | {x[0]} | {x[1]} | {x[1] * 100 // x[0]}% | {x[2] / x[0]:.2f} |\n"
os.makedirs("results", exist_ok=True); open("results/eod_dir_bt.md", "w").write(txt); print(txt)
