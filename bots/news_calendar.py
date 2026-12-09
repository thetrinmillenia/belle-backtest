"""NEWS CALENDAR (Titi, Dec 9 2026). Reads the Forex Factory weekly calendar every weekday morning and saves this week's
USD news to results/news_calendar.json. No orders, no Discord.
  - red (High impact): a news day. On a news day no EOD alert is skipped, and some trade should happen at the news time.
  - orange (Medium impact): kept as a heads-up only.
The relay reads this file at every alert.
"""
import datetime as dt
import json
import os
from zoneinfo import ZoneInfo

import requests

ET = ZoneInfo("America/New_York")
URL = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"   # Forex Factory's own weekly export

r = requests.get(URL, timeout=30, headers={"User-Agent": "belle-news-calendar"})
r.raise_for_status()
out = []
for e in r.json():
    if e.get("country") != "USD" or e.get("impact") not in ("High", "Medium"):
        continue
    try:
        t = dt.datetime.fromisoformat(e["date"]).astimezone(ET)
    except Exception:
        continue
    out.append({"date": f"{t:%Y-%m-%d}", "time_et": f"{t:%H:%M}", "title": e.get("title", ""),
                "impact": "red" if e["impact"] == "High" else "orange"})
out.sort(key=lambda x: (x["date"], x["time_et"]))
os.makedirs("results", exist_ok=True)
with open("results/news_calendar.json", "w") as fh:
    json.dump({"updated": dt.datetime.now(ET).isoformat(timespec="minutes"), "events": out}, fh, indent=1)
for x in out:
    print(x["date"], x["time_et"], x["impact"], x["title"])
