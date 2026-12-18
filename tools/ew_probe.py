import requests
H={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36","Accept":"application/json, text/plain, */*","Referer":"https://www.earningswhispers.com/calendar"}
for u in ["https://api.nasdaq.com/api/calendar/earnings?date=2026-12-18","https://api.nasdaq.com/api/calendar/earnings?date=2026-12-17",
          "https://www.earningswhispers.com/calendar","https://www.earningswhispers.com/api/caldata/20261218","https://www.earningswhispers.com/api/caldata/20261217",
          "https://www.earningswhispers.com/api/getcalendar?date=20261217","https://www.earningswhispers.com/calendar/20261217"]:
    try:
        r=requests.get(u,headers=H,timeout=20); t=r.text
        print("URL",u,r.status_code,r.headers.get("content-type"),len(t)); print("  ",t[:300].replace("\n"," "))
        if "calendar" in u and "text/html" in (r.headers.get("content-type") or ""):
            import re; print("  scripts:", re.findall(r'src="([^"]+\.js[^"]*)"',t)[:10]); print("  api:", sorted(set(re.findall(r'["\'](/api/[^"\']+)',t)))[:20])
    except Exception as e: print("URL",u,"ERR",e)
