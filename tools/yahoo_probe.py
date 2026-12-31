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
for s in ("ES%3DF","NQ%3DF","ESH27.CME","NQH27.CME","MES%3DF","MNQ%3DF","ESM27.CME","%5EGSPC"):
    print("##",s)
    for p in (dict(interval="5m",range="1d"),dict(interval="5m",range="5d"),dict(interval="5m",range="1mo"),dict(interval="5m",range="60d"),dict(interval="1h",range="1mo"),dict(interval="1h",range="5d"),dict(interval="1d",range="1mo"),dict(interval="5m",period1=now-5*86400,period2=now),dict(interval="1h",period1=now-20*86400,period2=now,includePrePost="true")):
        print({k:v for k,v in p.items()},raw(s,**p));time.sleep(.4)
print("q2",raw("ES%3DF","query2",interval="5m",range="5d"))
import yfinance as yf
print("yf",yf.__version__)
for per in ("5d","1mo","60d"):
    d=yf.download("ES=F",period=per,interval="5m",prepost=True,progress=False,auto_adjust=False);print(per,len(d),d.index[-1] if len(d) else None)
