"""How often Belle's Target 1 is hit, how fast, and how long Target 2 takes after it. Read only."""
import csv, datetime as dt, os, time, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
et = lambda s: dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(ET)
def get(day, tf, feed="sip", back=0):
    for _ in range(10):
        time.sleep(.4); r = requests.get("https://data.alpaca.markets/v2/stocks/SPY/bars", headers=H, params={"timeframe": tf, "feed": feed, "start": dt.datetime.combine(day - dt.timedelta(days=back), dt.time(9, 30), ET).isoformat(), "end": dt.datetime.combine(day, dt.time(15, 59), ET).isoformat(), "limit": 10000})
        if r.status_code == 200: return r.json().get("bars") or []
        time.sleep(8)
C, seen = {}, {}
for r in csv.DictReader(open("data/penny_targets_all.csv")):
    if not r["spy_t1"] or any(b in r["label"] for b in ("ELLA", "EDEN", "ESME", "EVIE", "ORB", "STALL")): continue
    t = et(r["created"]); d = 1 if r["side"] == "CALLS" else -1
    key = (t.date(), d, round(float(r["spy_t1"]), 1))
    if key in seen and abs((t - seen[key][0]).total_seconds()) < 240: continue
    seen[key] = (t, d, float(r["spy_t1"]), float(r["spy_t2"]) if r["spy_t2"] else None, float(r["spy_stop"]) if r["spy_stop"] not in ("", "n/a") else None)
print("ROW,date,time,side,dist1,t1_min,stop_min,t2,t2_after_min,lvl_after_min,lvl")
for t, d, t1, t2, stop in sorted(seen.values()):
    day = t.date()
    if day not in C:
        m = [dict(b, T=et(b["t"])) for b in get(day, "1Min")]
        dd = [b for b in requests.get("https://data.alpaca.markets/v2/stocks/SPY/bars", headers=H, params={"timeframe": "1Day", "feed": "iex", "start": str(day - dt.timedelta(days=24)), "end": str(day - dt.timedelta(days=1)), "limit": 100}).json().get("bars") or []]
        C[day] = (m, dd)
    m, dd = C[day]; pre = [b for b in m if b["T"] < t.replace(second=0)]; aft = [b for b in m if b["T"] >= t.replace(second=0)]
    if not pre or not aft or not dd: continue
    px = pre[-1]["c"]; hit = lambda lv, A: next((b["T"] for b in A if ((b["h"] if d == 1 else b["l"]) - lv) * d >= 0), None)
    mn = lambda x, y: "" if x is None else int((x - y).total_seconds() // 60)
    h1 = hit(t1, aft); hs = next((b["T"] for b in aft if stop and ((b["l"] if d == 1 else b["h"]) - stop) * d <= 0), None)
    p = dd[-1]; adr = sum(b["h"] - b["l"] for b in dd[-10:]) / min(10, len(dd)); lo, hi = min(b["l"] for b in pre), max(b["h"] for b in pre)
    L = {"PDH": p["h"], "PDL": p["l"], "PDC": p["c"], "PD50": (p["h"] + p["l"]) / 2, "ADR": lo + adr if d == 1 else hi - adr}
    nx = sorted([(abs(v - t1), k, v) for k, v in L.items() if (v - t1) * d >= .3])
    A2 = [b for b in aft if h1 and b["T"] >= h1]; h2 = hit(t2, A2) if t2 and h1 else None; hn = hit(nx[0][2], A2) if nx and h1 else None
    print(",".join(map(str, ["ROW", day, f"{t:%H:%M}", d, f"{(t1 - px) * d:.2f}", mn(h1, t), mn(hs, t), t2 or "", mn(h2, h1) if h1 else "", mn(hn, h1) if h1 else "", nx[0][1] if nx else ""])), flush=True)
