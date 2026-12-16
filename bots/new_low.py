"""NEW LOW, THEN CLOSE BACK ABOVE IT (Titi, Dec 16 2026: "we made a new low and then closed above the low"). Harper runs it every day.

CALLS: price makes a new low of the day (the old low is at least 15 minutes old) and a 5m candle closes back above the old low
within 15 minutes. PUTS are the mirror at the high of the day. For every one between 10:00 and 15:00 ET, SPY and SPX:
  the old low, the new low, the time and price of the close back; the prior day levels it swept and took back (PDC, PDL, PDH);
  the HVL (GEX Dash, 09:30 ET) and the 5m close back through it within 60 minutes; the call or put walls reached after;
  the best move before the new low broke. Saved in results/new_low_log.csv. SPX levels from GEX are SPY levels x the ratio.
Read only: no orders, no Discord, no trading rule uses it.
"""
import csv
import datetime as dt
import glob
import os
from zoneinfo import ZoneInfo

from target_wicks import five, hm, minutes

ET = ZoneInfo("America/New_York")
OUT = "results/new_low_log.csv"
COLS = ["date", "sym", "side", "old_extreme", "new_extreme", "new_time", "back_time", "back_price", "pd_levels", "hvl", "hvl_back_time", "hvl_back_price",
        "walls", "walls_hit", "best_move", "best_time", "new_extreme_broke"]


def events(B, d):
    """[(time of the close back, old extreme, new extreme, its time, close)]; d = 1 new low (calls), -1 new high (puts)."""
    far = lambda b: b[3] if d == 1 else -b[2]
    ext, at, pend, out = far(B[0]), B[0][0], None, []
    for b in B[1:]:
        if far(b) < ext:
            if pend is None and b[0] - at >= 15:
                pend = [ext, b[0], far(b), b[0]]
            ext, at = far(b), b[0]
        if pend:
            if far(b) < pend[2]:
                pend[2], pend[3] = far(b), b[0]
            if b[4] * d > pend[0]:
                out.append((b[0] + 5, pend[0] * d, pend[2] * d, pend[3], b[4]))
                pend = None
            elif b[0] + 5 - pend[1] >= 15:
                pend = None
    return out


def spy_minutes(day):
    """{minute: (open, high, low, close)} for SPY and the prior session's (high, low, close)."""
    import requests
    h = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
    at = lambda d, hh, mm: dt.datetime.combine(d, dt.time(hh, mm), ET)
    end = min(at(day, 15, 59), dt.datetime.now(ET) - dt.timedelta(minutes=16))   # the free plan holds back the last 15 minutes
    out, p = {}, {"timeframe": "1Min", "feed": "sip", "start": at(day - dt.timedelta(days=6), 9, 30).isoformat(), "end": end.isoformat(), "limit": 10000}
    while True:
        j = requests.get("https://data.alpaca.markets/v2/stocks/SPY/bars", headers=h, timeout=30, params=p).json()
        for x in j.get("bars") or []:
            t = dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00")).astimezone(ET)
            if 570 <= t.hour * 60 + t.minute < 960:
                out.setdefault(t.date(), {})[t.hour * 60 + t.minute] = (x["o"], x["h"], x["l"], x["c"])
        if not j.get("next_page_token"):
            break
        p["page_token"] = j["next_page_token"]
    prev = max(d for d in out if d < day)
    return out.get(day, {}), hlc(out[prev])


def hlc(M):
    return max(v[1] for v in M.values()), min(v[2] for v in M.values()), M[max(M)][3]


