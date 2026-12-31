"""BELLE'S OWN TARGETS, calls and puts (Titi, Dec 16 2026: "log calls as well"). Harper runs it every day after the close.

Every morning trade (entered before 13:30 ET): Belle's stop, Target 1 and Target 2, when each was hit, and when the trade was
sold, so a stop that sold before the target shows up. The targets come from Max's run logs, the hit times from SPY 1 minute
prices to 15:59 (also after the trade is out), the fill and the sale from results/peaks.csv. Saved in results/alert_targets.csv. Read only: no orders, no Discord, no trading rule uses it.
"""
import csv
import datetime as dt
import os
import re
from zoneinfo import ZoneInfo

import requests

ET = ZoneInfo("America/New_York")
API = "https://api.github.com/repos/thetrinmillenia/belle-backtest/actions"
OUT = "results/alert_targets.csv"
COLS = ["date", "time_et", "side", "label", "contract", "entry", "spy_stop", "stop_time", "t1", "t1_time", "t2", "t2_time", "sold", "sold_time", "sold_pct", "best_pct", "sold_before_t1", "why"]


def parse(day, started, log):
    """Belle's side, stop and targets from a run log, or None."""
    env = {}
    for x in log.splitlines():
        m = re.match(r"\S+Z\s+(SYMBOL|LABEL|SIDE|SPY_STOP|SPY_T1|SPY_T2|WHY): ?(.*)$", x.lstrip("\ufeff"))
        if m:
            env.setdefault(m[1], m[2].strip())
    if not env.get("SYMBOL") or not env.get("SPY_T1"):
        return None
    m = re.findall(r"RETRY_SYMBOL: (\S+)", log)   # Dec 31: the first strike never filled and Max bought the next one in
    if m:
        k = lambda y: f"{int(y[-8:]) / 1000:g}{y[-9]}"
        env["LABEL"], env["SYMBOL"] = env.get("LABEL", "").replace(k(env["SYMBOL"]), k(m[-1]), 1), m[-1]
    r = dict.fromkeys(COLS, "")
    r.update(date=str(day), time_et=started, side=env.get("SIDE", ""), contract=env["SYMBOL"], label=env.get("LABEL", ""),
             spy_stop=env.get("SPY_STOP", ""), t1=env["SPY_T1"], t2=env.get("SPY_T2", ""), why=env.get("WHY", ""))
    return r


def spy_minutes(day):
    """[(minute, high, low)] for SPY, 09:30 to 15:58 ET."""
    h = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
    at = lambda hh, mm: dt.datetime.combine(day, dt.time(hh, mm), ET)
    end = min(at(15, 58), dt.datetime.now(ET) - dt.timedelta(minutes=16))   # the free plan holds back the last 15 minutes
    b = requests.get("https://data.alpaca.markets/v2/stocks/SPY/bars", headers=h, timeout=30,
                     params={"timeframe": "1Min", "feed": "sip", "start": at(9, 30).isoformat(), "end": end.isoformat(), "limit": 1000}).json().get("bars") or []
    out = []
    for x in b:
        t = dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00")).astimezone(ET)
        out.append((t.hour * 60 + t.minute, x["h"], x["l"]))
    return out


mins = lambda t: int(t[:2]) * 60 + int(t[3:5])


