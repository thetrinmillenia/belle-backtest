"""All-day reversal level-time test (read only). For every Penny/Belle entry in results/peaks.csv (Oct 20 on): the level the
trade reverses off = low of day so far for CALLS, high of day so far for PUTS (SPY 1m, RTH, before the entry minute).
t_level = minutes price spent within BAND of that level; mins_since = minutes since the level printed; dist = how far price
is from it at entry. Prints one line per trade with peak_pct / sold_pct / close_pct from peaks.csv."""
import csv, datetime as dt, os, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); D = "https://data.alpaca.markets"
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
BAND = 0.10
def et(s): return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(ET)
src = "data/peaks_snap.csv" if os.path.exists("data/peaks_snap.csv") else "results/peaks.csv"
T = list(csv.DictReader(open(src)))
out, tok = [], None
while True:
    q = {"timeframe": "1Min", "feed": "sip", "start": "2026-10-19T00:00:00Z", "end": (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=20)).strftime("%Y-%m-%dT%H:%M:%SZ"), "limit": 10000}
    if tok: q["page_token"] = tok
    j = requests.get(D + "/v2/stocks/SPY/bars", headers=H, params=q, timeout=60).json(); out += j.get("bars") or []; tok = j.get("next_page_token")
    if not tok: break
M = {}
for b in out:
    b["T"] = et(b["t"])
    if dt.time(9, 30) <= b["T"].time() < dt.time(16): M.setdefault(b["T"].date().isoformat(), []).append(b)
print("TR,date,time,side,root,t_level,mins_since,dist,day_range,peak_pct,sold_pct,close_pct")
for t in T:
    R = M.get(t["date"]); 
    if not R or not t["time_et"]: continue
    te = dt.datetime.combine(dt.date.fromisoformat(t["date"]), dt.time.fromisoformat(t["time_et"]), ET)
    pre = [b for b in R if b["T"] < te]
    if len(pre) < 5: continue
    calls = t["side"].upper().startswith("C")
    if calls:
        lv = min(b["l"] for b in pre); i = max(k for k, b in enumerate(pre) if b["l"] == lv); tl = sum(b["l"] <= lv + BAND for b in pre); dist = pre[-1]["c"] - lv
    else:
        lv = max(b["h"] for b in pre); i = max(k for k, b in enumerate(pre) if b["h"] == lv); tl = sum(b["h"] >= lv - BAND for b in pre); dist = lv - pre[-1]["c"]
    rg = max(b["h"] for b in pre) - min(b["l"] for b in pre)
    print(",".join(map(str, ["TR", t["date"], t["time_et"], t["side"], t["contract"][:4], tl, len(pre) - 1 - i, f"{dist:.2f}", f"{rg:.2f}", t["peak_pct"], t["sold_pct"], t["close_pct"]])))
