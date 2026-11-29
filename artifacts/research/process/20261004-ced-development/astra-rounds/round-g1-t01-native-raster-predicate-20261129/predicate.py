"""Measure both signed margins of the frozen robot-depth association."""
import fcntl
import hashlib
import json
import sys
from pathlib import Path
import numpy as np

here=Path(__file__).resolve().parent
plan=json.loads((here/'plan.json').read_bytes())
for f,h in plan['input_sha256'].items():
    assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h,f
old=next(Path(f).parent for f in plan['input_sha256'] if f.endswith('/first_stop_readback.py'))
runtime=Path(json.loads((old/'plan.json').read_bytes())['runtime']).resolve()
sys.path[:0]=[str(old),str(runtime),str(runtime/'src')]
import first_stop_readback as history
from scripts.graduation import g1_complete_cv_clearance as native

history.verify_inputs(False)
allocation,seal,empty,sources=history.bound_sources()
asset=runtime/allocation['case']['asset_path']
assert history.sha(asset)==allocation['asset_sha256'] and native.BAND==.004
out=Path(plan['private_output'])
if sys.argv[1]=='project':
    from OpenGL import GL
    with Path('experiments/results/g1-visibility-pose-repair-20261124/egl.lock').open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        out.mkdir(exist_ok=False)
        ref=native.RobotDepthReference(asset,320,240)
        try:
            gpu=GL.glGetString(GL.GL_RENDERER).decode()
            assert 'RTX 4070 Ti SUPER' in gpu
            entries={}
            for step,(row,frame,_) in sources.items():
                m=row['robot']
                assert m['camera_encoder_sim_time_s']==frame.sim_time_s and m['physics_step']==step
                arr=ref.project(m['camera_joint_positions_rad'],m['camera_finger_positions_m'])
                assert arr.shape==(240,320) and arr.dtype==np.float32 and np.isfinite(arr).all()
                path=out/f'{step}.npy'
                np.save(path,arr,allow_pickle=False)
                entries[str(step)]=dict(sha256=history.sha(path),frame=frame.frame_id,
                    checksum=frame.checksum_sha256,sim_time_s=frame.sim_time_s)
            (out/'seal.json').write_text(json.dumps(dict(entries=entries,gpu=gpu,asset=history.sha(asset),
                driver=history.sha(Path(__file__))),indent=2)+'\n')
        finally:
            ref.close()
elif sys.argv[1]=='read':
    manifest=json.loads((out/'seal.json').read_bytes())
    assert manifest['driver']==history.sha(Path(__file__)) and manifest['asset']==history.sha(asset)
    rows=[]
    for step,(row,frame,_) in sources.items():
        path=out/f'{step}.npy'
        assert manifest['entries'][str(step)]==dict(sha256=history.sha(path),frame=frame.frame_id,
            checksum=frame.checksum_sha256,sim_time_s=frame.sim_time_s)
        pred=np.load(path,allow_pickle=False)
        current=history.axial(frame)
        passing=native.robot_raster_matches(current,pred,empty,native.BAND)
        near,_=native.depth_changes(current,empty,native.BAND)
        valid=(pred>0)&(pred<10)
        nearer=(empty==0)|(pred<empty-2*native.BAND)
        agrees=abs(current-pred)<=native.BAND
        assert np.array_equal(passing,valid&nearer&agrees)
        for x,y in [(173,130),(172,130),(174,130),(173,129),(173,131)]:
            e,p,c=map(float,(empty[y,x],pred[y,x],current[y,x]))
            rows.append(dict(step=step,frame=frame.frame_id,uv=[x,y],historical_gate=row['status'],
                near=bool(near[y,x]),reference_m=p,empty_m=e,observed_m=c,
                reference_foreground_margin_mm=1000*(e-p-.008),
                agreement_margin_mm=1000*(.004-abs(c-p)),passes=bool(passing[y,x])))
    print(json.dumps(dict(seal_sha256=history.sha(out/'seal.json'),rows=rows),indent=2))
else:
    raise ValueError('unknown mode')
