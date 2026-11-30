"""Reach the genuine native contract constructor and stop on the absent live lease."""
import hashlib,json,sys
from datetime import UTC,datetime,timedelta
from pathlib import Path
tree=Path.cwd().resolve()
site=Path(sys.executable).absolute().parent.parent/"lib/python3.12/site-packages"
sys.path[:0]=[str(tree),str(tree/"src"),str(tree/"training/site"),str(site)]
from cloud_edge_robot_arm.research.native_collection_grounding import build_collection_contract_v2
from cloud_edge_robot_arm.vision.observations import RGBDObservation
from cloud_edge_robot_arm.contracts import TaskContract
from scripts.graduation.perception_io import pinned,sha
private=tree.parents[2]
bdir=private/'batches/train-supervised-fit'
sdir=private/'startup-protocols/train-supervised-fit'
index=pinned(sdir/'index.json','f073ff2124d0c0f0b116540d6c099a31b581720e468348f82caeff1555481125')
cal=tree/'training/calibration'
m=json.loads((cal/'manifest.json').read_bytes())
frame=next(row for row in m['frames'] if row['role']=='table')
frame_path=cal/frame['file']
assert sha(frame_path)==frame['sha256']
observation=RGBDObservation.model_validate_json(frame_path.read_bytes())
rows=[]
for r in index['cases']:
    p=pinned(sdir/r['protocol_file'],r['sha256'])
    allocation=pinned(bdir/r['case']/'allocation.json',p['allocation_sha256'])
    start=datetime(2000,1,1,tzinfo=UTC)
    owner=dict(task_id=p['fixed']['task_id'],plan_id=p['fixed']['plan_id'],issued_at=start,
               deadline_at=start+timedelta(hours=1),role_sha256=p['role_sha256'])
    try:
        build_collection_contract_v2(assignment=allocation['case'],current_owner=owner,
            geometry=allocation['geometry'],source_hashes=allocation['sources_sha256'],
            observation=observation,protocol_settings={'timeout_basis':'physics_steps'})
    except KeyError as exc:
        assert exc.args==('lease',)
        tb=exc.__traceback__
        while tb.tb_frame.f_code is not build_collection_contract_v2.__code__:tb=tb.tb_next
        actual=tb.tb_frame.f_locals['contract']
    else:raise AssertionError('native compiler reached past missing lease')
    expected=TaskContract(task_id=owner['task_id'],timestamp=start,issued_at=start,valid_until=owner['deadline_at'],
                          **p['contract_fields'])
    assert actual==expected
    rows.append(dict(case=r['case'],native_contract_equal=True,original_stop="missing lease",signed=False,
                     constructor_result_sha256=hashlib.sha256(actual.model_dump_json().encode()).hexdigest()))
print(json.dumps(dict(calibration_frame_sha256=frame['sha256'],placeholder_clock=True,rows=rows),sort_keys=True))
