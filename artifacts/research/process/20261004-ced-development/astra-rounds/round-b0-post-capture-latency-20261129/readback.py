import hashlib
import json
from pathlib import Path
import pstats

here=Path(__file__).resolve().parent
plan=json.loads((here/"plan.json").read_bytes())
for name,digest in (plan["source_sha256"]|plan["evidence_sha256"]).items():
    assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==digest
out=Path(plan["private_output"])
profile=out/"capture.pstats"
stats=pstats.Stats(str(profile))
def key(f):
    return [Path(f[0]).name,f[1],f[2]]
summary=[]
for f,row in stats.stats.items():
    if (Path(f[0]).name,f[2]) in {("visual_bootstrap.py","_load"),("visual_bootstrap.py","_plain"),
                                  ("worker_runtime.py","verification_state"),("sqlite.py","_visual_original_locked")}:
        callers=sorted(row[4].items(),key=lambda x:x[1][3],reverse=True)
        summary.append(dict(fn=key(f),calls=row[1],own_s=row[2],inclusive_s=row[3],
                            callers=[dict(fn=key(k),calls=v[0],inclusive_s=v[3]) for k,v in callers[:4]]))
clock=json.loads((out/"clock.json").read_bytes())
raw=json.loads((out/"raw_episode_v3/raw-records.json").read_bytes())
assert not raw["actions"] and not raw["commands"]
print(json.dumps(dict(profile_sha256=hashlib.sha256(profile.read_bytes()).hexdigest(),clock_sha256=hashlib.sha256((out/"clock.json").read_bytes()).hexdigest(),
    total_s=stats.total_tt,calls=stats.total_calls,summary=sorted(summary,key=lambda v:v["fn"]),terminal=clock["terminal"]["reason"],actions=0,formal=0),indent=2))
