"""Big drop / big rise days, option dollars. Test only, no orders. Entries: tools/big_entries.csv. 1 SPXW contract, 0.70 to 2.00."""
import csv, datetime as dt, os, requests
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York")
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"], "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"]}
hm = lambda m: f"{m // 60}:{m % 60:02d}"

def one(r):
    d = dt.date.fromisoformat(r["date"]); m0 = int(r["m"]); s = 1 if r["side"] == "C" else -1; k0 = round(float(r["spx"]) / 5) * 5
    syms = {f"SPXW{d:%y%m%d}{r['side']}{int((k0 + s * 5 * i) * 1000):08d}": k0 + s * 5 * i for i in range(30)}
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
    for y in syms:
        b = bars.get(y, {}); e = next((b[m]["o"] for m in range(m0, m0 + 3) if m in b), None)
        if e and 0.70 <= e <= 2.0:
            z = [m for m in sorted(b) if m > m0]; c = next((m for m in z if b[m]["h"] >= 2 * e), None); pm = max(z, key=lambda m: b[m]["h"])
            x = next((b[m]["o"] for m in z if m >= 959), b[max(b)]["c"])
            return r, syms[y], e, x, c, b[pm]["h"], pm
        if e and e < 0.70: return r, None, e, 0, None, 0, 0
    return r, None, 0, 0, None, 0, 0

R = list(ThreadPoolExecutor(6).map(one, csv.DictReader(open("tools/big_entries.csv"))))
L = ["# Big drop and big rise days: does buying back toward the open work?", "", "| Date | Way in | Contract | Time | Paid | At 15:59 | Hold $ | Best | +100% hit | Sell at +100% $ |", "|---" * 10 + "|"]; G = {}
for r, k, e, x, c, pk, pm in R:
    if not k: L.append(f"| {r['date']} | {r['kind']} | none in range ({e}) | {hm(int(r['m']))} |||||||"); continue
    h = (x - e) * 100; t = e * 100 if c else h; G.setdefault((r["side"], r["kind"]), []).append((h, t, pk >= 2 * e))
    L.append(f"| {r['date']} | {r['kind']} | {k}{r['side']} | {hm(int(r['m']))} | {e:.2f} | {x:.2f} | {h:+.0f} | {pk:.2f} at {hm(pm)} | {hm(c) if c else 'no'} | {t:+.0f} |")
L += ["", "| Side | Way in | Days | Hit +100% | Hold winners | Hold $ | Hold $ without best | +100% exit $ |", "|---" * 8 + "|"]
for (s, n), v in sorted(G.items()):
    h = [a[0] for a in v]; L.append(f"| {'calls, red day' if s == 'C' else 'puts, green day'} | {n} | {len(v)} | {sum(a[2] for a in v)} | {sum(a > 0 for a in h)} | {sum(h):+.0f} | {sum(h) - max(h):+.0f} | {sum(a[1] for a in v):+.0f} |")
open("results/big_drop_bt.md", "w").write("\n".join(L) + "\n"); print("\n".join(L))
