"""Compare the color-pass depth on a full lift and anchored optical controls."""
import hashlib
import json
import runpy
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

import mujoco
import numpy as np
from OpenGL import GL
from mujoco import renderer as impl

here=Path(__file__).resolve().parent
plan=json.loads((here/'plan.json').read_bytes())
for path,digest in plan['inputs'].items():
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==digest
scan=runpy.run_path(str(Path(plan['scan'])/'scan.py'))
visible=runpy.run_path(str(Path(plan['visible'])/'optics.py'))
env=scan['env']
out=Path(plan['out'])
camera=scan['camera']
optical=scan['optical']
bounds=visible['scan']
pose,=[p for p in visible['poses'] if p['step']==1784]
fx,fy,cx,cy=camera['intrinsics']
u,v=138,146
uv=np.array([u-.125,v+.375])
direction=optical[:3,:3]@[(uv[0]-cx)/fx,(uv[1]-cy)/fy,1.]
eye=optical[:3,3]
top=eye+(.05-eye[2])/direction[2]*direction
projected=env['rays'].project(top.reshape(1,3),optical,camera)[0]
assert np.allclose(projected[:2],uv,atol=1e-10,rtol=0)


def color_depth(renderer,model):
    original=impl._render.mjr_readPixels
    z=np.empty((240,320),np.float32)
    def capture(rgb,depth,rect,ctx):
        assert depth is None
        original(rgb,z,rect,ctx)
    renderer.disable_depth_rendering()
    with patch.object(impl._render,'mjr_readPixels',capture):
        rgb=renderer.render()
    near,far=(model.stat.extent*np.array([model.vis.map.znear,model.vis.map.zfar])).astype(np.float32)
    c=(far+near)/(far-near)*np.float32(.5)-np.float32(.5)
    d=np.float32(2)*far*near/(far-near)*np.float32(.5)
    return rgb,z[::-1].copy(),(float(d)/(z[::-1].astype(float)+float(c))).astype(np.float32)


def control_model(width):
    if width==0:
        return mujoco.MjModel.from_xml_path(str(env['asset']))
    root=ET.parse(env['asset']).getroot()
    body=ET.SubElement(root.find('worldbody'),'body',name='probe_support')
    ET.SubElement(body,'geom',name='probe',type='box',size=f'{width/2} {width/2} 0.025',
                  pos=f'{top[0]} {top[1]} 0.025',rgba='0.4 0.4 0.4 1')
    return mujoco.MjModel.from_xml_string(ET.tostring(root,encoding='unicode'))


def project():
    with env['device'](Path('experiments/results/g1-visibility-pose-repair-20261124')):
        out.mkdir()
        files={}
        for label,width in [('absent',0),('wide',.020),('thin',.0005)]:
            model=control_model(width)
            data,_=env['rays'].restore(model,pose,camera)
            if width:
                assert abs(data.geom('probe').xpos[2]-model.geom('probe').size[2])<1e-12
                assert abs(data.geom('table').xpos[2]+model.geom('table').size[2])<1e-12
            with mujoco.Renderer(model,width=320,height=240) as renderer:
                assert b'NVIDIA' in GL.glGetString(GL.GL_VENDOR) and renderer._mjr_context.offSamples==4
                renderer.update_scene(data,camera='rgbd')
                rgb,z,color=color_depth(renderer,model)
                renderer.enable_depth_rendering()
                direct=renderer.render()
                if not width:
                    p=env['read'](Path(plan['passes'])/'plan.json')
                    prior=env['read'](Path(plan['passes'])/'result.public.json')
                    seal=env['pinned'](Path(p['out'])/'seal.json',prior['seal_sha256'])
                    file=Path(p['out'])/'1784.npz'
                    assert env['sha'](file)==seal[file.name]
                    with np.load(file) as archive:
                        assert np.array_equal(z,archive['color_z']) and np.array_equal(direct,archive['metric'])
                    file=visible['out']/'optical'/'1784-full.npz'
                    assert env['sha'](file)==env['read'](Path(plan['visible'])/'result.public.json')['files'][file.name]
                    with np.load(file) as archive:
                        assert np.array_equal(rgb,archive['rgb'])
                file=out/f'{label}.npz'
                np.savez_compressed(file,color=color,direct=direct,rgb=rgb)
                files[file.name]=env['sha'](file)
        model=control_model(0)
        data=mujoco.MjData(model)
        free=model.joint('object_free').qposadr[0]
        bar=model.geom('g1_dual_id8_crossbar').id
        with mujoco.Renderer(model,width=320,height=240) as renderer:
            assert renderer._mjr_context.offSamples==4
            for k in scan['steps']:
                row=scan['track'][k-1632]
                assert row['step']==k
                data.qpos[free:free+3]=row['center']
                mujoco.mju_mat2Quat(data.qpos[free+3:free+7],np.array(row['rotation']).ravel())
                mujoco.mj_forward(model,data)
                renderer.update_scene(data,camera='rgbd')
                for geom in renderer.scene.geoms[:renderer.scene.ngeom]:
                    if geom.objtype!=mujoco.mjtObj.mjOBJ_GEOM or geom.objid!=bar:
                        geom.pos[2]-=1000
                _,_,color=color_depth(renderer,model)
                file=out/f'{k}.npz'
                np.savez_compressed(file,color=color)
                files[file.name]=env['sha'](file)
        env['write'](out/'seal.json',files)


def readback():
    files=env['read'](out/'seal.json')
    assert len(files)==184
    for file,digest in files.items():
        assert env['sha'](out/file)==digest
    rows=[]
    for k in scan['steps']:
        r=bounds[k]
        old=scan['out']/r['file']
        assert env['sha'](old)==r['sha256']
        native=np.load(old)
        with np.load(out/f'{k}.npz') as z:
            color=z['color']
        assert np.all(np.isfinite(color)&(color>0))
        fg=color<10
        assert fg.any()
        violations=np.argwhere(fg&((color<r['near']-.008)|(color>r['far']+.008)))
        rows.append(dict(step=k,foreground=int(fg.sum()),lost=int(np.count_nonzero((native<10)&~fg)),
            gained=int(np.count_nonzero((native>=10)&fg)),min_m=float(color[fg].min()),max_m=float(color[fg].max()),
            near_bound_m=r['near'],far_bound_m=r['far'],violations=[[int(x),int(y),float(color[y,x])] for y,x in violations]))
    controls=[]
    with np.load(out/'absent.npz') as blank:
        for label in ('wide','thin'):
            with np.load(out/f'{label}.npz') as probe:
                for key in ('color','direct'):
                    before=blank[key]
                    after=probe[key]
                    nearer=before.astype(float)-after>.008
                    controls.append(dict(probe=label,source=key,absent_m=float(before[v,u]),present_m=float(after[v,u]),
                        nearer_pixels=int(nearer.sum()),detected=bool(nearer[v,u] and abs(after[v,u]-projected[2])<=.004)))
    print(json.dumps(dict(seal_sha256=env['sha'](out/'seal.json'),top_xyz_m=top.tolist(),projected_uvz=projected.tolist(),
                    controls=controls,rows=rows),indent=2))


if __name__=='__main__':
    {'project':project,'read':readback}[sys.argv[1]]()
