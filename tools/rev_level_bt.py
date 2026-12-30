"""Reversal-candle level test (read only, no orders). Idea (Titi, Dec 30): the less time price spends at a level before
it reverses, the stronger the reversal. Every day since START, at 14:40 (Ella) and 15:30 (Esme), price BOTH the SPX 0DTE call
and put ($0.70-$2.00, nearest the money, minute open + 5c) and replay to 15:59, so any side rule can be scored later.
Features from SPY 1m bars: 2 PM open/high/low so far, minutes spent within BAND of the high and of the low (time at level),
which extreme printed last, minutes since it, and for 15:30 the 2 PM high trap / low break with minutes spent past the level."""
import datetime as dt, os, time, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); D = "https://data.alpaca.markets"
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
BAND = 0.10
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
START = os.environ.get("START", "2026-06-01")
END = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=20)).strftime("%Y-%m-%dT%H:%M:%SZ")
M = [dict(b, T=et(b["t"])) for b in get("/v2/stocks/SPY/bars", {"timeframe": "1Min", "feed": "sip", "start": f"{START}T00:00:00Z", "end": END})]
M = [b for b in M if dt.time(9, 30) <= b["T"].time() < dt.time(16)]
days = sorted({b["T"].date() for b in M})
def opt(day, te, px, cp):
    d = 1 if cp == "C" else -1; k0 = round(px * 10.03 / 5) * 5
    syms = [f"SPXW{day:%y%m%d}{cp}{int((k0 + d * i * 5) * 1000):08d}" for i in range(-4, 25)]
    q = get("/v1beta1/options/bars", {"symbols": ",".join(syms), "timeframe": "1Min", "start": te.isoformat(), "end": (te + dt.timedelta(minutes=2)).isoformat()})
    best = None
    for s, bb in (q or {}).items():
        p = bb[0]["o"] + 0.05
        if 0.70 <= p <= 2.00 and (best is None or p > best[0]): best = (p, s, et(bb[0]["t"]))
    if not best: return None
    e, s, t0 = best
    ob = [dict(b, T=et(b["t"])) for b in get("/v1beta1/options/bars", {"symbols": s, "timeframe": "1Min", "start": te.isoformat(), "end": dt.datetime.combine(day, dt.time(16), ET).isoformat()}).get(s, [])]
    ob = [b for b in ob if t0 <= b["T"] and b["T"].time() <= dt.time(15, 59)]
    if not ob: return None
    hi = lambda b: b["h"] if b["h"] <= max(b["o"], b["c"]) * 2 else max(b["o"], b["c"])
    tp = ob[-1]["c"]
    for b in ob:
        if hi(b) >= 2 * e: tp = 2 * e; break
    pc = lambda v: round((v / e - 1) * 100)
    return f"{e:.2f}", pc(ob[-1]["c"]), pc(tp), pc(max(hi(b) for b in ob))
print("ROW,date,slot,px,o2,hi,lo,t_hi,t_lo,last,mins_since,trap,trap_mins,brk,brk_mins,spy_close,C_e,C_hold,C_tp,C_peak,P_e,P_hold,P_tp,P_peak")
for day in days:
    R = [b for b in M if b["T"].date() == day]
    if len(R) < 380: continue
    spy_close = R[-1]["c"]
    for slot in ("14:40", "15:30"):
        te = dt.datetime.combine(day, dt.time.fromisoformat(slot), ET)
        pm = [b for b in R if dt.time(14) <= b["T"].time() < dt.time(15) and b["T"] < te]
        if not pm: continue
        o2, hi, lo = pm[0]["o"], max(b["h"] for b in pm), min(b["l"] for b in pm)
        t_hi = sum(b["h"] >= hi - BAND for b in pm); t_lo = sum(b["l"] <= lo + BAND for b in pm)
        ih = max(i for i, b in enumerate(pm) if b["h"] == hi); il = max(i for i, b in enumerate(pm) if b["l"] == lo)
        last = "H" if ih > il else "L"; since = len(pm) - 1 - max(ih, il)
        px = [b for b in R if b["T"] < te][-1]["c"]
        trap = brk = 0; tm = bm = -1
        if slot == "15:30":
            w = [b for b in R if dt.time(15) <= b["T"].time() < dt.time(15, 30)]
            above = below = 0
            for i in range(0, len(w) - 4, 5):
                c5 = w[i:i + 5]; h5 = max(b["h"] for b in c5); c = c5[-1]["c"]
                above += sum(b["h"] > hi for b in c5); below += sum(b["l"] < lo for b in c5)
                if not trap and not brk and h5 > hi and c < hi: trap, tm = 1, above
                if not trap and not brk and c < lo: brk, bm = 1, below
        C = opt(day, te, px, "C") or ("", "", "", ""); P = opt(day, te, px, "P") or ("", "", "", "")
        print(",".join(map(str, ["ROW", day, slot, px, o2, hi, lo, t_hi, t_lo, last, since, trap, tm, brk, bm, spy_close, *C, *P])), flush=True)
