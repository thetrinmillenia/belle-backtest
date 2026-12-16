import sys; sys.path.insert(0, "bots"); import penny_common as p
print("GH set:", bool(p.GH)); r = p._start("shadow.yml", {"mode": "record", "sym": ""}); print("START STATUS", r.status_code, r.text[:200])