def grade(day, sym, M, prior, gex, ratio):
    B, rows = five(M), []
    hvl = float(gex["hvl"]) * ratio if gex.get("hvl") else None
    for d, side in ((1, "CALLS"), (-1, "PUTS")):
        pd_ = {"PDC": prior[2], **({"PDL": prior[1]} if d == 1 else {"PDH": prior[0]})}
        walls = sorted((float(gex[k]) * ratio for k in (("C1", "C2", "C3") if d == 1 else ("P1", "P2", "P3")) if gex.get(k)), reverse=d == -1)
        for t, old, new, nt, c in events(B, d):
            if not 600 <= t <= 900:
                continue
            first = next(m for m in sorted(M) if m >= nt and (M[m][2] if d == 1 else M[m][1]) == new)
            best, bt, broke = 0.0, "", ""
            for m in sorted(M):
                if m < t:
                    continue
                if ((M[m][2] if d == 1 else M[m][1]) - new) * d < 0:
                    broke = hm(m)
                    break
                v = ((M[m][1] if d == 1 else M[m][2]) - c) * d
                if v > best:
                    best, bt = v, hm(m)
            hb = None
            if hvl and (new - hvl) * d < 0:
                hb = next((b for b in B if t <= b[0] + 5 <= t + 60 and (b[4] - hvl) * d > 0 and (not broke or hm(b[0] + 5) <= broke)), None)
            rows.append({"date": str(day), "sym": sym, "side": side, "old_extreme": f"{old:.2f}", "new_extreme": f"{new:.2f}", "new_time": hm(first),
                         "back_time": hm(t), "back_price": f"{c:.2f}", "pd_levels": " ".join(k for k, v in pd_.items() if (new - v) * d < 0 < (c - v) * d),
                         "hvl": f"{hvl:.2f}" if hvl else "", "hvl_back_time": hm(hb[0] + 5) if hb else "", "hvl_back_price": f"{hb[4]:.2f}" if hb else "",
                         "walls": " ".join(f"{w:.0f}" for w in walls), "walls_hit": " ".join(f"{w:.0f}" for w in walls if (w - c) * d > 0 and best >= (w - c) * d),
                         "best_move": f"{best:.2f}", "best_time": bt, "new_extreme_broke": broke})
    return rows


def update(day):
    """Grades the day. Returns the lines for Harper's review."""
    gex = {}
    if os.path.exists("results/gex_log.csv"):
        gex = next((r for r in csv.DictReader(open("results/gex_log.csv")) if r["day"] == str(day) and r["sym"] == "SPY"), {})
    new, spy_close = [], None
    try:
        M, prior = spy_minutes(day)
        spy_close = prior[2]
        if M:
            new += grade(day, "SPY", M, prior, gex, 1.0)
    except Exception as e:
        print("new low SPY failed", e)
    try:
        days = sorted(os.path.basename(p)[4:14] for p in glob.glob("data/archive/SPX_*_1m.csv"))
        prev = dt.date.fromisoformat([x for x in days if x < str(day)][-1])
        M, prior = minutes(day), hlc(minutes(prev))
        if len(M) >= 180 and (day - prev).days <= 4:
            new += grade(day, "SPX", M, prior, gex, prior[2] / (spy_close or float(gex.get("spot") or 0) or prior[2] / 10.03))
    except Exception as e:
        print("new low SPX failed", e)
    rows = list(csv.DictReader(open(OUT))) if os.path.exists(OUT) else []
    syms = {r["sym"] for r in new}
    rows = [r for r in rows if r["date"] != str(day) or r["sym"] not in syms] + new
    rows.sort(key=lambda r: (r["date"], r["back_time"], r["sym"]))
    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)
    L = ["## New low, then a 5m close back above it (puts: new high, close back below)", ""]
    today = [r for r in rows if r["date"] == str(day)]
    for r in today:
        x = f"- {r['sym']} {r['side']}: new {'low' if r['side'] == 'CALLS' else 'high'} {r['new_extreme']} at {r['new_time']} ET, closed back at {r['back_time']} ET ({r['back_price']})"
        x += f", took back {r['pd_levels'].replace(' ', ' and ')}" if r["pd_levels"] else ""
        x += f", through the HVL {r['hvl']} at {r['hvl_back_time']} ET" if r["hvl_back_time"] else ""
        x += f". Best move {r['best_move']} points" + (f" at {r['best_time']} ET" if r["best_time"] else "")
        x += f", walls reached: {r['walls_hit']}" if r["walls_hit"] else ""
        L.append(x + (f". Broke again at {r['new_extreme_broke']} ET" if r["new_extreme_broke"] else ". Never broke again"))
    return L + ([] if today else ["Today: none."]) + [""]


if __name__ == "__main__":
    d = os.environ.get("NL_DATE", "").strip()
    print("\n".join(update(dt.date.fromisoformat(d) if d else dt.datetime.now(ET).date())))
