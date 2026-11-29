"""Compare color-pass depth and native depth at nine registered poses."""
import hashlib
import json
import os
import runpy
import signal
import sys
from pathlib import Path
from unittest.mock import patch

import mujoco
import numpy as np
from mujoco import renderer as impl
from OpenGL import GL

here = Path(__file__).resolve().parent
plan = json.loads((here/'plan.json').read_bytes())
for path,digest in plan['inputs'].items():
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==digest
prev=Path(plan['previous'])
prior=runpy.run_path(str(prev/'optics.py'))
env=prior['env']
out=Path(plan['out'])
old=env['read'](prev/'result.public.json')


def project():
    with env['device'](Path('experiments/results/g1-visibility-pose-repair-20261124')):
        out.mkdir()
        files={}
        model=mujoco.MjModel.from_xml_path(str(env['asset']))
        (out/'geom-id').write_text(str(model.geom('g1_dual_id8_crossbar').id))
        with mujoco.Renderer(model,width=320,height=240) as renderer:
            assert b'NVIDIA' in GL.glGetString(GL.GL_VENDOR) and renderer._mjr_context.offSamples==4
            os.kill(os.getpid(),signal.SIGUSR1)
            for pose in prior['poses']:
                k=pose['step']
                data,_=env['rays'].restore(model,pose,env['allocation']['geometry']['camera'])
                renderer.update_scene(data,camera='rgbd')
                images={}
                states=[]
                original=impl._render.mjr_readPixels
                def capture(rgb,depth,rect,ctx):
                    raw=np.empty((240,320),np.float32) if depth is None else depth
                    original(rgb,raw,rect,ctx)
                    images['color_z' if depth is None else 'metric_z']=raw[::-1].copy()
                with patch.object(impl._render,'mjr_readPixels',capture):
                    renderer.disable_depth_rendering()
                    states.append(int(GL.glIsEnabled(GL.GL_POLYGON_OFFSET_FILL)))
                    rgb=renderer.render()
                    states.append(int(GL.glIsEnabled(GL.GL_POLYGON_OFFSET_FILL)))
                    renderer.enable_depth_rendering()
                    depth=renderer.render()
                    states.append(int(GL.glIsEnabled(GL.GL_POLYGON_OFFSET_FILL)))
                ref=prior['out']/'optical'/f'{k}-full.npz'
                assert env['sha'](ref)==old['files'][ref.name]
                with np.load(ref) as z:
                    assert np.array_equal(rgb,z['rgb']) and np.array_equal(depth,z['depth'])
                file=out/f'{k}.npz'
                np.savez_compressed(file,metric=depth,states=states,
                    near_far=model.stat.extent*np.array([model.vis.map.znear,model.vis.map.zfar]),**images)
                files[file.name]=env['sha'](file)
        env['write'](out/'seal.json',files)


def summarize_trace(record):
    # The captured entry stream includes multiple geoms despite the debugger condition.
    counts = {}
    for event in record['bar']:
        key = f"mode_{event['mode']}_offset_{int(event['in_offset_region'])}"
        counts[key] = counts.get(key,0)+1
    return dict(enable=record['enable'], set=record['set'], disable=record['disable'],
                observed_geom_calls=counts)


def readback():
    trace=env['read'](out/'draw-trace.json')
    assert len(trace)==18
    registry=env['read'](out/'seal.json')
    rows=[]
    for i,r in enumerate(old['rows']):
        k=r['step']
        file=out/f'{k}.npz'
        assert env['sha'](file)==registry[file.name]
        with np.load(file) as z:
            near,far=z['near_far'].astype(np.float32)
            c=(far+near)/(far-near)*np.float32(.5)-np.float32(.5)
            d=(np.float32(2)*far*near)/(far-near)*np.float32(.5)
            def meters(raw):
                return (float(d)/(raw.astype(float)+float(c))).astype(np.float32)
            assert np.array_equal(meters(z['metric_z']),z['metric'])
            x,y=r['pixel']
            color=meters(z['color_z'])
            rows.append(dict(step=k,pixel=[x,y],color_m=float(color[y,x]),depth_m=float(z['metric'][y,x]),
                different_pixels=int(np.count_nonzero(color!=z['metric'])),boundary_offset=z['states'].tolist(),
                color_draw=summarize_trace(trace[2*i]),depth_draw=summarize_trace(trace[2*i+1])))
    print(json.dumps(dict(seal_sha256=env['sha'](out/'seal.json'),trace_sha256=env['sha'](out/'draw-trace.json'),rows=rows),indent=2))


if __name__=='__main__':
    {'project':project,'read':readback}[sys.argv[1]]()
