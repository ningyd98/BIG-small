"""Static evaluation of one surface-preserving crossbar tessellation."""
import hashlib
import json
import runpy
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import mujoco
import numpy as np
from OpenGL import GL

here = Path(__file__).resolve().parent
plan = json.loads((here/'plan.json').read_bytes())
for path, digest in plan['inputs'].items():
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==digest
prev = Path(plan['previous'])
prior = runpy.run_path(str(prev/'optics.py'))
env = prior['env']
out = Path(plan['out'])
poses = {p['step']:p for p in prior['poses']}
scan = prior['scan']
track = env['read'](Path(prior['plan']['track']))['rows']
bar_name = 'g1_dual_id8_crossbar'
steps = sorted(scan)


def surface(half):
    vertices = {}
    faces = []
    normals = []
    for axis in range(3):
        u,v = (axis+1)%3,(axis+2)%3
        for side in (-1,1):
            normal = np.eye(3,dtype=int)[axis]*side
            normals.append(normal)
            nu,nv = np.ceil(2*half[[u,v]]/.003).astype(int)
            def index(i,j):
                xyz = np.zeros(3)
                xyz[axis] = side*half[axis]
                xyz[u] = (2*i/nu-1)*half[u]
                xyz[v] = (2*j/nv-1)*half[v]
                point = tuple(np.round(xyz,12))
                return vertices.setdefault(point,len(vertices)+1)
            for i in range(nu):
                for j in range(nv):
                    a,b,c,d = index(i,j),index(i+1,j),index(i+1,j+1),index(i,j+1)
                    for tri in ((a,b,c),(a,c,d)):
                        faces.append((tri if side==1 else tri[::-1],len(normals)))
    lines = ['v '+' '.join(map(str,p)) for p in vertices]
    lines += ['vn '+' '.join(map(str,n)) for n in normals]
    lines += ['f '+' '.join(f'{v}//{n}' for v in tri) for tri,n in faces]
    return ('\n'.join(lines)+'\n').encode(),np.array(list(vertices)),len(faces)


def project():
    original = mujoco.MjModel.from_xml_path(str(env['asset']))
    obj, vertices, triangles = surface(original.geom(bar_name).size)
    xml = ET.parse(env['asset']).getroot()
    asset = ET.SubElement(xml,'asset')
    ET.SubElement(asset,'mesh',name='pilot',file='pilot.obj')
    model = mujoco.MjModel.from_xml_string(ET.tostring(xml,encoding='unicode'),assets={'pilot.obj':obj})
    for field in ('body_mass','body_inertia','body_ipos','body_iquat','geom_type','geom_size','geom_pos','geom_quat','geom_rgba','geom_contype','geom_conaffinity','cam_pos','cam_quat','cam_fovy'):
        assert np.array_equal(getattr(original,field),getattr(model,field)),field
    mid = model.mesh('pilot').id
    rotation = np.empty(9)
    mujoco.mju_quat2Mat(rotation,model.mesh_quat[mid])
    rotation = rotation.reshape(3,3)
    coords = model.mesh_vert @ rotation.T + model.mesh_pos[mid]
    assert len(coords)==len(vertices) and model.mesh_facenum[mid]==triangles
    assert max(np.min(np.linalg.norm(coords-v,axis=1)) for v in vertices)<1e-8
    data = mujoco.MjData(model)
    bar = model.geom(bar_name)
    free = model.joint('object_free').qposadr[0]
    with env['device'](Path('experiments/results/g1-visibility-pose-repair-20261124')):
        out.mkdir()
        (out/'pilot.obj').write_bytes(obj)
        files={'pilot.obj':env['sha'](out/'pilot.obj')}
        with mujoco.Renderer(model,width=320,height=240) as renderer:
            assert b'NVIDIA' in GL.glGetString(GL.GL_VENDOR) and renderer._mjr_context.offSamples==4
            for k in [1776,1784]+[x for x in steps if x not in (1776,1784)]:
                if k in poses:
                    data,_=env['rays'].restore(model,poses[k],env['allocation']['geometry']['camera'])
                else:
                    row=track[k-1632]
                    assert row['step']==k
                    data.qpos[free:free+3]=row['center']
                    mujoco.mju_mat2Quat(data.qpos[free+3:free+7],np.array(row['rotation']).ravel())
                    mujoco.mj_forward(model,data)
                modes=(['control'] if k in (1776,1784) else [])+(['full'] if k in poses else [])+['isolated']
                for mode in modes:
                    renderer.disable_depth_rendering()
                    renderer.update_scene(data,camera='rgbd')
                    for g in renderer.scene.geoms[:renderer.scene.ngeom]:
                        if g.objtype==mujoco.mjtObj.mjOBJ_GEOM and g.objid==bar.id:
                            if mode!='control':
                                r=g.mat.copy().reshape(3,3)
                                g.pos[:]+=r@model.mesh_pos[mid]
                                g.mat[:]=(r@rotation).reshape(g.mat.shape)
                                g.type=mujoco.mjtGeom.mjGEOM_MESH
                                g.dataid=2*mid
                        elif mode=='isolated':
                            g.pos[2]-=1000
                    images={}
                    if mode!='isolated':
                        images['rgb']=renderer.render()
                    renderer.enable_depth_rendering()
                    images['depth']=renderer.render()
                    path=out/f'{k}-{mode}.npz'
                    np.savez_compressed(path,**images)
                    files[path.name]=env['sha'](path)
                    if mode=='control':
                        old=prior['out']/'optical'/f'{k}-full.npz'
                        assert env['sha'](old)==env['read'](prev/'result.public.json')['files'][old.name]
                        with np.load(old) as z:
                            assert all(np.array_equal(images[key],z[key]) for key in images)
        env['write'](out/'seal.json',dict(files=files,vertices=len(vertices),triangles=triangles))


def readback():
    seal=env['read'](out/'seal.json')
    for name,digest in seal['files'].items():
        assert env['sha'](out/name)==digest
    original_dir=Path('experiments/results/g1-t01-full-lift-bar-depth-20261129')
    rows=[]
    for k in steps:
        r=scan[k]
        old=original_dir/r['file']
        assert env['sha'](old)==r['sha256']
        native=np.load(old)
        with np.load(out/f'{k}-isolated.npz') as z:
            depth=z['depth']
            early=np.argwhere(depth.astype(float)<r['near']-.008)
            row=dict(step=k,premature=[[int(x),int(y),float(depth[y,x])] for y,x in early],
                nearest_m=float(depth.min()),near_bound_m=r['near'],original_count=len(r['early_pixels']),
                silhouette_changes=int(np.count_nonzero((native<10)!=(depth<10))))
        if k in poses:
            x,y=(r['early_pixels'][0][:2] if r['early_pixels'] else (187,120))
            old=prior['out']/'optical'/f'{k}-full.npz'
            assert env['sha'](old)==env['read'](prev/'result.public.json')['files'][old.name]
            with np.load(old) as before,np.load(out/f'{k}-full.npz') as after:
                row.update(pixel=[x,y],original_m=float(before['depth'][y,x]),candidate_m=float(after['depth'][y,x]),
                           changed_rgb=int(np.count_nonzero(np.any(before['rgb']!=after['rgb'],axis=2))),
                           changed_depth=int(np.count_nonzero(before['depth']!=after['depth'])))
        rows.append(row)
    print(json.dumps(dict(seal_sha256=env['sha'](out/'seal.json'),vertices=seal['vertices'],triangles=seal['triangles'],rows=rows),indent=2))


if __name__=='__main__':
    {'project':project,'read':readback}[sys.argv[1]]()
