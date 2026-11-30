"""Historical training RGB-D input, historical decision clock only in isolated replay."""
import hashlib,json
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
import sys
r=Path(__file__).resolve().parent
build=json.loads((r/"build.json").read_bytes())
tree=(Path("experiments/results/g1-training-endwing-execution-recipes-20261130/builds")/build["generation"]/"runtime-source").resolve()
sys.path[:0]=[str(tree/"src"),str(tree)]
from cloud_edge_robot_arm.vision.observations import RGBDObservation
from cloud_edge_robot_arm.research.native_collection_grounding import bootstrap_collection_tracker
from scripts.graduation import dynamic_vision
from cloud_edge_robot_arm.vision import servo
from cloud_edge_robot_arm.contracts import Pose
r=Path(__file__).resolve().parent
d=Path('experiments/results/g1-complete-cv-repair-20261125/batches/train-full-04/cvfix-t02')
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
plan=read(r.parent/'round-g1-training-optical-action-session-20261130'/'plan.json')
for p,h in plan['inputs'].items():
    if p.startswith('experiments/'):assert sha(Path(p))==h
inst=d/'instance';alloc=read(d/'allocation.json');ix=read(inst/'pixel-index.json')
assert ix['allocation_sha256']==sha(d/'allocation.json')
assert sha(inst/'local-clearance.json')==read(inst/'local-clearance-seal.json')['local_clearance_sha256']
assert Path(servo.__file__).resolve().is_relative_to(tree) and Path(dynamic_vision.__file__).resolve().is_relative_to(tree)
manifest = tree/"runtime-build.json"
assert sha(manifest)==tree.parent.name and alloc["runtime_build_sha256"]!=tree.parent.name
inventory=read(manifest)["runtime_files_sha256"]
for source in ("scripts/graduation/dynamic_vision.py","src/cloud_edge_robot_arm/vision/servo.py",
               "src/cloud_edge_robot_arm/vision/tracking.py","src/cloud_edge_robot_arm/research/native_collection_grounding.py"):
    assert sha(tree/source)==inventory[source]
report=read(inst/'run.json')
roles=report['frame_roles']
def get(label):
    role=next(row for row in roles if row['label']==label)
    row=next(x for x in ix['frames'] if x['frame_id']==role['frame_id'])
    p=inst/row['file'];assert sha(p)==row['file_sha256']
    frame=RGBDObservation.model_validate_json(p.read_bytes())
    assert frame.checksum_sha256==role['checksum_sha256']==row['checksum_sha256'] and frame.episode_id==ix['episode'] and frame.scene_id==ix['scene']
    return frame,role, row['file_sha256']
from scripts.graduation.g1_formal_runtime import bind_scene
assert alloc['case']['scene_id']==ix['scene']
with bind_scene(alloc['case']['scene_id']):
    class HistoricalClock:
        instant=None
        @classmethod
        def now(cls,tz):return cls.instant
    from cloud_edge_robot_arm.vision import tracking
    boot,br,_=get('registration-handoff')
    HistoricalClock.instant=datetime.fromisoformat(br['checked_at'])
    with patch.object(tracking,'datetime',HistoricalClock):
        tracker,evidence=bootstrap_collection_tracker(boot,alloc['geometry'])
    pre,pr,ph=get('APPROACH/PRE');ref,rr,rh=get('APPROACH/servo_reference');fb,fr,fh=get('APPROACH/feedback')
    events=read(inst/'local-clearance.json')['rows']
    def gate(row,phase):
        return next(e for e in events if e['frame_id']==row['frame_id'] and e['phase']==phase and e['skill']=='APPROACH')
    g=gate(pr,'PRE');gf=gate(fr,'FEEDBACK')
    assert len({pre.frame_id,ref.frame_id,fb.frame_id})==3 and pr['physics_step']==rr['physics_step']==fr['physics_step']==g['physics_step']==gf['physics_step']
    with patch.object(servo,'datetime',HistoricalClock), patch.object(tracking,'datetime',HistoricalClock):
        HistoricalClock.instant=datetime.fromisoformat(rr['checked_at'])
        provider=dynamic_vision.OpenCVServoFeedback(ref,tracker,evidence,skill='APPROACH',initial_target=Pose.model_validate(g['target_xyz']),marker_family_id=dynamic_vision.NativeGeometryRegistration(alloc["geometry"]).marker_family_id,verify_mujoco_calibration=True)
        HistoricalClock.instant=datetime.fromisoformat(fr['checked_at'])
        measured=provider.update(fb).model_dump()
    assert all(measured[k]==gf["target_xyz"][k] for k in "xyz")
    assert pr["acquired_for_this_role"] is False and rr["acquired_for_this_role"] and fr["acquired_for_this_role"]
    assert alloc["geometry"]==json.loads((r/"fit-a.json").read_bytes())["geometry"]
    print(json.dumps(dict(scope='historical training, development, replay clock',step=g['physics_step'],frames=[ph,rh,fh],ids=[pre.frame_id,ref.frame_id,fb.frame_id],recorded_gate=[g['status'],gf['status']],target=measured,recorded=gf['target_xyz'],delta=max(abs(measured[k]-gf['target_xyz'][k]) for k in 'xyz')),indent=2))
