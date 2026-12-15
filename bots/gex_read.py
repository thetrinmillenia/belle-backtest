"""GEX READ (Titi, Dec 15 2026, approved). One post to #belle-reports at the 09:30 ET open (08:30 CT).

For now the levels come from Titi's ITM Matrix snapshot (free plan, does not change during the day), written
into results/gex_read.txt by hand. To do later: build the levels from Alpaca option data once she has the
Alpaca subscription. If the run starts before 09:30 ET it waits for the open, then posts.
"""
import datetime as dt
import os
import sys
import time
from zoneinfo import ZoneInfo

import requests

ET = ZoneInfo("America/New_York")
HOOK = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()   # #belle-reports, same as the report card
TXT = os.path.join(os.path.dirname(__file__), "..", "results", "gex_read.txt")

text = open(TXT, encoding="utf-8").read().strip()
now = dt.datetime.now(ET)
if not text.startswith("GEX READ") or now.strftime("%Y-%m-%d") not in open(TXT, encoding="utf-8").read().splitlines()[-1]:
    print("gex_read.txt is not today's read, not posting")
    sys.exit(0)
body = "\n".join(text.splitlines()[:-1]).strip()   # last line is the date stamp, not posted
openat = now.replace(hour=9, minute=30, second=0, microsecond=0)
if now < openat:
    wait = (openat - now).total_seconds()
    if wait > 3600:
        print("more than an hour before the open, not posting")
        sys.exit(0)
    print(f"waiting {int(wait)}s for the 09:30 ET open")
    time.sleep(wait)
print(body)
if HOOK:
    r = requests.post(HOOK, json={"content": body[:1900]}, timeout=15)
    print("discord", r.status_code)
