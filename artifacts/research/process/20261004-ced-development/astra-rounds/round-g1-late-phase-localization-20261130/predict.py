"""Current-frame independent qualified poses, before opening any physical labels."""
import sys,json,gzip,hashlib
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'round-g1-continuous-payload-observation-20261125'))
def guard(event,args):
    if event=='open' and isinstance(args[0],str):
        n=args[0]
        if any(k in n for k in ('offline-physics','-score-','-prediction-','dense-fit-03','dense-check','dense-negative','/b03','/blind','/first.json','/second.json')):
            raise PermissionError(n)
sys.addaudithook(guard)
import cv2
from read_dense_payload import bind_fixture,SOURCE
from read_pose_coverage import native_marker
from cloud_edge_robot_arm.vision.observations import RGBDObservation
from scripts.graduation.g1_complete_cv_handoff_optics import rigid_pose
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
cv2.setNumThreads(1)
plan=read(here/'plan.json');addition=read(here/'authority-plan.json')
for n,h in addition['inputs'].items():
    if not n.endswith('/first.json'):assert sha(Path(n))==h
reg=read(here.parent/'round-g1-release-optical-separation-20261125/plan-addendum.json')
measure,detector=native_marker(SOURCE)
assert detector==reg['source_sha256']['sealed_runtime/g1_visibility_vision.py']
for n in ['g1_complete_cv_handoff_optics.py','g1_complete_cv_optical_identity.py']:
    assert sha(Path('scripts/graduation')/n)==reg['source_sha256'][n]
out={}
for name in plan['cases']:
    d=Path('experiments/results/g1-continuous-payload-observation-20261125/physical-03')/name
    rec=read(d/'sensor-receipt.json');ix=read(d/'rgbd-index.json')
    ident,geometry=bind_fixture(d,rec);rows=[]
    for x in ix['rows']:
        if x['skill'] not in plan['stages']:continue
        r=x['robot'];f=d/x['file'];assert sha(f)==x['file_sha256']
        im=RGBDObservation.model_validate_json(gzip.decompress(f.read_bytes()))
        marker=measure(im,geometry)
        assert ident.matches(im,marker,geometry,r['physics_step']) and im.checksum_sha256==r['checksum_sha256'] and im.sim_time_s==r['sim_time_s']==r['camera_encoder_sim_time_s']
        pose=rigid_pose(im,marker,geometry,identity=ident,physics_step=r['physics_step'])
        rows.append(dict(frame_id=im.frame_id,checksum_sha256=im.checksum_sha256,step=r['physics_step'],stage=x['skill'],phase=x['phase'],pose=pose))
    out[name]=rows
print(json.dumps(out,allow_nan=False,separators=(',',':')))
