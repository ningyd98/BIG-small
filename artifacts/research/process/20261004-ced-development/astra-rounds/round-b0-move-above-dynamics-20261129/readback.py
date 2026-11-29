"""Read the sealed early stop and independently bound endpoint separations."""
import json
import math
import hashlib
from pathlib import Path

import mujoco
import numpy as np

here=Path(__file__).resolve().parent
plan=json.loads((here/'plan.json').read_bytes())
out=Path(plan['private_output'])
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def readlines(p):
    return [json.loads(line) for line in p.read_bytes().splitlines()]
xml=next(Path(f) for f in plan['input_sha256'] if f.endswith('compiled.xml'))
control_file=xml.parent/'capture/physical.jsonl'
assert all(sha(Path(f))==h for f,h in plan['input_sha256'].items())
control={r['step']:r for r in readlines(control_file)}
rows=readlines(out/'physical.jsonl')
failure=json.loads((out/'first-failure.json').read_bytes())
assert failure['step']==rows[-1]['step'] and [r['step'] for r in rows]==list(range(120,failure['step']+1))
m=mujoco.MjModel.from_xml_path(str(xml));d=mujoco.MjData(m)
indices=[i for i in range(m.ngeom) if m.geom(i).name not in ('table','object_geom','target_region_geom')]
def bounds(i):
    rot=d.geom_xmat[i].reshape(3,3)
    center,half=np.split(m.geom_aabb[i],2)
    return d.geom_xpos[i]+rot@center,abs(rot)@half
min_gap=float('inf')
max_tcp_delta=0.
for r in rows:
    d.qpos[:9]=r['robot_qpos']
    d.qpos[9:12]=r['object_center_m']
    mujoco.mju_mat2Quat(d.qpos[12:16],np.array(r['object_rotation_row_major']))
    mujoco.mj_fwdPosition(m,d)
    c,h=bounds(m.geom('object_geom').id)
    gaps={}
    for i in indices:
        p,b=bounds(i)
        gaps[m.geom(i).name]=float(np.linalg.norm(np.maximum(0,abs(p-c)-h-b)))
    min_gap=min(min_gap,min(gaps.values()))
    max_tcp_delta=max(max_tcp_delta,math.dist(d.site('tcp').xpos,r['tcp_position_m']))
    s=control[r['step']]
    assert r['sim_time_s']==s['sim_time_s']
    assert all(r[k]==s[k] for k in ('object_center_m','object_rotation_row_major','object_velocity','contacts'))
assert min_gap>0
print(json.dumps(dict(first_failure=failure,trace_sha256=sha(out/'physical.jsonl'),
    failure_sha256=sha(out/'first-failure.json'),samples=len(rows),
    skill_integrations=rows[-1]['step']-120,passive_object_state_exact_matches=len(rows),
    stopped_native_clearance_m=rows[-1]['min_robot_gap_m'],stopped_native_geom=rows[-1]['closest_geom'],
    reconstructed_stop_aabb_lower_bound_m=gaps,min_reconstructed_gap_over_samples_m=min_gap,
    max_reconstructed_tcp_difference_m=max_tcp_delta,skill_returned=False,
    completed_five_second_window=False,formal_trials=0),indent=2))
