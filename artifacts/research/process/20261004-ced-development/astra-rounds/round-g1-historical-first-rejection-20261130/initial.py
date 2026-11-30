from pathlib import Path
import json,numpy as np
import diagnose_native_harness_stops as m
from cloud_edge_robot_arm.vision.servo import measure_registered_marker_grasp
p=Path('../harness-candidate-20261118/experiments/results/phase9/p1-live-development-20261119/native')
for i in (3,6,7,1,5,11,17,19):
    d=p/f'development-{i:02d}';j=json.loads((d/'evidence-manifest.json').read_bytes());c=m.FrozenCase(d,{x['path']:x for x in j['files']},{})
    e=c.json('component/episode.json');stage=1 if i in (3,6) else 2
    _,g=m._stage(c,stage);f='before' if stage==1 else 'component/frames/post-cloud'
    o=m.read_bound_frame(c,f,episode_id=e['episode_id']);m.check_frame_binding(o,g)
    tracker,diag=m.measure_initial_geometry(o,g)
    t=diag['entities']['target']
    if tracker is None:
        print(i,diag['reason'],str(t)[:800]);continue
    target=g.get('resolved_top_grasp_tcp');grasp,_=measure_registered_marker_grasp(o,c.json('scene-assignment.json')['marker_family_id'])
    print(i, 'registered-target delta mm',None if target is None or grasp is None else np.linalg.norm(grasp-np.array([target[k] for k in 'xyz']))*1000)
