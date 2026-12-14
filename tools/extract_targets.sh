#!/bin/bash
# Pull Belle's stop / targets / trend-day flag from every Penny run (env lines in the run log)
echo "run_id,created,symbol,order_id,spy_stop,spy_t1,spy_t2,side,label,trend" > data/penny_targets_all.csv
gh run list -R "$GITHUB_REPOSITORY" -w belle-manage.yml -L 1000 --json databaseId,createdAt -q '.[]|"\(.databaseId) \(.createdAt)"' |
while read id t; do
  gh run view "$id" -R "$GITHUB_REPOSITORY" --log 2>/dev/null | python3 -c "
import sys,csv,re
d={}
for l in sys.stdin:
    m=re.search(r'  (SYMBOL|ORDER_ID|SPY_STOP|SPY_T1|SPY_T2|SIDE|LABEL): (.*)$',l)
    if m and m.group(1) not in d: d[m.group(1)]=m.group(2).strip()
    m=re.search(r'trend day: (True|False)',l)
    if m and 'trend' not in d: d['trend']=m.group(1)
csv.writer(sys.stdout).writerow(['$id','$t',d.get('SYMBOL',''),d.get('ORDER_ID',''),d.get('SPY_STOP',''),d.get('SPY_T1',''),d.get('SPY_T2',''),d.get('SIDE',''),d.get('LABEL',''),d.get('trend','')])" >> data/penny_targets_all.csv
done
wc -l data/penny_targets_all.csv
