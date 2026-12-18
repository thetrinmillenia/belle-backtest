"""Titi, Dec 17: test Zinc's IB 50 (edgeful playbook). IB = 9:30-10:30 ET. Low first = long, high first = short. Limit at the 50%, TP the far side, SL the near side.
SPY + QQQ must agree; out if the other ticker breaks the wrong side. 1) the levels alone, 3 years 2) 0DTE options on those trades 3) our bot trades vs the IB read. No orders."""
import csv, os, time, collections, statistics as S, datetime as dt, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
def get(u, p):
    for i in range(40):
        r = requests.get(u, headers=H, params=p, timeout=60)
        if r.status_code == 200: return r.json()
        if r.status_code not in (429, 500, 502, 503, 504): return {}
        time.sleep(5)
    return {}
def bars(sym, a, b):
    out, tok = collections.defaultdict(dict), None
    while True:
        p = dict(timeframe="1Min", feed="sip", start=a, end=b, limit=10000)
        if tok: p["page_token"] = tok
        j = get(f"https://data.alpaca.markets/v2/stocks/{sym}/bars", p)
        for y in j.get("bars") or []:
            t = dt.datetime.fromisoformat(y["t"].replace("Z", "+00:00")).astimezone(ET); m = t.hour * 60 + t.minute
            if 570 <= m < 960: out[t.date().isoformat()][m] = (y["o"], y["h"], y["l"], y["c"])
        tok = j.get("next_page_token")
        if not tok: return out
D = {s: bars(s, "2024-01-02T14:30:00Z", "2026-12-17T21:00:00Z") for s in ("SPY", "QQQ")}
days = [d for d in sorted(D["SPY"]) if d in D["QQQ"] and len(D["SPY"][d]) > 380 and len(D["QQQ"][d]) > 380]
def ib(B, end=630):
    k = [m for m in sorted(B) if m < end]
    hi, lo = max(B[m][1] for m in k), min(B[m][2] for m in k)
    th, tl = min(m for m in k if B[m][1] >= hi), min(m for m in k if B[m][2] <= lo)
    return hi, lo, (hi + lo) / 2, (1 if tl < th else -1 if th < tl else 0)
def broke(B, lv, s, a):   # first minute from a that trades through lv on side s
    return next((m for m in sorted(B) if m >= a and ((B[m][1] > lv) if s > 0 else (B[m][2] < lv))), None)
def trade(d, sym, start=630, cutoff=900, align=True, inexit=True, ibend=630):
    B, O = D[sym][d], D["QQQ" if sym == "SPY" else "SPY"][d]
    hi, lo, mid, s = ib(B, ibend); ohi, olo, _, os_ = ib(O, ibend)
    if not s or (align and os_ != s): return None
    tp, sl = (hi, lo) if s > 0 else (lo, hi)
    fill = None
    for m in sorted(B):
        if m < start: continue
        if m > cutoff: return None
        o, h, l, c = B[m]
        if (h >= tp if s > 0 else l <= tp): return None      # ran to the target without a retrace: no fill
        if l <= mid <= h: fill = m; break
    if fill is None: return None
    oth = (olo if s > 0 else ohi)
    for m in sorted(B):
        if m < fill: continue
        o, h, l, c = B[m]
        if (l <= sl if s > 0 else h >= sl): return dict(d=d, sym=sym, s=s, fill=fill, out=m, r=-1.0, why="SL", mid=mid, tp=tp, sl=sl, rng=hi - lo)
        if m > fill and (h >= tp if s > 0 else l <= tp): return dict(d=d, sym=sym, s=s, fill=fill, out=m, r=1.0, why="TP", mid=mid, tp=tp, sl=sl, rng=hi - lo)
        if inexit and m > fill and O.get(m) and ((O[m][2] < olo) if s > 0 else (O[m][1] > ohi)):
            return dict(d=d, sym=sym, s=s, fill=fill, out=m, r=(c - mid) * s / abs(tp - mid), why="align break", mid=mid, tp=tp, sl=sl, rng=hi - lo)
    c = B[max(B)][3]; return dict(d=d, sym=sym, s=s, fill=fill, out=959, r=(c - mid) * s / abs(tp - mid), why="close", mid=mid, tp=tp, sl=sl, rng=hi - lo)
