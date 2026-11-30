"""Verify accepted per-frame errors and percentile interpolation without the scoring routine."""
import hashlib,json,math
from pathlib import Path
r=Path(__file__).resolve().parent
pred=json.loads((r/'prediction-2.json').read_bytes());scores=json.loads((r/'score-2.json').read_bytes())
base=Path('experiments/results/g1-complete-cv-repair-20261125/batches/train-full-04')
for case,report in scores.items():
    raw=(base/case/'instance/offline-truth.json').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==report['truth_sha256']
    clock={(s['episode_id'],s['physics_step'],s['sim_time_s']):s for s in json.loads(raw)['samples']}
    errors={};actual={}
    for x in pred:
        if x['case']!=case or x['point'] is None:continue
        s=clock[x['episode'],x['step'],x['time']]
        rotation=s['object_geom_rotation_row_major'];height=s['object_half_extent_m'][2]
        xyz=[v+height*rotation[3*i+2] for i,v in enumerate(s['object_geom_position_m'])]
        value=1000*math.dist(xyz,x['point']);errors.setdefault(x['stage'],[]).append(value);actual[x['frame_id']]=value
    for x in report['per_exposure']:
        if x['error_mm'] is not None:assert abs(actual[x['frame_id']]-x['error_mm'])<1e-10
    for stage,summary in report['stages'].items():
        vals=sorted(errors.get(stage,[]));assert len(vals)==summary['matched']
        if vals:
            i=.9*(len(vals)-1);lo=math.floor(i);hi=math.ceil(i)
            assert abs(vals[lo]+(i-lo)*(vals[hi]-vals[lo])-summary['p90_mm'])<1e-10
    print(case,len(actual),"matched same-clock top centers; independent Euclidean errors and P90 verified")
