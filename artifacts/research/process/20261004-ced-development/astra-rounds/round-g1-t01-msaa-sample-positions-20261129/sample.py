"""Query actual framebuffer sample offsets and evaluate original t01 camera rays."""
import fcntl
import hashlib
import json
import sys
from pathlib import Path

import mujoco
import numpy as np

here=Path(__file__).resolve().parent
plan=json.loads((here/'plan.json').read_bytes())
for name,h in plan['input_sha256'].items():
    assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==h,name
old=next(Path(f).parent for f in plan['input_sha256'] if f.endswith('/first_stop_readback.py'))
sys.path.insert(0,str(old))
import first_stop_readback as source
allocation,seal,empty,sources=source.bound_sources()
asset=source.ROOT/allocation['case']['asset_path']
assert source.sha(asset)==allocation['asset_sha256']
model=mujoco.MjModel.from_xml_path(str(asset))
camera=allocation['geometry']['camera']
offset_file=here/'sample-layout.public.json'
if sys.argv[1]=='layout':
    from OpenGL import GL
    with Path('experiments/results/g1-visibility-pose-repair-20261124/egl.lock').open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        with mujoco.Renderer(model,height=240,width=320) as renderer:
            mujoco.mjr_setBuffer(mujoco.mjtFramebuffer.mjFB_OFFSCREEN,renderer._mjr_context)
            gpu=GL.glGetString(GL.GL_RENDERER).decode()
            samples=int(GL.glGetIntegerv(GL.GL_SAMPLES))
            assert 'RTX 4070 Ti SUPER' in gpu and samples==model.vis.quality.offsamples==4
            positions=[GL.glGetMultisamplefv(GL.GL_SAMPLE_POSITION,i).tolist() for i in range(samples)]
            assert len(set(map(tuple,positions)))==4 and np.all((np.array(positions)>=0)&(np.array(positions)<1))
            with offset_file.open('x') as f:
                json.dump(dict(renderer=gpu,driver=GL.glGetString(GL.GL_VERSION).decode(),
                    samples=samples,positions_bottom_left=positions,asset_sha256=source.sha(asset)),f,indent=2)
                f.write('\n')
elif sys.argv[1]=='read':
    layout=json.loads(offset_file.read_bytes())
    assert layout['asset_sha256']==source.sha(asset) and layout['samples']==4
    helper=source.original_rays()
    truth=source.pinned(source.RAW/'offline-truth.json',seal['truth_sha256'])['samples']
    rows=[]
    for tick,(row,frame,_) in sources.items():
        assert frame.sim_time_s==truth[tick]['sim_time_s'] and frame.episode_id==truth[tick]['episode_id']
        data,optical=helper.restore(model,dict(robot=row['robot'],physical=truth[tick],time_s=frame.sim_time_s),camera)
        assert np.linalg.norm(data.site('tcp').xpos-row['robot']['tcp_position_m'])<=1e-9
        def hit(x,y):
            ray=helper.original_ray((x,y),optical,camera)
            return helper.first_return(model,data,optical[:3,3].copy(),ray,mujoco.MjvOption().geomgroup.copy())
        for u,v in [(173,130),(172,130),(174,130),(173,129),(173,131)]:
            hits=[hit(u+x-.5,v+.5-y) for x,y in layout['positions_bottom_left']]
            z=[h['axial_m'] for h in hits]; harmonic=len(z)/sum(1/a for a in z)
            observed=float(source.axial(frame)[v,u])
            rows.append(dict(tick=tick,frame=frame.frame_id,uv=[u,v],first_geom=[h['geom'] for h in hits],
                sample_depth_m=z,harmonic_m=harmonic,arithmetic_m=float(np.mean(z)),
                center_m=hit(u,v)['axial_m'],observed_m=observed,residual_m=observed-harmonic,
                within_band=abs(observed-harmonic)<=.004))
    print(json.dumps(dict(layout_sha256=source.sha(offset_file),rows=rows),indent=2,allow_nan=False))
else:
    raise ValueError('unknown mode')
