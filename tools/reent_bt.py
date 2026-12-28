"""Titi, Dec 28: run the data we're questioning. Every Penny order since Dec 8 (paper account): re-entries (and duplicate re-entries),
results by time window and by bot. Buys matched to sells in order, per contract, per day. Read only."""
import os, re, collections, datetime as dt, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York")
H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
O, after = [], "2026-12-08T00:00:00Z"
while True:
    j = requests.get("https://paper-api.alpaca.markets/v2/orders", headers=H, timeout=30,
                     params={"status": "closed", "after": after, "limit": 500, "direction": "asc"}).json()
    if not j: break
    O += j; after = j[-1]["submitted_at"]
    if len(j) < 500: break
O = [o for o in {o["id"]: o for o in O}.values() if o.get("filled_at") and float(o.get("filled_qty") or 0) > 0]
O.sort(key=lambda o: o["filled_at"])
t = lambda o: dt.datetime.fromisoformat(o["filled_at"].replace("Z", "+00:00")).astimezone(ET)
def tag(o):
    c = o.get("client_order_id") or ""
    if c.startswith("penny-re"): return "re-entry"
    m = re.match(r"penny-([a-z]+)-", c)
    if not m: return "other"
    return "Belle (Penny)" if m.group(1) == "2026" else m.group(1)
Q, T = collections.defaultdict(list), []
for o in O:
    k = (t(o).date(), o["symbol"]); n = int(float(o["filled_qty"])); p = float(o["filled_avg_price"])
    if o["side"] == "buy":
        Q[k] += [[t(o), p, tag(o), o["symbol"]] for _ in range(n)]
    else:
        for _ in range(n):
            if Q[k]:
                b = Q[k].pop(0); T.append(dict(day=b[0].date(), tin=b[0], sym=b[3], bot=b[2], inp=b[1], out=p, tout=t(o), pl=(p - b[1]) * 100))
print("START", len(O), "filled orders,", len(T), "contracts closed,", T[0]["day"], "to", T[-1]["day"])
def show(name, v):
    if not v: print(f"  {name}: none"); return
    w = sum(x["pl"] > 0 for x in v)
    print(f"  {name}: {len(v)} contracts | won {w/len(v)*100:.0f}% | P/L ${sum(x['pl'] for x in v):+,.0f} | avg {sum(x['pl']/x['inp']/100 for x in v)/len(v)*100:+.0f}%")
spx = lambda v: [x for x in v if x["sym"].startswith("SPXW")]
spy = lambda v: [x for x in v if x["sym"].startswith("SPY")]
print("A) RE-ENTRIES")
R = [x for x in T if x["bot"] == "re-entry"]
show("all re-entries", R); show("SPX", spx(R)); show("SPY", spy(R))
for x in R: print(f"    {x['day']} {x['tin']:%H:%M:%S} {x['sym']} {x['inp']:.2f} -> {x['out']:.2f} ({x['tout']:%H:%M}) ${x['pl']:+.0f}")
d, dup = [], 0
for i, x in enumerate(R):
    if any(y["sym"][:4] == x["sym"][:4] and y["sym"][-9] == x["sym"][-9] and 0 < (x["tin"] - y["tin"]).total_seconds() <= 300 for y in R[:i]):
        dup += 1; d.append(x)
show(f"extra (duplicate) buys within 5 min", d)
show("re-entries if only one per signal", [x for x in R if x not in d])
print("B) BY ENTRY WINDOW (ET)")
W = [("09:30-10:59", 570, 660), ("11:00-12:29", 660, 750), ("12:30-13:59", 750, 840), ("14:00-14:59", 840, 900), ("15:00-16:00", 900, 961)]
for n, a, b in W:
    v = [x for x in T if a <= x["tin"].hour * 60 + x["tin"].minute < b]
    show(f"{n} SPX", spx(v)); show(f"{n} SPY", spy(v))
print("C) BY BOT")
for b in sorted({x["bot"] for x in T}):
    show(b, [x for x in T if x["bot"] == b])
print("D) BY DAY")
for day in sorted({x["day"] for x in T}):
    v = [x for x in T if x["day"] == day]; print(f"  {day}: {len(v)} contracts | ${sum(x['pl'] for x in v):+,.0f}")
show("TOTAL", T)
