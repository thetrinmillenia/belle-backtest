"""PDC tap -> first reversal -> RETEST entry (Titi, Dec 10). SPY 5m, about 6 months, both directions.
1. PDC tapped 09:30 to 10:30 ET, then the first reversal: 1.00 SPY back the way it came before 1.00 through (66% last test).
2. The retest: after the reversal, price pulls back at least 40% of the reversal leg (tap to the reversal's extreme),
   making a lower high (puts) / higher low (calls) that stays under / over the tap. Entry: the first 5m close back in the
   reversal's direction (by 11:30 ET). Stop: just past the retest high / low.
3. Compared with entering at the first reversal (no retest). Result in R (risk = entry to stop) and SPY points."""
import datetime as dt, os, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York")
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"], "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"]}
out, tok = [], None
while True:
    p = {"timeframe": "5Min", "start": (dt.date.today() - dt.timedelta(days=190)).isoformat(), "feed": "iex", "limit": 10000}
    if tok: p["page_token"] = tok
    j = requests.get("https://data.alpaca.markets/v2/stocks/SPY/bars", headers=H, params=p, timeout=30).json()
    out += j.get("bars") or []; tok = j.get("next_page_token")
    if not tok: break
D = {}
for x in out:
    t = dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00")).astimezone(ET); m = t.hour * 60 + t.minute
    if 570 <= m < 960: D.setdefault(t.date(), []).append({"m": m, "o": x["o"], "h": x["h"], "l": x["l"], "c": x["c"]})
def retest(B, start, d, cap, ext):
    """From bar `start`: track the move's extreme, wait for a 40% pullback that stays under (puts) / over (calls) `cap`,
    then enter on the first 5m close back the trade's way (by 11:30 ET). Returns (entry index, retest high/low)."""
    k = start
    while k < len(B) and B[k]["m"] <= 690:
        b = B[k]
        ext = min(ext, b["l"]) if d == -1 else max(ext, b["h"])
        if (d == -1 and b["h"] > cap) or (d == 1 and b["l"] < cap): return None, None
        leg = abs(cap - ext); pull = (b["h"] - ext) if d == -1 else (ext - b["l"])
        if leg > 0 and pull >= 0.4 * leg:
            rt = b["h"] if d == -1 else b["l"]
            for k2 in range(k, len(B)):
                c = B[k2]
                if c["m"] > 690: return None, None
                rt = max(rt, c["h"]) if d == -1 else min(rt, c["l"])
                if (d == -1 and rt > cap) or (d == 1 and rt < cap): return None, None
                if (d == -1 and c["c"] < c["o"] and c["c"] < B[k2 - 1]["l"]) or (d == 1 and c["c"] > c["o"] and c["c"] > B[k2 - 1]["h"]):
                    return k2, rt
            return None, None
        k += 1
    return None, None


def run(B, k0, d, entry, stop):
    risk = abs(entry - stop); best = 0.0; res = None
    for b in B[k0 + 1:]:
        if b["m"] >= 959: break
        adv = (b["h"] - entry) if d == -1 else (entry - b["l"]); fav = (entry - b["l"]) if d == -1 else (b["h"] - entry)
        if adv >= risk and res is None: res = "stop"
        if res is None: best = max(best, fav)
    return risk, best, res or "held"
