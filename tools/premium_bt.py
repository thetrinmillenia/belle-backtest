"""Titi, Dec 16: "BUY in a discount and SELL in a premium. EOD play was puts, we were in premium and would not break highs, at the 15:55 candle". SPY 1m, no orders."""
import os, datetime as dt, statistics as S, requests, time
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York")
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
B = {}; tok = None
while True:
    p = {"timeframe": "1Min", "feed": "sip", "start": "2024-01-02", "end": "2026-12-16T21:00:00Z", "limit": 10000}
    if tok: p["page_token"] = tok
    for i in range(8):
        r = requests.get("https://data.alpaca.markets/v2/stocks/SPY/bars", headers=H, params=p, timeout=60)
        if r.status_code == 200: break
        time.sleep(8)
    j = r.json()
    for x in j.get("bars") or []:
        t = dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00")).astimezone(ET); m = t.hour * 60 + t.minute
        if 570 <= m < 960: B.setdefault(t.date(), {})[m] = (x["o"], x["h"], x["l"], x["c"])
    tok = j.get("next_page_token")
    if not tok: break
B = {d: M for d, M in B.items() if len(M) > 380}
print("days", len(B))
hm = lambda m: f"{m//60}:{m%60:02d}"
rows = {}
for T in (870, 900, 930, 945, 950, 955):
    R = []
    for d, M in sorted(B.items()):
        pre = [v for m, v in M.items() if m < T]
        hi, lo = max(v[1] for v in pre), min(v[2] for v in pre)
        hi_t, lo_t = max(m for m in M if m < T and M[m][1] == hi), max(m for m in M if m < T and M[m][2] == lo)
        px = M[max(m for m in M if m < T)][3]
        post = [M[m] for m in M if m >= T]
        end = M[max(M)][3]; pos = (px - lo) / (hi - lo) if hi > lo else .5
        # last 60 min came within 10% of the range of the high / low but did not break it
        rec = [M[m] for m in M if T - 60 <= m < T]; r10 = 0.1 * (hi - lo)
        tagH = hi_t < T - 60 and max(v[1] for v in rec) >= hi - r10
        tagL = lo_t < T - 60 and min(v[2] for v in rec) <= lo + r10
        c10 = (M.get(T - 1, M[max(m for m in M if m < T)])[3] - M[T - 5][0]) if T - 5 in M else 0
        R.append(dict(d=d, pos=pos, px=px, mv=end - px, up=max(v[1] for v in post) - px, dn=px - min(v[2] for v in post), tagH=tagH, tagL=tagL, red=c10 < 0, hiT=hi_t))
    def show(n, g, s):
        if not g: print(f"{hm(T)} {n:58s} n=0"); return
        w = [x["mv"] * s for x in g]; f = [(x["up"] if s == 1 else x["dn"]) for x in g]; a = [(x["dn"] if s == 1 else x["up"]) for x in g]
        print(f"{hm(T)} {n:58s} n={len(g):3d} right {100*sum(v>0 for v in w)/len(g):3.0f}%  avg {S.mean(w)*10:+5.1f}pt  best avg {S.mean(f)*10:4.1f} vs against {S.mean(a)*10:4.1f}  ran 10+ {100*sum(v>=1 for v in f)/len(g):3.0f}%")
    show("PUTS premium (top half)", [x for x in R if x["pos"] > .5], -1)
    show("PUTS deep premium (top 21%)", [x for x in R if x["pos"] > .79], -1)
    show("PUTS deep premium + tagged high, no break in 60m", [x for x in R if x["pos"] > .79 and x["tagH"]], -1)
    show("PUTS deep premium + tag, no break + last 5m red", [x for x in R if x["pos"] > .79 and x["tagH"] and x["red"]], -1)
    show("CALLS discount (bottom half)", [x for x in R if x["pos"] < .5], 1)
    show("CALLS deep discount (bottom 21%)", [x for x in R if x["pos"] < .21], 1)
    show("CALLS deep discount + tagged low, no break in 60m", [x for x in R if x["pos"] < .21 and x["tagL"]], 1)
    show("CALLS deep discount + tag, no break + last 5m green", [x for x in R if x["pos"] < .21 and x["tagL"] and not x["red"]], 1)
    t = R[-1]; print("   last day", t)
