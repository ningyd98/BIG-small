"""Profile only the two optical entry checks in the original CPU cold read."""
import cProfile
import hashlib
import json
import pstats
import sys
from pathlib import Path
from time import perf_counter_ns
from unittest.mock import patch

here=Path(__file__).resolve().parent
plan=json.loads((here/'plan.json').read_bytes())
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
for f,digest in plan['input_sha256'].items():
    assert sha(Path(f))==digest,f
old=here.parent/'round-g1-fit03-q-retreat-live-entry-20261126'
sys.path.insert(0,str(old))
import entry_probe as entry

mode=sys.argv[1]
assert mode in ('profile','wall')
output=Path('cache/research/raw/20261129-g1-q-entry-cpu-profile')
output.mkdir(parents=True,exist_ok=True)
original=entry.entry_check
rows=[]
def checked(*args,**kwargs):
    profile=cProfile.Profile()
    start=perf_counter_ns()
    if mode=='profile':
        profile.enable()
    try:
        result=original(*args,**kwargs)
    finally:
        if mode=='profile':
            profile.disable()
    elapsed=(perf_counter_ns()-start)/1e6
    stats=pstats.Stats(profile).stats if mode=='profile' else {}
    def pack(item):
        (filename,line,name),(_,calls,own,total,_)=item
        return dict(file=Path(filename).name,line=line,name=name,calls=calls,own_ms=own*1000,cumulative_ms=total*1000)
    rows.append(dict(time_ms=elapsed,top=[pack(item) for item in sorted(stats.items(),key=lambda item:-item[1][3])[:24]]))
    return result
raw=output/(mode+'.json')
with patch.object(entry,'entry_check',checked):
    entry.cold(raw)
assert raw.read_bytes()==(entry.OUT/'cold-primary.json').read_bytes()==(entry.OUT/'cold-secondary.json').read_bytes()
assert len(rows)==2
print(json.dumps(dict(mode=mode,rows=rows,cold_sha256=sha(raw)),indent=2))
