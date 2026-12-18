import requests
H={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36","Accept":"application/json","Referer":"https://www.earningswhispers.com/calendar"}
for d in ("20261216","20261217","20261218","20261221"):
    j=requests.get(f"https://www.earningswhispers.com/api/caldata/{d}",headers=H,timeout=20).json()
    print("DAY",d,len(j),"keys",list(j[0].keys()) if j else "")
    for x in sorted(j,key=lambda x:-(x.get("marketCap") or 0))[:12]: print("   ",x["ticker"],x["releaseTime"],x.get("marketCap"),x.get("epsTime"),x.get("total"))
