import sys, datetime as dt; sys.path.insert(0, "bots")
import target_wicks as w
d = dt.datetime.now(w.ET).date(); M = w.minutes(d); print("MIN", len(M), min(M), max(M))
for b in w.five(M): print("B5", w.hm(b[0]), *[round(x, 2) for x in b[1:]])
for r in w.grade(d, M): print("G", r)
