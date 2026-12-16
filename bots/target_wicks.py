"""MORNING TARGET WICKS (Titi, Dec 16 2026: "make belle track and log morning target wicks"). Harper runs it every day.

The green targets on Belle Levels (v19), rebuilt candle by candle on SPX 5m, regular hours:
  1 = start of the day's move, 0 = its end, Target 1 = -0.27, Target 2 = -0.62, Symmetrical Price = -1.
  A set locks once price pulls back 0.705 of the move. A new set is drawn when price breaks past the Symmetrical Price.
For every set hit before 12:30 ET, results/morning_targets.csv keeps, in SPX points:
  the time each target was hit; the wick = how far price got past it when a 5m candle closed back inside within 30 minutes
  ("ran" when none did); and what came first from the target itself: 10 points back ("bounced") or 10 points through ("ran").
Read only: no orders, no Discord, no trading rule uses it. Prices: Belle's SPX 1m archive, or Yahoo when today's file is not in yet.
"""
import csv
import datetime as dt
import glob
import os
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
OUT = "results/morning_targets.csv"
END = 750          # 12:30 ET, the end of the morning
BOUNCE = 10.0      # SPX points: back from the target first = bounced, through it first = ran
LV = (("t1", -0.27), ("t2", -0.62), ("sym", -1.0))
NAME = {"t1": "Target 1", "t2": "Target 2", "sym": "Symmetrical Price"}
COLS = ["date", "set", "side", "locked", "start", "end"] + [f"{k}{s}" for k, _ in LV for s in ("", "_time", "_wick", "_back_min", "_result")] + ["last_hit"]
hm = lambda m: f"{m // 60:02d}:{m % 60:02d}"


def minutes(day):
    """{minute of the day: (open, high, low, close)} for SPX, 09:30 to 15:59 ET."""
    p = f"data/archive/SPX_{day}_1m.csv"
    out = {}
    if os.path.exists(p):
        with open(p) as fh:
            for r in csv.DictReader(fh):
                t = dt.datetime.fromisoformat(r["Datetime"]).astimezone(ET)
                out[t.hour * 60 + t.minute] = tuple(float(r[k]) for k in ("open", "high", "low", "close"))
    elif 0 <= (dt.datetime.now(ET).date() - day).days <= 6:
        import requests
        r = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/%5EGSPC", params={"interval": "1m", "range": "7d"},
                         headers={"User-Agent": "Mozilla/5.0"}, timeout=20).json()["chart"]["result"][0]
        q = r["indicators"]["quote"][0]
        for i, ts in enumerate(r["timestamp"]):
            t = dt.datetime.fromtimestamp(ts, ET)
            v = tuple(q[k][i] for k in ("open", "high", "low", "close"))
            if t.date() == day and None not in v:
                out[t.hour * 60 + t.minute] = v
    return {m: v for m, v in out.items() if 570 <= m < 960}


def five(M):
    out = []
    for a in range(570, 960, 5):
        g = [M[m] for m in range(a, a + 5) if m in M]
        if g:
            out.append((a, g[0][0], max(x[1] for x in g), min(x[2] for x in g), g[-1][3]))
    return out


def sets(B):
    """[(locked minute, start, end)] the way Belle Levels locks them."""
    hod = lod = S = E = None
    ht = lt = 0
    out = []
    for a, _, h, l, _ in B:
        if hod is None or h > hod:
            hod, ht = h, a
        if lod is None or l < lod:
            lod, lt = l, a
        up = ht > lt
        s, e = (lod, hod) if up else (hod, lod)
        ote = e + 0.705 * (s - e)
        if hod > lod and S is None and (l <= ote if up else h >= ote):
            S, E = s, e
            out.append((a, S, E))
        if S is not None:
            sym = 2 * E - S
            if (E > S and h > sym) or (E < S and l < sym):
                S = E = None
    return out


