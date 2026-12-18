"""Titi, Dec 18: the first low or high, PREMARKET version. SPY 4:00 to 9:30 ET. A) which premarket extreme printed first. B) which premarket level gets taken first after the open. No orders."""
import os, time, collections, statistics as S, datetime as dt, requests, csv
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
D, tok = collections.defaultdict(dict), None
while True:
    p = dict(timeframe="1Min", feed="sip", start="2024-01-02T09:00:00Z", end="2026-12-17T21:00:00Z", limit=10000)
    if tok: p["page_token"] = tok
    for i in range(40):
        r = requests.get("https://data.alpaca.markets/v2/stocks/SPY/bars", headers=H, params=p, timeout=60)
        if r.status_code == 200: break
        time.sleep(5)
    j = r.json()
    for y in j.get("bars") or []:
        t = dt.datetime.fromisoformat(y["t"].replace("Z", "+00:00")).astimezone(ET); m = t.hour * 60 + t.minute
        if 240 <= m < 960: D[t.date().isoformat()][m] = (y["o"], y["h"], y["l"], y["c"])
    tok = j.get("next_page_token")
    if not tok: break
days = [d for d in sorted(D) if sum(570 <= m < 960 for m in D[d]) > 380 and sum(240 <= m < 570 for m in D[d]) > 100]
print("START", len(days), "days", days[0], days[-1])
def ib_read(B):
    k = [m for m in sorted(B) if 570 <= m < 630]; hi, lo = max(B[m][1] for m in k), min(B[m][2] for m in k)
    th, tl = min(m for m in k if B[m][1] >= hi), min(m for m in k if B[m][2] <= lo); return 1 if tl < th else -1 if th < tl else 0
R = []
for d in days:
    B = D[d]; pm = [m for m in sorted(B) if 240 <= m < 570]; hi, lo = max(B[m][1] for m in pm), min(B[m][2] for m in pm)
    th, tl = min(m for m in pm if B[m][1] >= hi), min(m for m in pm if B[m][2] <= lo); a = 1 if tl < th else -1 if th < tl else 0
    rth = [m for m in sorted(B) if m >= 570]; up = next((m for m in rth if B[m][1] > hi), None); dn = next((m for m in rth if B[m][2] < lo), None)
    b = 0 if (up is None and dn is None) else (1 if dn is None or (up is not None and up < dn) else -1)
    o, c, k = B[570][0], B[959][3], 7000 / B[570][0]; o10 = B[630][0]
    R.append(dict(d=d, a=a, b=b, bm=min(x for x in (up, dn) if x is not None) if b else None, day=(c - o) * k, rest=(c - o10) * k, ib=ib_read(B), opn=(o - hi) if o > hi else (o - lo) if o < lo else 0))
cut = "2025-12-26"
def row(n, v, key, f):
    v = [x for x in v if f(x)]
    if not v: print(f"  {n}: none"); return
    w = lambda q: f"{sum(x[key]*f(x)>0 for x in q)/len(q)*100:.0f}%" if q else "-"
    print(f"  {n}: {len(v)} days | right {w(v)} (since Dec 26 2025 {w([x for x in v if x['d']>=cut])}) | avg {S.mean(x[key]*f(x) for x in v):+.1f} SPX pts")
print("A) WHICH PREMARKET EXTREME PRINTED FIRST (low first = calls)")
row("open to close", R, "day", lambda x: x["a"]); row("10:30 to close", R, "rest", lambda x: x["a"])
row("agrees with the first-hour read: 10:30 to close", [x for x in R if x["a"] == x["ib"] and x["a"]], "rest", lambda x: x["a"])
print(f"  agrees with the first-hour read on {sum(x['a']==x['ib'] for x in R if x['a'] and x['ib'])/sum(1 for x in R if x['a'] and x['ib'])*100:.0f}% of days")
print("B) WHICH PREMARKET LEVEL IS TAKEN FIRST AFTER THE OPEN")
print(f"  premarket high taken first {sum(x['b']>0 for x in R)/len(R)*100:.0f}%, low first {sum(x['b']<0 for x in R)/len(R)*100:.0f}%, neither {sum(x['b']==0 for x in R)/len(R)*100:.0f}% | opened outside the premarket range {sum(x['opn']!=0 for x in R)/len(R)*100:.0f}%")
row("go WITH the side taken (high taken = calls), from then to the close", [x for x in R if x["b"] and x["bm"] < 900], "day", lambda x: x["b"])
row("go AGAINST it (high taken = puts, a sweep)", [x for x in R if x["b"] and x["bm"] < 900], "day", lambda x: -x["b"])
row("taken in the first 30 min, WITH, 10:30 to close", [x for x in R if x["b"] and x["bm"] < 600], "rest", lambda x: x["b"])
row("taken in the first 30 min, AGAINST, 10:30 to close", [x for x in R if x["b"] and x["bm"] < 600], "rest", lambda x: -x["b"])
print("C) OUR SPX MORNING TRADES since Oct 20 (bought before 12:00), kept = what we sold at")
Q = {x["d"]: x for x in R}; Z = []
for r in csv.DictReader(open("results/peaks.csv")):
    if not int(r["qty"] or 0) or not r["side"] or not r["sold"] or not r["contract"].startswith("SPX") or r["date"] not in Q or r["time_et"] >= "12:00": continue
    s = 1 if r["side"].startswith("C") else -1; Z.append(dict(s=s, q=Q[r["date"]], g=float(r["sold"]) / float(r["entry"]) - 1, pk=float(r["peak"] or 0) / float(r["entry"])))
def zr(n, g):
    if len(g) < 4: print(f"  {n}: n={len(g)}"); return
    print(f"  {n}: n={len(g)} | won {sum(x['g']>0 for x in g)/len(g)*100:.0f}% | kept {S.mean(x['g'] for x in g)*100:+.0f}% | +500% {sum(x['pk']>=6 for x in g)/len(g)*100:.0f}%")
zr("WITH the premarket first print", [x for x in Z if x["q"]["a"] == x["s"]]); zr("AGAINST it", [x for x in Z if x["q"]["a"] == -x["s"]])
zr("WITH the premarket level taken first", [x for x in Z if x["q"]["b"] == x["s"]]); zr("AGAINST it", [x for x in Z if x["q"]["b"] == -x["s"]])
zr("WITH the first-hour read", [x for x in Z if x["q"]["ib"] == x["s"]]); zr("AGAINST it", [x for x in Z if x["q"]["ib"] == -x["s"]])
zr("WITH both premarket first print and first-hour read", [x for x in Z if x["q"]["ib"] == x["s"] == x["q"]["a"]])
t = Q.get("2026-12-17"); print("TODAY", {k: (round(v, 2) if isinstance(v, float) else v) for k, v in t.items()} if t else None)
