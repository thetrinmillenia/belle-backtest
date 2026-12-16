"""EOD slot test (read only: no orders, no Discord). Every day since START, at 13:30, 14:00, 14:30, 15:00, 15:30 and 15:49 ET:
the SPX 0DTE call and put nearest the money that cost $1.00 to $2.00, bought at that minute's open plus 5 cents, then
replayed on 1-minute bars to 15:59. With the 5m 14/50 EMA state known at the entry (SPY, extended hours like ES)."""
import datetime as dt, os, time, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); D = "https://data.alpaca.markets"
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
def et(s): return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(ET)
def get(path, p):
    out, multi, tok = [], {}, None
    while True:
        q = dict(p, limit=10000)
        if tok: q["page_token"] = tok
        for _ in range(8):
            time.sleep(0.31); r = requests.get(D + path, headers=H, params=q, timeout=60)
            if r.status_code == 200: break
            print("RETRY", r.status_code, r.text[:100]); time.sleep(10)
        j = r.json(); b = j.get("bars") or []
        if isinstance(b, dict):
            for k, v in b.items(): multi.setdefault(k, []).extend(v)
        else: out += b
        tok = j.get("next_page_token")
        if not tok: return multi if multi or isinstance(b, dict) else out
START = os.environ.get("START", "2026-03-02")
S = [dict(b, T=et(b["t"])) for b in get("/v2/stocks/SPY/bars", {"timeframe": "5Min", "feed": "sip", "start": f"{START}T00:00:00Z", "end": "2026-12-16T01:00:00Z"})]
e14 = e50 = e200 = atr = None; pc = None
for b in S:
    c = b["c"]
    e14 = c if e14 is None else e14 + (c - e14) * 2 / 15
    e50 = c if e50 is None else e50 + (c - e50) * 2 / 51
    e200 = c if e200 is None else e200 + (c - e200) * 2 / 201
    if dt.time(9, 30) <= b["T"].time() < dt.time(16): tr = b["h"] - b["l"]; atr = tr if atr is None else atr + (tr - atr) / 14
    b.update(e14=e14, e50=e50, e200=e200, atr=atr or 0.5)
days = sorted({b["T"].date() for b in S})[12:]
print("ROW,date,slot,side,sym,entry,hold,trail30,tp100,be100,peak,dip,mins_to_peak,s14,share,breaks50,crosses,fan,fanmax,slope50,s200,vs_open,vs_pdc,used")
for day in days:
    R = [b for b in S if b["T"].date() == day and dt.time(9, 30) <= b["T"].time() < dt.time(16)]
    if len(R) < 78: continue
    prev = [b for b in S if b["T"].date() < day and dt.time(9, 30) <= b["T"].time() < dt.time(16)]
    pdc = prev[-1]["c"]; rng = {}
    for b in prev[-78 * 11:]:
        x = rng.setdefault(b["T"].date(), [b["h"], b["l"]]); x[0] = max(x[0], b["h"]); x[1] = min(x[1], b["l"])
    adr = sum(h - l for h, l in list(rng.values())[-10:]) / 10
    for slot in ("13:30", "14:00", "14:30", "15:00", "15:30", "15:49"):
        te = dt.datetime.combine(day, dt.time.fromisoformat(slot), ET)
        done = [b for b in R if b["T"] + dt.timedelta(minutes=5) <= te + dt.timedelta(minutes=1 if slot == "15:49" else 0)]
        if not done: continue
        px, last = done[-1]["c"], done[-1]; k0 = round(px * 10.03 / 5) * 5
        syms = [f"SPXW{day:%y%m%d}{cp}{int((k0 + s * i * 5) * 1000):08d}" for cp, s in (("C", 1), ("P", -1)) for i in range(-5, 31)]
        q = get("/v1beta1/options/bars", {"symbols": ",".join(syms), "timeframe": "1Min", "start": te.isoformat(), "end": (te + dt.timedelta(minutes=2)).isoformat()})
        pickd = {}
        for s, bb in (q or {}).items():
            p = bb[0]["o"] + 0.05
            if 1.0 <= p <= 2.0 and p > pickd.get(s[-9], (0, ""))[0]: pickd[s[-9]] = (p, s, et(bb[0]["t"]))
        if not pickd: continue
        paths = get("/v1beta1/options/bars", {"symbols": ",".join(v[1] for v in pickd.values()), "timeframe": "1Min", "start": te.isoformat(), "end": dt.datetime.combine(day, dt.time(16), ET).isoformat()})
        since = [b for b in done if b["T"].time() >= dt.time(10)]
        for cp, (e, s, t0) in pickd.items():
            d = 1 if cp == "C" else -1
            ob = [dict(b, T=et(b["t"])) for b in paths.get(s, [])]; ob = [b for b in ob if t0 <= b["T"] and b["T"].time() <= dt.time(15, 59)]
            if not ob: continue
            def walk(kind):
                best = e
                for b in ob:
                    lo, hi = min(b["o"], b["c"]), max(b["o"], b["c"])
                    l = b["l"] if b["l"] >= lo * .5 else lo; h = b["h"] if b["h"] <= hi * 2 else hi
                    if b["T"].time() >= dt.time(15, 59): return b["c"]
                    st = 0
                    if kind == "trail30": st = max(e, best * .7) if best >= 2 * e else (.3 * e if (b["T"] - t0).total_seconds() < 900 else .5 * e)
                    if kind == "be100" and best >= 2 * e: st = e
                    if st and l <= st: return min(st, b["o"])
                    if kind == "tp100" and h >= 2 * e: return 2 * e
                    best = max(best, h)
                return ob[-1]["c"]
            pk = max(ob, key=lambda b: b["h"] if b["h"] <= max(b["o"], b["c"]) * 2 else 0)
            dip = min([b["l"] for b in ob if b["T"] <= pk["T"]] or [e])
            stack = [(b["e14"] - b["e50"]) * d > 0 for b in since]
            brk = sum((b["c"] - b["e50"]) * d < 0 for b in since)
            cr = sum((a["e14"] > a["e50"]) != (b["e14"] > b["e50"]) for a, b in zip(since, since[1:]))
            f = lambda b: (b["e14"] - b["e50"]) * d / b["atr"]
            hi_, lo_ = max(b["h"] for b in done), min(b["l"] for b in done)
            pc_ = lambda v: round((v / e - 1) * 100)
            print(",".join(map(str, ["ROW", day, slot, cp, s, f"{e:.2f}", pc_(ob[-1]["c"]), pc_(walk("trail30")), pc_(walk("tp100")), pc_(walk("be100")), pc_(pk["h"]), pc_(dip), int((pk["T"] - t0).total_seconds() / 60),
                int((last["e14"] - last["e50"]) * d > 0), f"{sum(stack) / len(stack):.2f}", brk, cr, f"{f(last):.2f}", f"{max(f(b) for b in since):.2f}", f"{(last['e50'] - done[-7]['e50']) * d / last['atr']:.2f}", int((px - last["e200"]) * d > 0), int((px - R[0]["o"]) * d > 0), int((px - pdc) * d > 0), f"{(hi_ - lo_) / adr:.2f}"])), flush=True)
