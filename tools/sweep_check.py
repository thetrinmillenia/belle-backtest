import datetime as dt, sys, os
sys.path.insert(0, "bots")
import penny_common as p
for d in (-1, 1):
    print(d, p.sweep_setup(dt.date.today(), d, 702.8))
