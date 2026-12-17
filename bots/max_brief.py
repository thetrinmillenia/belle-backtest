"""MAX'S BRIEF (Titi, Dec 17): "its goal is 1000% every time, based on the morning read and Belle reports" and "let Max have access to
the reports of missed trades and stops". Printed in Max's log at the start of every trade. Read only: no orders, no Discord, no exit uses it yet.
  goal: the price that is +1,000% and where SPX / SPY has to close for it
  morning read: results/morning_read.json (Belle, about 06:45 ET), with or against this trade
  Belle's reports: her first targets (morning_targets), T1 hits (alert_targets), new lows that closed back (new_low_log), her walls (gex_log)
  past trades like this one: how far they ran, the ones we missed, and the ones sold or stopped that ran after
"""
import csv
import json
import os
import statistics as S


def _rows(f):
    p = f"results/{f}.csv"
    return list(csv.DictReader(open(p))) if os.path.exists(p) else []


def _f(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def slot(hm):
    return "morning" if hm < "12:30" else ("lunch" if hm < "13:30" else ("13:30 to 14:29" if hm < "14:30" else "14:30 on"))


def brief(sym, side, entry, day, hm):
    root = "SPX" if sym.startswith("SPXW") else "SPY"
    k, up, w = int(sym[-8:]) / 1000, sym[-9] == "C", slot(hm)
    L = [f"MAX'S GOAL: +1,000% on {root} {k:g}{sym[-9]}: {entry:.2f} -> {entry * 11:.2f}. At the close that is {root} {k + entry * 11 if up else k - entry * 11:,.2f}"]
    try:
        r = json.load(open("results/morning_read.json"))
        b = r.get("bias", {}) if r.get("date") == str(day) else {}
        v = set(b.values())
        fit = "no read saved today" if not b else ("ES and NQ disagree, no clean bias" if len(v) > 1 else ("WITH this trade" if (v == {"BULLISH"}) == up else "AGAINST this trade"))
        L.append(f"Morning read: {', '.join(f'{a} {c}' for a, c in b.items()) or 'none'} | {fit}")
    except Exception as e:
        L.append(f"Morning read: not available ({type(e).__name__})")
    for x in [x for x in _rows("morning_targets") if x["date"] == str(day) and x["side"] == side][-1:]:
        L.append(f"Belle's first targets today: {x['t1']} / {x['t2']} / {x['sym']}")
    g = next((x for x in reversed(_rows("gex_log")) if x["sym"] == "SPY"), None)
    if g:
        L.append(f"GEX {g['day']}: HVL {g['hvl']}, {'calls' if up else 'puts'} walls " + " / ".join(g[c] for c in (("C1", "C2", "C3") if up else ("P1", "P2", "P3"))))
    t = [x for x in _rows("alert_targets") if x["side"] == side and x["date"] < str(day) and x["t1"] and slot(x["time_et"]) == w]
    if t:
        L.append(f"Belle's Target 1 on {side.lower()} like this: hit {sum(bool(x['t1_time']) for x in t)} of {len(t)}")
    P = [x for x in _rows("peaks") if x["date"] < str(day) and x["contract"].startswith(root) and x["side"] == side and slot(x["time_et"]) == w and _f(x["peak_pct"]) is not None]
    had = [x for x in P if int(x["qty"] or 0) > 0]
    mis = [x for x in P if not int(x["qty"] or 0)]
    pc = lambda g_, n: f"{sum(_f(x['peak_pct']) >= n for x in g_)} of {len(g_)}"
    if had:
        L.append(f"Trades like this ({root} {side.lower()}, {w}): +100% {pc(had, 100)}, +300% {pc(had, 300)}, +500% {pc(had, 500)}, +1,000% {pc(had, 1000)}. Usual best +{S.median(_f(x['peak_pct']) for x in had):.0f}%")
    if mis:
        top = max(mis, key=lambda x: _f(x["peak_pct"]))
        L.append(f"MISSED trades like this: {len(mis)}, +100% {pc(mis, 100)}, +500% {pc(mis, 500)}. Biggest +{_f(top['peak_pct']):,.0f}% on {top['date']} {top['time_et']} ({top['source'].replace('skipped: ', '')})")
    early = [x for x in had if x["sold_time_et"] and x["peak_time_et"] and x["peak_time_et"] > x["sold_time_et"] and _f(x["sold_pct"]) is not None]
    lost = [x for x in early if _f(x["sold_pct"]) < 0]
    if early:
        L.append(f"SOLD TOO SOON: {len(early)} topped after we sold, {pc(early, 500)} at +500% or more")
    if lost:
        top = max(lost, key=lambda x: _f(x["peak_pct"]))
        L.append(f"STOPPED OR SOLD RED, then ran: +100% {pc(lost, 100)}. Biggest +{_f(top['peak_pct']):,.0f}% on {top['date']} after out at {top['sold_time_et']} ({_f(top['sold_pct']):+.0f}%)")
    return "\n".join(L)


if __name__ == "__main__":
    import datetime as dt
    for a in (("SPXW261217C06990000", "CALLS", 2.0, "10:10"), ("SPY261217P00692000", "PUTS", 0.5, "11:30"), ("SPXW261217P06950000", "PUTS", 1.5, "15:00")):
        print(brief(a[0], a[1], a[2], dt.date(2026, 12, 17), a[3]), "\n")