fmt = lambda m: f"{m // 60}:{m % 60:02d}"
rows, A, R, S = [], [], [], []
days = sorted(D)
for i in range(1, len(days)):
    B, P = D[days[i]], D[days[i - 1]]
    if len(B) < 70 or len(P) < 70: continue
    pdc = P[-1]["c"]; side = 1 if B[0]["o"] < pdc else -1     # 1: came from below, reversal is DOWN (puts)
    d = -side
    hit = next((k for k, b in enumerate(B) if b["m"] <= 630 and b["l"] - 0.05 <= pdc <= b["h"] + 0.05), None)
    if hit is None: continue
    tapx = B[hit]["h"] if d == -1 else B[hit]["l"]
    rev = None
    for k in range(hit, len(B)):
        b = B[k]
        away = (pdc - b["l"]) if d == -1 else (b["h"] - pdc); thru = (b["h"] - pdc) if d == -1 else (pdc - b["l"])
        if thru >= 1.0 and away < 1.0: break
        if away >= 1.0: rev = k; break
    if rev is None: continue
    # first-reversal entry
    e1 = B[rev]["c"]; s1 = max(b["h"] for b in B[hit:rev + 1]) + 0.05 if d == -1 else min(b["l"] for b in B[hit:rev + 1]) - 0.05
    r1, b1, x1 = run(B, rev, d, e1, s1); A.append((b1 / r1, x1, b1))
    # retest entry
    ext = B[rev]["l"] if d == -1 else B[rev]["h"]; k = rev + 1; ent = None; rt = None
    while k < len(B) and B[k]["m"] <= 690:
        b = B[k]
        if d == -1: ext = min(ext, b["l"])
        else: ext = max(ext, b["h"])
        leg = abs(tapx - ext)
        pull = (b["h"] - ext) if d == -1 else (ext - b["l"])
        if b["h" if d == -1 else "l"] * d * -1 > tapx * d * -1: break       # retest went past the tap: no setup
        if leg > 0 and pull >= 0.4 * leg:
            rt = b["h"] if d == -1 else b["l"]
            for k2 in range(k, len(B)):
                c = B[k2]
                if B[k2]["m"] > 690: break
                rt = max(rt, c["h"]) if d == -1 else min(rt, c["l"])
                if (d == -1 and rt > tapx) or (d == 1 and rt < tapx): rt = None; break
                if (d == -1 and c["c"] < c["o"] and c["c"] < B[k2 - 1]["l"]) or (d == 1 and c["c"] > c["o"] and c["c"] > B[k2 - 1]["h"]):
                    ent = k2; break
            break
        k += 1
    if ent is not None and rt is not None:
        e2 = B[ent]["c"]; s2 = rt + 0.05 if d == -1 else rt - 0.05
        r2, b2, x2 = run(B, ent, d, e2, s2); R.append((b2 / r2, x2, b2))
        # SECOND retest (Titi's 10:45): after the first retest, a new extreme, then another lower high / higher low under the first retest
        ext2 = B[ent]["c"]; k3, rt3 = retest(B, ent + 1, d, rt, ext2)
        sec = "no 2nd retest"
        if k3 is not None:
            e3 = B[k3]["c"]; s3 = rt3 + 0.05 if d == -1 else rt3 - 0.05
            r3, b3, x3 = run(B, k3, d, e3, s3); S.append((b3 / r3, x3, b3))
            sec = f"{fmt(B[k3]['m'])} {b3 / r3:.1f}R {x3} ({b3:.2f} pts, risk {r3:.2f})"
        rows.append(f"| {days[i]} | {'puts' if d == -1 else 'calls'} | {fmt(B[hit]['m'])} | {fmt(B[rev]['m'])} {b1 / r1:.1f}R {x1} | {fmt(B[ent]['m'])} {b2 / r2:.1f}R {x2} ({b2:.2f} pts, risk {r2:.2f}) | {sec} |")
    else:
        rows.append(f"| {days[i]} | {'puts' if d == -1 else 'calls'} | {fmt(B[hit]['m'])} | {fmt(B[rev]['m'])} {b1 / r1:.1f}R {x1} | no retest | |")
def summ(name, L):
    if not L: return f"| {name} | 0 | | | | |"
    n = len(L); return (f"| {name} | {n} | {sum(r >= 1 for r, x, b in L) * 100 // n}% | {sum(r >= 2 for r, x, b in L) * 100 // n}% | "
                        f"{sum(r >= 3 for r, x, b in L) * 100 // n}% | {sorted(b for r, x, b in L)[n // 2]:.2f} |")
txt = ("# PDC tap -> reversal -> retest entry (SPY 5m, ~6 months)\n\nBest move = how far it went the trade's way before the stop (or by 15:59). "
       "1R = the distance from the entry to the stop.\n\n| entry | trades | reached 1R | 2R | 3R | median best move (SPY pts) |\n|---|---|---|---|---|---|\n"
       + summ("first reversal (no retest)", A) + "\n" + summ("RETEST after the first reversal", R) + "\n" + summ("SECOND retest (the 10:45 kind)", S) +
       "\n\n| day | side | PDC tap ET | first reversal entry | retest entry | second retest entry |\n|---|---|---|---|---|---|\n" + "\n".join(rows))
os.makedirs("results", exist_ok=True); open("results/pdc_retest_test.md", "w").write(txt); print(txt[:3000])
