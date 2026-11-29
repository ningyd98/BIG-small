"""Measure the depth written by the registered target region in three calibration views."""
import hashlib
import json
from pathlib import Path

import mujoco
import numpy as np
from OpenGL import GL
from scripts.graduation.g1_complete_cv_calibrate import fixture
from scripts.graduation.g1_visibility_trials import device
from cloud_edge_robot_arm.simulation.mujoco.camera import read_color_depth

here=Path(__file__).resolve().parent
plan=json.loads((here/'plan.json').read_bytes())
out=Path(plan['out'])
asset,=[Path(f) for f in plan['inputs'] if f.endswith('.xml')]
assert hashlib.sha256(asset.read_bytes()).hexdigest()==plan['inputs'][str(asset)]
with device(Path('experiments/results/g1-visibility-pose-repair-20261124')):
    out.mkdir()
    records={}
    for label,y in [('table',0.),('panel-primary',0.),('panel-start',-.47)]:
        m=mujoco.MjModel.from_xml_string(fixture(asset,panel=label!='table'))
        d=mujoco.MjData(m)
        m.cam_pos[m.camera('rgbd').id,1]=y
        m.body_pos[m.body('panda_link0').id,0]-=3.
        d.qpos[m.joint('object_free').qposadr[0]]+=3.
        mujoco.mj_forward(m,d)
        region=m.geom('target_region_geom')
        assert region.rgba[-1]==np.float32(.4)
        with mujoco.Renderer(m,width=320,height=240) as renderer:
            assert b'NVIDIA' in GL.glGetString(GL.GL_VENDOR) and renderer._mjr_context.offSamples==4
            images={}
            for mode,alpha in [('native',.4),('hidden',0.),('opaque',1.)]:
                region.rgba[-1]=alpha
                renderer.update_scene(d,camera='rgbd')
                images[mode+'_rgb']=renderer.render()
                images[mode]=read_color_depth(mujoco,m,renderer)
            file=out/f'{label}.npz'
            np.savez_compressed(file,**images)
            records[label]=dict(file=file.name,sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
                hidden_depth_changes=int(np.count_nonzero(images['hidden']!=images['native'])),
                hidden_rgb_changes=int(np.any(images['hidden_rgb']!=images['native_rgb'],axis=2).sum()),
                opaque_depth_changes=int(np.count_nonzero(images['opaque']!=images['native'])),
                pixel={k:float(images[k][72,146]) for k in ('native','hidden','opaque')})
    (out/'witness.json').write_text(json.dumps(records,indent=2)+'\n')
    print(json.dumps(records))