cut = days[len(days) * 2 // 3]
def show(n, T):
    if len(T) < 8: print(f"  {n}: n={len(T)}"); return
    f = lambda q: f"{sum(x['r']>0 for x in q)/len(q)*100:3.0f}% win, {S.mean(x['r'] for x in q):+.2f}R" if q else "-"
    print(f"  {n}: n={len(T)} ({len(T)/len(days)*100:.0f}% of days) | {f(T)} | older {f([x for x in T if x['d']<cut])} | since {cut} {f([x for x in T if x['d']>=cut])} | TP {sum(x['why']=='TP' for x in T)} SL {sum(x['why']=='SL' for x in T)} other {sum(x['why'] not in ('TP','SL') for x in T)}")
print("START", len(days), "days", days[0], days[-1])
for s_ in ("SPY", "QQQ"):
    B = [ib(D[s_][d]) for d in days]; brk = []
    for d in days:
        hi, lo, mid, s = ib(D[s_][d]); up = broke(D[s_][d], hi, 1, 630); dn = broke(D[s_][d], lo, -1, 630)
        brk.append((s, up, dn))
    one = [x for x in brk if (x[1] is None) != (x[2] is None)]; first = [x for x in brk if x[1] or x[2]]
    ok = [x for x in first if x[0] and ((x[1] if x[0] > 0 else x[2]) is not None) and ((x[2] if x[0] > 0 else x[1]) is None or (x[1] if x[0] > 0 else x[2]) <= (x[2] if x[0] > 0 else x[1]))]
    print(f"{s_}: IB broke {len(first)/len(days)*100:.0f}% of days, single break {len(one)/len(days)*100:.0f}% | 'opposite side of the first print breaks first' {len(ok)/len([x for x in first if x[0]])*100:.0f}% (playbook: SPY 58 to 64%, QQQ 53 to 74%)")
print("\n1) THE LEVELS ALONE (R = the distance from the 50% to the target)")
for sym in ("SPY", "QQQ"):
    show(f"{sym} the full playbook (aligned, out on an align break, fill by 15:00)", [t for d in days if (t := trade(d, sym))])
    show(f"{sym}   no alignment filter", [t for d in days if (t := trade(d, sym, align=False, inexit=False))])
    show(f"{sym}   aligned, no in-trade exit", [t for d in days if (t := trade(d, sym, inexit=False))])
    show(f"{sym}   fill by 12:00 only", [t for d in days if (t := trade(d, sym, cutoff=720))])
    show(f"{sym}   10:23 front-run (IB read at 10:23)", [t for d in days if (t := trade(d, sym, start=623, ibend=623))])
    dv = [d for d in days if ib(D["SPY"][d])[3] and ib(D["QQQ"][d])[3] and ib(D["SPY"][d])[3] != ib(D["QQQ"][d])[3]]
    show(f"{sym}   DIVERGENCE days only (playbook: skip, 0 of 7)", [t for d in dv if (t := trade(d, sym, align=False, inexit=False))])
    T = [t for d in days if (t := trade(d, sym))]
    for wd in range(5): show(f"{sym}   {'Mon Tue Wed Thu Fri'.split()[wd]}", [t for t in T if dt.date.fromisoformat(t["d"]).weekday() == wd])
    r = sorted(T, key=lambda x: x["rng"] / x["mid"]); k = len(r) // 3
    show(f"{sym}   small IB range", r[:k]); show(f"{sym}   middle range", r[k:2 * k]); show(f"{sym}   big range", r[2 * k:])
print("\n2) 0DTE OPTIONS on the full playbook trades, Jun 2025 on (bought at the fill, sold at TP / SL / align break / 15:59)")
q = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/%5EGSPC", params={"interval": "1d", "range": "2y"}, headers={"User-Agent": "Mozilla/5.0"}, timeout=30).json()["chart"]["result"][0]
GX = {dt.datetime.fromtimestamp(t, ET).date().isoformat(): c for t, c in zip(q["timestamp"], q["indicators"]["quote"][0]["close"]) if c}
occ = lambda d, root, cp, k: f"{root}{d[2:4]}{d[5:7]}{d[8:10]}{cp}{int(round(k*1000)):08d}"
TT = [t for d in days if d >= "2025-06-01" and (t := trade(d, "SPY"))]; OP = collections.defaultdict(list)
for t in TT:
    d, s, cp = t["d"], t["s"], "C" if t["s"] > 0 else "P"; spot = D["SPY"][d][t["fill"]][3]; rt = GX.get(d, 0) / D["SPY"][d][959][3] if d in GX else 0
    syms = {f"SPY {o}": occ(d, "SPY", cp, round(spot) + o * s) for o in (0, 2, 4)}
    if rt: syms.update({f"SPX {o}": occ(d, "SPXW", cp, round(spot * rt / 5) * 5 + o * s) for o in (0, 20, 50)})
    j = get("https://data.alpaca.markets/v1beta1/options/bars", dict(symbols=",".join(syms.values()), timeframe="1Min", start=f"{d}T14:30:00Z", end=f"{d}T21:00:00Z", limit=10000))
    bb = {}
    for sy, b in (j.get("bars") or {}).items():
        for y in b:
            tt = dt.datetime.fromisoformat(y["t"].replace("Z", "+00:00")).astimezone(ET); bb.setdefault(sy, {})[tt.hour * 60 + tt.minute] = (y["o"], y["h"], y["l"], y["c"])
    for nm, sy in syms.items():
        b = bb.get(sy, {}); a = [m for m in sorted(b) if m >= t["fill"]]; z = [m for m in sorted(b) if m >= t["out"]]
        if not a or not z or a[0] > t["fill"] + 2 or b[a[0]][0] <= .05: continue
        e = b[a[0]][0]; x = b[z[0]][0] if t["out"] < 959 else b[max(b)][3]
        OP[nm].append(dict(d=d, g=x * .97 / e - 1, e=e, r=t["r"]))
print(f"  {len(TT)} trades")
for nm in ("SPY 0", "SPY 2", "SPY 4", "SPX 0", "SPX 20", "SPX 50"):
    g = OP[nm]
    if len(g) >= 8: print(f"  {nm} {'strikes' if nm.startswith('SPY') else 'pts'} out: n={len(g)} cost ${S.median(x['e'] for x in g)*100:.0f} | avg {S.mean(x['g'] for x in g)*100:+.0f}% won {sum(x['g']>0 for x in g)/len(g)*100:.0f}% | when TP hit avg {S.mean([x['g'] for x in g if x['r']>=1] or [0])*100:+.0f}%, when SL hit {S.mean([x['g'] for x in g if x['r']<=-1] or [0])*100:+.0f}%")
print("\n3) OUR BOT TRADES since Oct 20 vs the IB read (bought 10:30 on, kept % = what we sold at)")
Z = []
for r in csv.DictReader(open("results/peaks.csv")):
    if not int(r["qty"] or 0) or not r["side"] or not r["sold"] or r["date"] not in D["SPY"]: continue
    t = int(r["time_et"][:2]) * 60 + int(r["time_et"][3:5])
    if t < 630: continue
    d = r["date"]; s = 1 if r["side"].startswith("C") else -1; a, b_ = ib(D["SPY"][d])[3], ib(D["QQQ"][d])[3]
    hi, lo, mid, _ = ib(D["SPY"][d]); px = [D["SPY"][d][m][3] for m in sorted(D["SPY"][d]) if m <= t][-1]
    Z.append(dict(d=d, t=t, root=r["contract"][:3], s=s, g=float(r["sold"]) / float(r["entry"]) - 1, pk=float(r["peak"] or 0) / float(r["entry"]), al=a == b_ and a != 0, w=a == s, pos=(px - lo) / (hi - lo) if hi > lo else .5))
def zr(n, g):
    if len(g) < 5: print(f"  {n}: n={len(g)}"); return
    print(f"  {n}: n={len(g)} | won {sum(x['g']>0 for x in g)/len(g)*100:.0f}% | kept {S.mean(x['g'] for x in g)*100:+.0f}% | reached +100% {sum(x['pk']>=2 for x in g)/len(g)*100:.0f}%, +500% {sum(x['pk']>=6 for x in g)/len(g)*100:.0f}%")
for root in ("SPX", "SPY"):
    g = [x for x in Z if x["root"] == root]; zr(f"{root} all", g)
    zr(f"{root} WITH the IB read, SPY and QQQ agree", [x for x in g if x["w"] and x["al"]]); zr(f"{root} AGAINST it, SPY and QQQ agree", [x for x in g if not x["w"] and x["al"]]); zr(f"{root} divergence day", [x for x in g if not x["al"]])
    zr(f"{root} with the read, bought near the IB 50% (40 to 60%)", [x for x in g if x["w"] and x["al"] and .4 <= x["pos"] <= .6]); zr(f"{root} with the read, bought outside the IB range", [x for x in g if x["w"] and x["al"] and (x["pos"] > 1 or x["pos"] < 0)])
print("\nTODAY 2026-12-17:", {s_: [round(v, 2) for v in ib(D[s_]["2026-12-17"])] for s_ in ("SPY", "QQQ")}, trade("2026-12-17", "SPY"))
