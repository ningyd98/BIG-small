"""Measure full-scene visibility at preregistered crossbar pixels."""
import hashlib
import json
import runpy
import sys
from pathlib import Path

import mujoco
import numpy as np
from OpenGL import GL

here = Path(__file__).resolve().parent
plan = json.loads((here/'plan.json').read_bytes())
for path, digest in plan['inputs'].items():
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==digest, path
previous = Path(plan['isolation'])
env = runpy.run_path(str(previous/'isolate.py'))
out = Path(plan['output'])
cpu = env['read'](out/'cpu-seal.json')
assert cpu['steps']==2216
poses = env['pinned'](out/'poses.json',cpu['poses.json'])
scan = {r['step']:r for r in env['read'](Path(plan['scan']))['rows']}
expected = sorted({1776} | {k for k,r in scan.items() if r['early_pixels']})
assert [s['step'] for s in poses]==expected and len(expected)==9
old = env['read'](previous/'result.public.json')
cal = Path(env['allocation']['calibration_directory'])
table = env['pinned'](cal/'manifest.json',env['allocation']['calibration_sha256'])['maps']['table']
assert env['sha'](cal/table['depth_file'])==table['depth_sha256']
empty = np.load(cal/table['depth_file'])


def project():
    with env['device'](Path('experiments/results/g1-visibility-pose-repair-20261124')):
        folder = out/'optical'
        folder.mkdir()
        files = {}
        model = mujoco.MjModel.from_xml_path(str(env['asset']))
        bar = model.geom('g1_dual_id8_crossbar').id
        with mujoco.Renderer(model,width=320,height=240) as renderer:
            assert b'NVIDIA' in GL.glGetString(GL.GL_VENDOR) and renderer._mjr_context.offSamples==4
            for pose in poses:
                step = pose['step']
                data,_ = env['rays'].restore(model,pose,env['allocation']['geometry']['camera'])
                for mode in ('full','without_bar'):
                    renderer.disable_depth_rendering()
                    renderer.update_scene(data,camera='rgbd')
                    if mode=='without_bar':
                        geom, = [g for g in renderer.scene.geoms[:renderer.scene.ngeom]
                                 if g.objtype==mujoco.mjtObj.mjOBJ_GEOM and g.objid==bar]
                        geom.pos[2] -= 1000
                    rgb=renderer.render()
                    renderer.enable_depth_rendering()
                    depth=renderer.render()
                    path=folder/f'{step}-{mode}.npz'
                    np.savez(path,rgb=rgb,depth=depth)
                    files[path.name]=env['sha'](path)
                    if step in (1776,1784):
                        ref=env['out']/path.name
                        assert env['sha'](ref)==old['files'][ref.name]
                        with np.load(ref) as z:
                            assert np.array_equal(rgb,z['rgb']) and np.array_equal(depth,z['depth'])
        env['write'](folder/'seal.json',files)


def readback():
    folder=out/'optical'
    files=env['read'](folder/'seal.json')
    rows=[]
    for step in expected:
        r=scan[step]
        if step==1776:
            ref=env['out']/f'{step}-bar_only.npz'
            assert env['sha'](ref)==old['files'][ref.name]
            with np.load(ref) as z:
                x,y,isolated=187,120,float(z['depth'][120,187])
        else:
            (x,y,isolated),=r['early_pixels']
        values={}
        for mode in ('full','without_bar'):
            path=folder/f'{step}-{mode}.npz'
            assert files[path.name]==env['sha'](path)
            with np.load(path) as z:
                values[mode]=float(z['depth'][y,x])
        table_m=float(empty[y,x])
        rows.append(dict(step=step,pixel=[x,y],isolated_m=isolated,depth_m=values,
            isolated_reproduced=isolated==values['full'],removal_changes_depth=values['without_bar']!=values['full'],
            empty_m=table_m,nearer_than_table_by_over_8mm=values['full']<table_m-.008))
    print(json.dumps(dict(cpu=cpu,static_pairs=len(files),files=files,rows=rows),indent=2))


if __name__=='__main__':
    {'project':project,'read':readback}[sys.argv[1]]()
