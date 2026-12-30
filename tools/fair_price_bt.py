"""Fair price (Belle Window 3) in option dollars. Test only, no orders. Signals: tools/fair_signals.csv (SPX 5m).
Strike like the EOD bots: from the money out until the price is 0.70 to 2.00. Alpaca 1m option bars, 1 contract."""
import csv, datetime as dt, os, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York")
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"], "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"]}
hm = lambda m: f"{m // 60}:{m % 60:02d}"
out, S = [], []
for r in csv.DictReader(open("tools/fair_signals.csv")):
    d = dt.date.fromisoformat(r["date"]); m0 = int(r["entry_min"]); s = 1 if r["side"] == "C" else -1; k0 = round(float(r["spx"]) / 5) * 5
    syms = {f"SPXW{d:%y%m%d}{r['side']}{int((k0 + s * 5 * i) * 1000):08d}": k0 + s * 5 * i for i in range(20)}
    at = lambda m: dt.datetime.combine(d, dt.time(m // 60, m % 60), ET).isoformat()
    bars, p = {}, {"symbols": ",".join(syms), "timeframe": "1Min", "start": at(m0), "end": at(960), "limit": 10000}
    while True:
        j = requests.get("https://data.alpaca.markets/v1beta1/options/bars", headers=H, params=p, timeout=30).json()
        if "bars" not in j: print("API:", str(j)[:200]); break
        for y, v in (j["bars"] or {}).items():
            for b in v:
                t = dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(ET); bars.setdefault(y, {})[t.hour * 60 + t.minute] = b
        if not j.get("next_page_token"): break
        p["page_token"] = j["next_page_token"]
    pickd = None
    for y in syms:
        b = bars.get(y, {}); e = next((b[m]["o"] for m in range(m0, m0 + 3) if m in b), None)
        if e and e <= 2.0: pickd = (y, e) if e >= 0.70 else None; break
    if not pickd: out.append(f"| {r['date']} {hm(m0)} | {r['side']} | {r['away']} | no contract from 0.70 to 2.00 | | | |"); continue
    y, e = pickd; b = bars[y]
    px = lambda m: next((b[x]["o"] for x in sorted(b) if x >= m), b[max(b)]["c"])
    hold = (px(959) - e) * 100
    c100 = next((m for m in sorted(b) if m > m0 and b[m]["h"] >= 2 * e), None)
    tp = e * 100 if c100 else hold
    st = int(r["stop_min"]) if r["stop_min"] else None
    stop = (px(min(st, 959)) - e) * 100 if st else hold
    S.append((r["date"], float(r["away"]), hold, tp, stop, e))
    out.append(f"| {r['date']} {hm(m0)} | {syms[y]}{r['side']} | {r['away']} | {e:.2f} | {hold:+.0f} | {tp:+.0f}{' at ' + hm(c100) if c100 else ''} | {stop:+.0f} |")
L = ["# Fair price in option dollars", "", "| Entry | Contract | Points to fair | Fill | Hold 15:59 | +100% or 15:59 | Chart stop or 15:59 |", "|---" * 7 + "|"] + out + ["", "| Group | Trades | Exit | Winners | Total $ | Without best $ |", "|---" * 6 + "|"]
for n, f in (("under 50", lambda a: a < 50), ("50 or more", lambda a: a >= 50), ("all", lambda a: True)):
    v = [x for x in S if f(x[1])]
    for i, x in ((2, "hold 15:59"), (3, "+100% or 15:59"), (4, "chart stop or 15:59")):
        z = [q[i] for q in v]
        if z: L.append(f"| {n} | {len(z)} | {x} | {sum(a > 0 for a in z)} | {sum(z):+.0f} | {sum(z) - max(z):+.0f} |")
open("results/fair_price_bt.md", "w").write("\n".join(L) + "\n"); print("\n".join(L))
