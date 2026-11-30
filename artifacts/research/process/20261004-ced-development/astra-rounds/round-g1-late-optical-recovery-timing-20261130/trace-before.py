"""Current-frame independent qualified poses, before opening any physical labels."""
import sys,json,gzip,hashlib
from pathlib import Path
local=Path(__file__).resolve().parent
here=local.parent/"round-g1-late-phase-localization-20261130"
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
import numpy as np
from scripts.graduation import g1_complete_cv_handoff_optics as optics
for n,h in read(local/'plan.json')['inputs'].items():assert sha(Path(n))==h
frozen=read(here/'strict-1.json')
def traced(im,marker,geometry,ident,step):
    values=dict(sides={})
    def record(f,event,value):
        loc=f.f_locals
        if f.f_code==optics._opposite_edges.__code__:
            if event=='line' and f.f_lineno in [141,147,169]:
                side=values['sides'].setdefault(int(loc['side']),{})
                if f.f_lineno==141:side['depth_matching_columns']=int((loc['match'].sum(axis=1)>0).sum())
                if f.f_lineno==147:side['unique_joint_columns']=int(loc['usable'].sum())
                if f.f_lineno==169:side['strip_ink_columns']=int(loc['view'].sum())
            if event=='return':
                values['opposite_return_line']=f.f_lineno
                values['edge_counts']=list(loc.get('edge_counts',[]))
                pts=np.asarray(loc.get('metric',[]))
                ink=pts[pts[:,3]>0] if len(pts) else []
                values['ink_samples']=len(ink)
                values['ink_span_mm']=float(1000*np.ptp(ink[:,0])) if len(ink)>0 else None
                if 'slope' in loc:
                    values.update(slope=float(loc['slope']),offset_mm=float(1000*loc['y0']),residual_mm=float(1000*abs(loc['y']-(loc['slope']*loc['t']+loc['y0'])).max()))
        elif event=='return':
            values[f.f_code.co_name+'_line']=f.f_lineno
            if f.f_code==optics.measured_pose.__code__:values['proposal_method']=value['method'] if value else None
        return record
    codes={optics.rigid_pose.__code__,optics.measured_pose.__code__,optics._opposite_edges.__code__}
    def trace(f,event,arg):return record if f.f_code in codes else None
    sys.settrace(trace)
    try:pose=rigid_pose(im,marker,geometry,identity=ident,physics_step=step)
    finally:sys.settrace(None)
    return pose,values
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
        pose,observed=traced(im,marker,geometry,ident,r['physics_step'])
        reference=frozen[name][len(rows)]
        assert reference['frame_id']==im.frame_id and reference['checksum_sha256']==im.checksum_sha256 and reference['pose']==pose
        rows.append(dict(index=len(rows),frame_id=im.frame_id,step=r['physics_step'],sim_time_s=im.sim_time_s,stage=x['skill'],phase=x['phase'],observed_ids=marker['observed_ids'],usable_ids=marker['usable_ids'],certificate=pose['method'] if pose else None,**observed))
    out[name]=rows
print(json.dumps(out,allow_nan=False,separators=(',',':')))
