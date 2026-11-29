"""Check archived gate outcomes and independently compare full reference arrays."""
import hashlib
import json
from pathlib import Path

import numpy as np

here=Path(__file__).resolve().parent
plan=json.loads((here/'plan.json').read_bytes())
out=Path(plan['out'])
result=json.loads((out/'result.json').read_bytes())
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
assert result['reference_sha256']==sha(out/'references.npz')
archive=Path('experiments/results/g1-t01-color-depth-controls-20261129/absent.npz')
assert sha(archive)==plan['inputs'][str(archive)]
with np.load(out/'references.npz') as reference,np.load(archive) as independent:
    assert np.array_equal(reference['rgb'],independent['rgb'])
    assert np.array_equal(reference['depth'],independent['color'])
    assert float(reference['robot_only'][120,187])==result['reference']['robot_only_center_m']
checks=result['controls']
assert checks['positive']['status']=='CLEAR' and checks['positive']['depth']['unknown_pixels']==0
assert checks['foreign']['status']=='BLOCKED' and checks['foreign']['reason']=='unregistered_near_surface'
assert checks['foreign']['depth']['unknown_pixels']>0
assert checks['repeat']['status']=='UNKNOWN' and checks['repeat']['reason']=='changed_episode_or_repeated_frame'
assert checks['wrong_source_frame']['status']=='UNKNOWN' and checks['wrong_source_frame']['reason']=='camera_registration_mismatch'
assert result['mixed_source']=='incorrect asset or camera registration'
print(json.dumps(result,indent=2,allow_nan=False))
