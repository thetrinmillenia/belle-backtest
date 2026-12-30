"""Ella filter features at 14:40 ET (read only). Per day: 2 PM candle size so far (14:00 open to 14:35 candle close) in
points and as a share of the 14-day average daily range; and an order-block 'stuck' check on SPY 15m (RTH, last 10 days):
bullish OB = last red 15m candle before a candle that closes above its high; bearish OB = last green candle before a candle
that closes below its low; an OB is dead once a 15m candle closes through it. Stuck = price at 14:40 has a live bullish OB
below AND a live bearish OB above, each within W x ADR (W = 0.10, 0.15, 0.25)."""
import datetime as dt, os, time, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); D = "https://data.alpaca.markets"
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
def et(s): return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(ET)
def get(p):
    out, tok = [], None
    while True:
        q = dict(p, limit=10000)
        if tok: q["page_token"] = tok
        r = requests.get(D + "/v2/stocks/SPY/bars", headers=H, params=q, timeout=60); j = r.json()
        out += j.get("bars") or []; tok = j.get("next_page_token")
        if not tok: return out
END = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=20)).strftime("%Y-%m-%dT%H:%M:%SZ")
B5 = [dict(b, T=et(b["t"])) for b in get({"timeframe": "5Min", "feed": "sip", "start": "2026-05-01T00:00:00Z", "end": END})]
B5 = [b for b in B5 if dt.time(9, 30) <= b["T"].time() < dt.time(16)]
B15 = []
for b in B5:
    k = b["T"].replace(minute=b["T"].minute // 15 * 15)
    if B15 and B15[-1]["T"] == k:
        x = B15[-1]; x["h"] = max(x["h"], b["h"]); x["l"] = min(x["l"], b["l"]); x["c"] = b["c"]
    else: B15.append(dict(T=k, o=b["o"], h=b["h"], l=b["l"], c=b["c"]))
days = sorted({b["T"].date() for b in B5})
print("FEAT,date,pm_pts,pm_adr,adr,stuck10,stuck15,stuck25,ob_below,ob_above")
for i, day in enumerate(days):
    if day < dt.date(2026, 6, 1): continue
    te = dt.datetime.combine(day, dt.time(14, 40), ET)
    rng = []
    for d0 in days[max(0, i - 14):i]:
        x = [b for b in B5 if b["T"].date() == d0]; rng.append(max(b["h"] for b in x) - min(b["l"] for b in x))
    adr = sum(rng) / len(rng)
    pm = [b for b in B5 if b["T"].date() == day and dt.time(14) <= b["T"].time() and b["T"] + dt.timedelta(minutes=5) <= te]
    if not pm: continue
    pts = pm[-1]["c"] - pm[0]["o"]; px = pm[-1]["c"]
    C = [b for b in B15 if b["T"].date() >= days[max(0, i - 10)] and b["T"] + dt.timedelta(minutes=15) <= te]
    obs = []
    for j in range(len(C) - 1):
        a, n = C[j], C[j + 1]
        if a["c"] < a["o"] and n["c"] > a["h"]: obs.append(["bull", a["l"], a["h"], j])
        if a["c"] > a["o"] and n["c"] < a["l"]: obs.append(["bear", a["l"], a["h"], j])
    live = []
    for kind, lo, hi, j in obs:
        later = C[j + 2:]
        if kind == "bull" and any(b["c"] < lo for b in later): continue
        if kind == "bear" and any(b["c"] > hi for b in later): continue
        live.append((kind, lo, hi))
    below = min([px - hi for k, lo, hi in live if k == "bull" and hi <= px] + [9e9])
    above = min([lo - px for k, lo, hi in live if k == "bear" and lo >= px] + [9e9])
    st = [int(below <= w * adr and above <= w * adr) for w in (.10, .15, .25)]
    print(",".join(map(str, ["FEAT", day, f"{pts:.2f}", f"{abs(pts) / adr:.3f}", f"{adr:.2f}", *st, f"{below:.2f}", f"{above:.2f}"])), flush=True)
