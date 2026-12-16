"""Bigger stops on morning trades (read only). Every morning contract in results/peaks.csv: raw 1 minute bars from the entry to 15:59."""
import csv, datetime as dt, os, time, requests
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); H = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"].strip(), "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"].strip()}
R = [r for r in csv.DictReader(open("results/peaks.csv")) if "10:00" <= r["time_et"] <= "12:30" and r["source"] != "manual" and r["entry"]]
for day in sorted({r["date"] for r in R}):
    G = [r for r in R if r["date"] == day]; d = dt.date.fromisoformat(day); B, tok = {}, None
    while True:
        p = {"symbols": ",".join(sorted({g["contract"] for g in G})), "timeframe": "1Min", "start": dt.datetime.combine(d, dt.time(10, 0), ET).isoformat(), "end": dt.datetime.combine(d, dt.time(15, 58), ET).isoformat(), "limit": 10000}
        if tok: p["page_token"] = tok
        time.sleep(.7); q = requests.get("https://data.alpaca.markets/v1beta1/options/bars", headers=H, params=p, timeout=60)
        if q.status_code != 200: time.sleep(8); continue
        j = q.json()
        for k, v in (j.get("bars") or {}).items(): B.setdefault(k, []).extend(v)
        tok = j.get("next_page_token")
        if not tok: break
    for g in G:
        hh, mm = map(int, g["time_et"].split(":")); t0 = hh * 60 + mm; o = []
        for b in B.get(g["contract"], []):
            t = dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(ET); m = t.hour * 60 + t.minute - t0
            if m >= 1: o.append(f"{m}:{b['o']:g}:{b['h']:g}:{b['l']:g}:{b['c']:g}")
        print(f"M,{day},{g['time_et']},{g['source'].split(':')[0]},{g['contract']},{g['entry']},{' '.join(o)}", flush=True)