def grade(day, M):
    B, rows = five(M), []
    T = sorted(M)
    L = sets(B)
    for n, (a, s, e) in enumerate(L, 1):
        if a >= END:
            break
        d = 1 if e > s else -1
        stop = L[n][0] if n < len(L) else END     # a new set replaces this one
        r = {"date": str(day), "set": n, "side": "CALLS" if d == 1 else "PUTS", "locked": hm(a), "start": f"{s:.2f}", "end": f"{e:.2f}"}
        for k, f in LV:
            v = e + f * (s - e)
            r[k] = f"{v:.2f}"
            far = lambda m: M[m][1] if d == 1 else M[m][2]
            near = lambda m: M[m][2] if d == 1 else M[m][1]
            t = next((m for m in T if a <= m < min(END, max(stop, a + 5)) and (far(m) - v) * d >= 0), None)
            if t is None:
                break
            back = next((b[0] + 5 for b in B if t < b[0] + 5 <= t + 30 and (b[4] - v) * d < 0), None)
            r[k + "_time"] = hm(t)
            r[k + "_wick"] = f"{max((far(m) - v) * d for m in T if t <= m < back):.1f}" if back else "ran"
            r[k + "_back_min"] = back - t if back else ""
            res = "open"
            for m in T:
                if m >= t and (far(m) - v) * d >= BOUNCE:     # both in one minute counts as ran
                    res = "ran"
                    break
                if m > t and (near(m) - v) * d <= -BOUNCE:
                    res = "bounced"
                    break
            r[k + "_result"] = res
            r["last_hit"] = NAME[k]
        if "last_hit" not in r:
            continue
        rows.append(r)
    return rows


def update(day):
    """Grades today and any missing day with prices. Returns the lines for Harper's review."""
    rows = list(csv.DictReader(open(OUT))) if os.path.exists(OUT) else []
    have = {r["date"] for r in rows if r["date"] != str(day)}
    days = {dt.date.fromisoformat(os.path.basename(p)[4:14]) for p in glob.glob("data/archive/SPX_*_1m.csv")} | {day}
    rows = [r for r in rows if r["date"] != str(day)]
    for d in sorted(x for x in days if str(x) not in have and x <= day):
        try:
            M = minutes(d)
            if len(M) >= 180:
                rows += grade(d, M)
        except Exception as e:
            print("target wicks failed", d, e)
    rows.sort(key=lambda r: (r["date"], int(r["set"])))
    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS, restval="")
        w.writeheader()
        w.writerows(rows)
    med = lambda v: sorted(v)[len(v) // 2]
    L_ = ["## Morning target wicks (SPX points)", ""]
    today = [r for r in rows if r["date"] == str(day)]
    for r in today:
        L_ += [f"{r['side']} targets, locked {r['locked']} ET:", ""]
        for k, _ in LV:
            if r.get(k + "_time"):
                w = "ran through it" if r[k + "_wick"] == "ran" else f"wick {float(r[k + '_wick']):.1f} points past, closed back inside in {r[k + '_back_min']} min"
                L_ += [f"- {NAME[k]} {r[k]} hit at {r[k + '_time']} ET: {w}. 10 points: {r[k + '_result']}"]
        L_.append("")
    if not today:
        L_ += ["Today: no morning target hit.", ""]
    nd = len({r["date"] for r in rows})
    for k, _ in LV:
        h = [r for r in rows if r.get(k + "_time")]
        w = [float(r[k + "_wick"]) for r in h if r[k + "_wick"] != "ran"]
        g = [r for r in h if r[k + "_result"] in ("bounced", "ran")]
        if h:
            L_ += [f"{NAME[k]}, {len(h)} hits since {rows[0]['date']}: {len(w)} wicked and closed back inside"
                   + (f" (middle wick {med(w):.1f} points)" if w else "") + f". Bounced 10 points before running 10 through: {sum(r[k + '_result'] == 'bounced' for r in g)} of {len(g)}", ""]
    return L_


if __name__ == "__main__":
    d = os.environ.get("TW_DATE", "").strip()
    print("\n".join(update(dt.date.fromisoformat(d) if d else dt.datetime.now(ET).date())))
