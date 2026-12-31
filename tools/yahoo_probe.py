import datetime as dt,time,requests
U={"User-Agent":"Mozilla/5.0"}
def raw(sym,host="query1",**p):
    try:
        r=requests.get(f"https://{host}.finance.yahoo.com/v8/finance/chart/{sym}",params=p,headers=U,timeout=15);j=r.json()["chart"];
        if j.get("error"):return r.status_code,j["error"]
        x=j["result"][0];t=x.get("timestamp") or [];c=x["indicators"]["quote"][0].get("close") or []
        return r.status_code,x["meta"].get("symbol"),x["meta"].get("shortName"),x["meta"].get("regularMarketTime") and str(dt.datetime.fromtimestamp(x["meta"]["regularMarketTime"],dt.timezone.utc)),len(t),"last",str(dt.datetime.fromtimestamp(t[-1],dt.timezone.utc)) if t else None,[v for v in c if v][-1:] 
    except Exception as e:return type(e).__name__,str(e)[:120]
now=int(time.time())
for s in ("ES%3DF","NQ%3DF"):
    print("##",s)
    for iv,rs in (("1m",("1d","5d","7d","8d")),("2m",("5d","1mo")),("5m",("6d","7d","8d","10d","15d","1mo","60d")),("1h",("10d","1mo","3mo"))):
        for r in rs:
            for h in ("query1","query2"):
                print({"i":iv,"r":r,"h":h},raw(s,h,interval=iv,range=r));time.sleep(.3)
    for dd in (6,7,8,10):
        print({"i":"5m","days":dd},raw(s,interval="5m",period1=now-dd*86400,period2=now))
    for dd in (1,3,6,7):
        print({"i":"1m","days":dd},raw(s,interval="1m",period1=now-dd*86400,period2=now))
print("clock",dt.datetime.now(dt.timezone.utc))
