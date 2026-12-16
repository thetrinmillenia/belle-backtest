"""THE EOD RACE (Titi, Dec 15 2026): Ella, Eden and Esme compete to bring home the most gains for Titi by the close.

Runs in Nora's job after the close. Read only, PAPER account, no Discord. Every buy made by one of the three is paired with
its real sale (first in, first out on that contract), SPX and SPY together. Most dollars wins the day.
The race only keeps score: it never changes a bot's size, price cap or rules, so nobody can win by risking more.
Writes results/eod_race.csv (one row per bot per day) and results/eod_race.md (the standings).
"""
import csv
import datetime as dt
import os
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
TRADE = "https://paper-api.alpaca.markets"
BOTS = ("ella", "eden", "esme")
START = dt.date(2026, 12, 10)
CSV, MD = "results/eod_race.csv", "results/eod_race.md"


def score(orders):
    """{bot: {"pl", "cost", "best", "contracts"}} for one day's filled orders. Sales go to the oldest open lot."""
    out, lots = {}, {}
    for o in sorted((o for o in orders if o.get("filled_at") and len(o.get("symbol", "")) > 15), key=lambda o: o["filled_at"]):
        s, q, p = o["symbol"], float(o["filled_qty"]), float(o["filled_avg_price"])
        if o["side"] == "buy":
            cid = str(o.get("client_order_id") or "").split("-")
            lots.setdefault(s, []).append({"bot": cid[1] if len(cid) > 1 else "", "q": q, "n": q, "p": p, "got": 0.0, "s": s})
            continue
        for lot in lots.get(s, []):
            m = min(q, lot["q"])
            lot["q"] -= m
            lot["got"] += m * p
            q -= m
            if q <= 0:
                break
    for lot in (x for v in lots.values() for x in v):
        if lot["bot"] not in BOTS:
            continue
        r = out.setdefault(lot["bot"], {"pl": 0.0, "cost": 0.0, "best": -100.0, "contracts": []})
        r["pl"] += (lot["got"] - lot["n"] * lot["p"]) * 100   # a contract never sold expired at zero
        r["cost"] += lot["n"] * lot["p"] * 100
        pct = (lot["got"] / (lot["n"] * lot["p"]) - 1) * 100
        r["best"] = max(r["best"], pct)
        r["contracts"].append(f"{'SPX' if lot['s'].startswith('SPXW') else 'SPY'} {int(lot['s'][-8:]) / 1000:g}{lot['s'][-9]} {pct:+.0f}%")
    return out


def standings(path=CSV):
    """[(bot, total $, days won, days traded, best %)], leader first."""
    t = {b: [0.0, 0, 0, None] for b in BOTS}
    if os.path.exists(path):
        for r in csv.DictReader(open(path)):
            x = t[r["bot"]]
            x[0] += float(r["pl"])
            x[1] += int(r["won"])
            x[2] += 1
            x[3] = float(r["best_pct"]) if x[3] is None else max(x[3], float(r["best_pct"]))
    return sorted(((b, *v) for b, v in t.items()), key=lambda x: -x[1])


def main():
    import requests
    h = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
    now, rows, d = dt.datetime.now(ET), [], START
    last = now.date() if now.hour >= 16 else now.date() - dt.timedelta(days=1)
    while d <= last:
        if d.weekday() < 5:
            a = dt.datetime.combine(d, dt.time(9, 0), ET).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            b = dt.datetime.combine(d, dt.time(17, 0), ET).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            od = requests.get(f"{TRADE}/v2/orders", headers=h, timeout=20,
                              params={"status": "all", "after": a, "until": b, "direction": "asc", "limit": 500}).json()
            s = score(od if isinstance(od, list) else [])
            top = max((v["pl"] for v in s.values()), default=0)
            for bot in BOTS:
                if bot in s:
                    v = s[bot]
                    rows.append([d, bot, round(v["pl"], 2), round(v["best"]), int(v["pl"] == top and top > 0), " / ".join(v["contracts"])])
        d += dt.timedelta(days=1)
    with open(CSV, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "bot", "pl", "best_pct", "won", "contracts"])
        w.writerows(rows)
    L = ["# 🏁 The EOD race: Ella vs Eden vs Esme", "", "Who brings home the most gains by the close. Paper trades, real fills.", "",
         "| Place | Bot | Total gains | Days won | Days traded | Best contract |", "|---|---|---|---|---|---|"]
    for i, (bot, pl, won, n, best) in enumerate(standings()):
        L.append(f"| {i + 1} | **{bot.title()}** | {'+' if pl >= 0 else '-'}${abs(pl):,.0f} | {won} | {n} | {'none yet' if best is None else f'{best:+.0f}%'} |")
    L += ["", "| Day | Bot | Gains | Contracts | Won the day |", "|---|---|---|---|---|"]
    for r in reversed(rows):
        L.append(f"| {r[0]} | {r[1].title()} | {'+' if r[2] >= 0 else '-'}${abs(r[2]):,.0f} | {r[5]} | {'🏆' if r[4] else ''} |")
    open(MD, "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
