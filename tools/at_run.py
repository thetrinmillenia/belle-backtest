import sys, datetime as dt; sys.path.insert(0, "bots"); import alert_targets as a
for d in (dt.date(2026,12,1)+dt.timedelta(days=i) for i in range(16)):
    if d.weekday() < 5:
        try: a.update(d)
        except Exception as e: print("ERR", d, e)
L = a.update(dt.date(2026,12,16)) if False else []
for x in open(a.OUT): print("C|" + x.rstrip())
