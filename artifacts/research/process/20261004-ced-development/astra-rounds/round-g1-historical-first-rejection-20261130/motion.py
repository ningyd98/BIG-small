import json,numpy as np
from pathlib import Path
import diagnose_native_harness_stops as native
from cloud_edge_robot_arm.vision.servo import measure_registered_marker_grasp
root=Path('../harness-candidate-20261118/experiments/results/phase9/p1-live-development-20261119/native')
for i in (9,13):
    d=root/f'development-{i:02d}';files=json.loads((d/'evidence-manifest.json').read_bytes())['files'];case=native.FrozenCase(d,{x['path']:x for x in files},{})
    e=case.json('component/episode.json');fam=case.json('scene-assignment.json')['marker_family_id'];out=[]
    for n in ([65,66] if i==9 else [53,54]):
        o=native.read_bound_frame(case,f'component/servo-frames/step-02/sample-{n:04d}',episode_id=e['episode_id'])
        from cloud_edge_robot_arm.vision import servo
        family=servo.marker_family(fam) if hasattr(servo,'marker_family') else native.marker_family(fam)
        if i==13:out.append(measure_registered_marker_grasp(o,fam)[0]);continue
        from unittest.mock import patch
        rec=[]; original=servo.detect_pose_marker
        def observe(*a,**kw):
            result=original(*a,**kw);rec.append(result);return result
        with patch.object(servo,'detect_pose_marker',observe):
            try:measure_registered_marker_grasp(o,fam)
            except ValueError as ex:assert str(ex)=='servo registered object is not upright'
        rotation=np.array(rec[0].rotation_marker_to_world).reshape(3,3)@np.array(family.marker_to_object).reshape(4,4)[:3,:3].T
        print(i,n,'estimated upright cosine',rotation[2,2])
    if out:print(i,'measured target displacement mm',np.linalg.norm(out[1]-out[0])*1000)
