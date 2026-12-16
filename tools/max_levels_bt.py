"""Max's EOD take profit test (read only: no orders, no Discord). For each contract in data/eod_slot_contracts.csv: what the
contract was worth when SPY first reached a level ahead of the entry (HTF, ADR, GEX walls, or 2+ of them together)."""
import csv, datetime as dt, os, sys, time, requests
sys.path.insert(0, "bots")
_g = requests.get
def slow(*a, **k):
    for _ in range(8):
        time.sleep(0.31); r = _g(*a, **k)
        if r.status_code != 429: return r
        time.sleep(10)
    return r
requests.get = slow
import gex_dash as G
ET, D, H = G.ET, G.DATA, G.H
et = lambda s: dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(ET)
def bars(path, p, multi=False):
    out, tok = {} if multi else [], None
    while True:
        j = requests.get(D + path, headers=H, params=dict(p, limit=10000, **({"page_token": tok} if tok else {})), timeout=60).json()
        if multi:
            for k, v in (j.get("bars") or {}).items(): out.setdefault(k, []).extend(v)
        else: out += j.get("bars") or []
        tok = j.get("next_page_token")
        if not tok: return out
DAY = [(dt.date.fromisoformat(b["t"][:10]), b) for b in bars("/v2/stocks/SPY/bars", {"timeframe": "1Day", "feed": "sip", "start": "2026-05-15", "end": "2026-12-14"})]
by = {}
for r in csv.DictReader(open("data/eod_slot_contracts.csv")): by.setdefault(r["date"], []).append(r)
print("ROW,date,slot,side,hold,tp100," + ",".join(f"{k}_{m}" for k in ("htf", "adr", "gex", "any", "conf") for m in (0, 50, 100)) + ",names")
for ds, rows in by.items():
    day = dt.date.fromisoformat(ds); P = [(d, b) for d, b in DAY if d < day]
    if len(P) < 11: continue
    p = P[-1][1]; mon = day - dt.timedelta(days=day.weekday()); pw = [b for d, b in P if mon - dt.timedelta(days=7) <= d < mon]
    lv = {"PDH": p["h"], "PDL": p["l"], "PDC": p["c"], "PD50": (p["h"] + p["l"]) / 2}
    if pw: lv.update(PWH=max(b["h"] for b in pw), PWL=min(b["l"] for b in pw)); lv["PW50"] = (lv["PWH"] + lv["PWL"]) / 2
    wk = [b for d, b in P if d >= mon]
    if wk: lv["WO"] = wk[0]["o"]
    adr = sum(b["h"] - b["l"] for _, b in P[-10:]) / 10
    try: g = G.levels("SPY", day)
    except BaseException as ex: print("gex", day, ex); g = {}
    gx = {k: float(g[k]) for k in ("C1", "C2", "C3", "P1", "P2", "P3", "hvl") if g.get(k) not in (None, "")}
    s1 = [dict(b, T=et(b["t"])) for b in bars("/v2/stocks/SPY/bars", {"timeframe": "1Min", "feed": "sip", "start": dt.datetime.combine(day, dt.time(9, 30), ET).isoformat(), "end": dt.datetime.combine(day, dt.time(15, 59), ET).isoformat()})]
    if len(s1) < 350: continue
    ob = bars("/v1beta1/options/bars", {"symbols": ",".join(sorted({r["sym"] for r in rows})), "timeframe": "1Min", "start": dt.datetime.combine(day, dt.time(13, 30), ET).isoformat(), "end": dt.datetime.combine(day, dt.time(16), ET).isoformat()}, True)
    for r in rows:
        te = dt.datetime.combine(day, dt.time.fromisoformat(r["slot"]), ET); d = 1 if r["side"] == "C" else -1; e = float(r["entry"])
        o = [dict(b, T=et(b["t"])) for b in ob.get(r["sym"], [])]; o = [b for b in o if te < b["T"] and b["T"].time() <= dt.time(15, 59)]
        pre = [b for b in s1 if b["T"] < te]
        if not o or not pre: continue
        px, hi, lo = pre[-1]["c"], max(b["h"] for b in pre), min(b["l"] for b in pre)
        S = {"htf": dict(lv), "gex": dict(gx), "adr": {"ADR": lo + adr if d == 1 else hi - adr} if hi - lo < adr else {}}
        S["any"] = {**S["htf"], **S["gex"], **S["adr"]}
        S["conf"] = {k: v for k, v in S["any"].items() if sum(abs(v - w) <= 0.6 for w in S["any"].values()) >= 2}
        hold = o[-1]["c"]; res = []; names = ""
        spy = {b["T"]: b for b in s1}
        tp = next((2 * e for b in o if b["h"] >= 2 * e and b["h"] <= max(b["o"], b["c"]) * 2), hold)
        for k in ("htf", "adr", "gex", "any", "conf"):
            ah = [v for v in S[k].values() if (v - px) * d >= 0.30]
            for m in (0, 50, 100):
                v_ = hold; hit = ""
                for b in o:
                    s = spy.get(b["T"])
                    if not s: continue
                    if any(((s["h"] if d == 1 else s["l"]) - v) * d >= 0 and ((s["l"] if d == 1 else s["h"]) - v) * d <= 0.15 for v in ah) and b["c"] >= e * (1 + m / 100): v_ = b["c"]; hit = "*"; break
                res.append(f"{(v_ / e - 1) * 100:.0f}{hit}")
        print(",".join(["ROW", ds, r["slot"], r["side"], f"{(hold / e - 1) * 100:.0f}", f"{(tp / e - 1) * 100:.0f}"] + res), flush=True)
