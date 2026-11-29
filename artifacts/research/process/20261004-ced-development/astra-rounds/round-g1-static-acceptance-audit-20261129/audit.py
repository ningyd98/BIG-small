"""Recheck sealed training scores and their original per-batch qualification."""
import json
from pathlib import Path
from scripts.graduation import g1_complete_trials as trials

here=Path(__file__).resolve().parent
read=trials.read
p=read(here/'plan.json')
for f,h in p['inputs'].items():
    assert trials.sha(Path(f))==h,f
paired=here.parent/'round-g1-formal-paired-20261124'
scores=read(paired/'paired-results.public.json')
visibility=read(paired/'live-visibility.public.json')
allocation=read(paired/'trial-allocation.public.json')
assert scores['allocation_sha256']==trials.sha(paired/'trial-allocation.public.json')
assert visibility['allocation_sha256']==scores['allocation_sha256']
arms={}
for arm in ['original','dual']:
    cases=[c for c in scores['cases'] if c['arm']==arm]
    metric=scores['metrics']['joint_success']['by_arm'][arm]
    assert len(cases)==metric['allocated']==4 and sum(c['joint_success'] for c in cases)==metric['successes']
    v=visibility['by_arm'][arm]['all_frames']
    arms[arm]=dict(allocated=len(cases),completed=metric['successes'],valid_frames=v['usable'],
                   frames=v['frames'],p90_mm=v['top_p90_mm'],verified_posts=[c['verified_posts'] for c in cases])
reg=read(Path(p['private'])/'registration.json')
report=[]
for allocation_file in map(Path,p['allocations']):
    batch=read(allocation_file)
    directory=allocation_file.parent
    records=[]
    for file in map(Path,p['score_files']):
        if file.parent.parent==directory:
            records.append(trials.read_sealed_score(file,p['inputs'][str(file)]))
    try:
        trials.training_gate(records,batch['runtime_build_sha256'],batch['calibration_sha256'])
    except ValueError as exc:
        reason=str(exc)
    else:
        reason=None
    report.append(dict(batch=directory.name,scores=[dict(id=r['id'],qualified=r['qualified']) for r in records],
                       accepted=reason is None,reason=reason))
print(json.dumps(dict(plan_sha256=trials.sha(here/'plan.json'),arms=arms,batches=report,
                      acceptance=reg['acceptance'],formal_claims=reg['formal_claims']),indent=2))
