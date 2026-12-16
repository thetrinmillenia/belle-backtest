import sys,datetime as dt,os; sys.path.insert(0,'tools'); import esme_1330 as E
h={"APCA-API-KEY-ID":os.environ["ALPACA_KEY_ID"],"APCA-API-SECRET-KEY":os.environ["ALPACA_SECRET_KEY"]}
for d in (10,11,14,15): print("GRADE",d,E.first_alert(dt.date(2026,12,d)),E.grade(dt.date(2026,12,d),h))