def grade(r, spy, fills):
    """Adds when the stop and the targets were reached on SPY, and the real fill and sale (results/peaks.csv)."""
    d, t0 = (1 if r["side"] == "CALLS" else -1), mins(r["time_et"])
    for c, v in (("t1", r["t1"]), ("t2", r["t2"])):
        m = next((m for m, hi, lo in spy if v and m > t0 and ((hi if d == 1 else lo) - float(v)) * d >= 0), None)
        r[c + "_time"] = f"{m // 60:02d}:{m % 60:02d}" if m else ""
    m = next((m for m, hi, lo in spy if r["spy_stop"] and m > t0 and ((lo if d == 1 else hi) - float(r["spy_stop"])) * d <= 0), None)
    r["stop_time"] = f"{m // 60:02d}:{m % 60:02d}" if m else ""
    f = [x for x in fills if x["date"] == r["date"] and x["contract"] == r["contract"] and int(x["qty"] or 0) and -2 <= mins(x["time_et"]) - t0 <= 11]
    if f:
        x = min(f, key=lambda x: abs(mins(x["time_et"]) - t0))
        r.update(entry=x["entry"], sold=x["sold"], sold_time=x["sold_time_et"], sold_pct=x["sold_pct"], best_pct=x["peak_pct"])
        if r["t1_time"] and x["sold_time_et"]:
            r["sold_before_t1"] = "yes" if x["sold_time_et"] < r["t1_time"] else "no"
    return r


def update(day):
    """Adds the day's morning trades. Returns the lines for Harper's review."""
    h = {"Accept": "application/vnd.github+json"}
    if os.environ.get("GH_TOKEN"):
        h["Authorization"] = "Bearer " + os.environ["GH_TOKEN"]
    j = requests.get(f"{API}/workflows/belle-manage.yml/runs", headers=h, timeout=30, params={"created": f"{day}..{day + dt.timedelta(days=1)}", "per_page": 100}).json()
    new = []
    for x in j.get("workflow_runs") or []:
        t = dt.datetime.fromisoformat(x["created_at"].replace("Z", "+00:00")).astimezone(ET)
        if t.date() != day or t.hour * 60 + t.minute >= 810 :
            continue
        try:
            jobs = requests.get(x["jobs_url"], headers=h, timeout=30).json().get("jobs") or []
            log = requests.get(f"{API}/jobs/{jobs[0]['id']}/logs", headers=h, timeout=60)
            log.raise_for_status()
            log.encoding = "utf-8"
            r = parse(day, f"{t:%H:%M}", log.text)
            if r:
                new.append(r)
        except Exception as e:
            print("target log failed", x["id"], e)
    rows = list(csv.DictReader(open(OUT))) if os.path.exists(OUT) else []
    if new:
        spy, fills = spy_minutes(day), list(csv.DictReader(open("results/peaks.csv")))
        if not spy:
            raise RuntimeError("no SPY prices, targets not graded")
        new = [grade(r, spy, fills) for r in new]
        rows = [r for r in rows if r["date"] != str(day)] + new
        rows.sort(key=lambda r: (r["date"], r["time_et"], r["contract"]))
        with open(OUT, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=COLS, restval="")
            w.writeheader()
            w.writerows(rows)
    L = ["## Belle's morning targets, calls and puts", ""]
    for r in [r for r in rows if r["date"] == str(day)]:
        hit = ", ".join(f"Target {k} {r[f't{k}']} {'hit ' + r[f't{k}_time'] + ' ET' if r[f't{k}_time'] else 'not hit'}" for k in (1, 2) if r[f"t{k}"])
        sold = f". Sold {r['sold_time']} ET at {r['sold_pct']}%" if r["sold_time"] else ""
        miss = ", BEFORE Target 1 hit" if r["sold_before_t1"] == "yes" and r["t1_time"] else ""
        L.append(f"- {r['time_et']} ET {r['side']} {r['label']}: {hit}{sold}{miss}")
    for s in ("CALLS", "PUTS"):
        g = [r for r in rows if r["side"] == s]
        if g:
            a, b = sum(bool(r["t1_time"]) for r in g), sum(r["sold_before_t1"] == "yes" and bool(r["t1_time"]) for r in g)
            L += ["", f"{s} since {rows[0]['date']}: Target 1 hit on {a} of {len(g)} contracts. Sold before Target 1 hit: {b}"]
    return L + [""]


if __name__ == "__main__":
    d = os.environ.get("AT_DATE", "").strip()
    print("\n".join(update(dt.date.fromisoformat(d) if d else dt.datetime.now(ET).date())))
