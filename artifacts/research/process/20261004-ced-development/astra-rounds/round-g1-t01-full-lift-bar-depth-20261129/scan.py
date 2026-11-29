"""Measure isolated crossbar returns against its nearest camera-space corner."""
import hashlib
import itertools
import json
import runpy
import sys
from pathlib import Path

import mujoco
import numpy as np
from OpenGL import GL

here = Path(__file__).resolve().parent
plan = json.loads((here / 'plan.json').read_bytes())
for path, expected in plan['inputs'].items():
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == expected
previous = Path(plan['previous'])
env = runpy.run_path(str(previous / 'isolate.py'))
track = env['read'](Path(plan['track']))['rows']
out = Path(plan['out'])
steps = list(range(1632,3073,8))
archive = env['read'](previous / 'result.public.json')
camera = env['allocation']['geometry']['camera']
optical = np.array(camera['camera_to_world']).reshape(4,4)
signs = np.array(list(itertools.product((-1,1), repeat=3)))


def project():
    with env['device'](Path('experiments/results/g1-visibility-pose-repair-20261124')):
        out.mkdir()
        model = mujoco.MjModel.from_xml_path(str(env['asset']))
        data = mujoco.MjData(model)
        bar = model.geom('g1_dual_id8_crossbar')
        assert bar.bodyid[0] == model.geom('object_geom').bodyid[0]
        free = model.joint('object_free').qposadr[0]
        records = {}
        with mujoco.Renderer(model,width=320,height=240) as renderer:
            assert b'NVIDIA' in GL.glGetString(GL.GL_VENDOR) and renderer._mjr_context.offSamples == 4
            renderer.enable_depth_rendering()
            for step in [1776,1784]+[k for k in steps if k not in (1776,1784)]:
                row = track[step-1632]
                assert row['step']==step
                data.qpos[free:free+3] = row['center']
                mujoco.mju_mat2Quat(data.qpos[free+3:free+7],np.array(row['rotation']).ravel())
                mujoco.mj_forward(model,data)
                renderer.update_scene(data,camera='rgbd')
                geoms = renderer.scene.geoms[:renderer.scene.ngeom]
                kept = 0
                for geom in geoms:
                    if geom.objtype == mujoco.mjtObj.mjOBJ_GEOM and geom.objid == bar.id:
                        kept += 1
                    else:
                        geom.pos[2] -= 1000
                assert kept == 1
                depth = renderer.render()
                name = f'{step}.npy'
                np.save(out/name,depth)
                if step in (1776,1784):
                    path = env['out']/f'{step}-bar_only.npz'
                    assert env['sha'](path)==archive['files'][path.name]
                    with np.load(path) as old:
                        assert np.array_equal(depth,old['depth'])
                pose = data.geom(bar.id)
                corners = (signs*bar.size) @ pose.xmat.reshape(3,3).T + pose.xpos
                z = (corners-optical[:3,3]) @ optical[:3,2]
                records[str(step)] = dict(file=name,sha256=env['sha'](out/name),near=float(z.min()),far=float(z.max()))
        env['write'](out/'seal.json',records)


def readback():
    records = env['read'](out/'seal.json')
    assert sorted(map(int,records))==steps
    rows = []
    for step in steps:
        r = records[str(step)]
        path = out/r['file']
        assert env['sha'](path)==r['sha256']
        depth = np.load(path)
        assert depth.shape==(240,320) and np.isfinite(depth).all() and (depth>0).all()
        error = r['near']-depth.astype(float)
        corners = np.argwhere(error>.008)
        rows.append(dict(step=step,**r,min_depth_m=float(depth.min()),max_shortfall_m=float(error.max()),
                         early_pixels=[[int(x),int(y),float(depth[y,x])] for y,x in corners],
                         severe_count=int(np.count_nonzero(error>.2))))
    print(json.dumps(dict(seal_sha256=env['sha'](out/'seal.json'),rows=rows),indent=2))


if __name__=='__main__':
    {'project':project,'read':readback}[sys.argv[1]]()
