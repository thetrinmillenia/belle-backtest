import sys,datetime as dt;sys.path.insert(0,'bots')
import tp_levels as T,es_data
ET=T.ET;d=dt.date(2026,12,31)
def show(p):
    print(p['kind'],p['locked'],'trend',p['trend'],p['trend_es'],'basis',p['basis'])
    for s in('up','down'):print('  ',s,[(x['tp'],x['spx'],x['type']) for x in p[s]])
for k,t in(('AM',(10,0)),('E1',(13,30)),('E2',(14,30))):
    show(T.locked(d,k,dt.datetime(2026,12,31,16,30,tzinfo=ET),save=False))
print('trend now',T.trend_now())
import belle
for h in(12,14):print(belle.target_block(dt.datetime(2026,12,31,h,10,tzinfo=ET)));print('--')
for a in(('1m','1d'),('5m','5d'),('1h','7d')):
    x=belle.bars('ES=F',*a);print(a,len(x),x.index[0],x.index[-1])
import max_brief
print(max_brief.hour_shift(d,'15:00',False));print(max_brief.four_hour(d,'15:00',False))
