import requests,time
for u in ["https://belle-backtest-belle-cron.vercel.app/api/alert","https://belle-cron.vercel.app/api/alert"]:
    t=time.time()
    try: r=requests.get(u,timeout=20); print("PING",u,r.status_code,round(time.time()-t,2),"s",r.text[:150])
    except Exception as e: print("PING",u,"ERR",e)
    t=time.time()
    try: r=requests.post(u,json={},timeout=20); print("PING POST no key",u,r.status_code,round(time.time()-t,2),"s",r.text[:150])
    except Exception as e: print("PING",u,"ERR",e)
