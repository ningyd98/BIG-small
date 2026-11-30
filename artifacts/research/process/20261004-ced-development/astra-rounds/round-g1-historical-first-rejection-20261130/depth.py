"""Diagnostic registered marker plane vs actual depth on fixed inner 5x5 grid."""
import json,hashlib
from pathlib import Path
import numpy as np
r=Path(__file__).resolve().parent
rows=json.loads((r/'read-1.json').read_bytes())['cases']
root=Path('../harness-candidate-20261118/experiments/results/phase9/p1-live-development-20261119/native')
for i in (1,2,5,9,11,13,15,17,19):
    d=root/f'development-{i:02d}';manifest={x['path']:x['sha256'] for x in json.loads((d/'evidence-manifest.json').read_bytes())['files']}
    def raw(p):
        b=(d/p).read_bytes();assert hashlib.sha256(b).hexdigest()==manifest[p];return b
    ph={x['physics_step']:x for x in json.loads(raw('component/physical-evidence.json'))};rb={x['physics_step']:x for x in json.loads(raw('component/robot-feedback.json'))}
    for n,v in rows[str(i)]['frames'].items():
        prefix='component/servo-frames/step-02/sample-'+str(n).zfill(4)+'/'
        m=json.loads(raw(prefix+'observation.json'));t=round(240*m['sim_time_s']);assert ph[t]['episode_id']==m['episode_id']
        A=np.array(v['diagnostics']['registration']['marker_to_object']).reshape(4,4);R=np.array(rb[t]['object_geom_rotation_row_major']).reshape(3,3);C=np.linalg.inv(np.array(m['camera_to_world']).reshape(4,4));fx,fy,cx,cy=m['intrinsics']
        depth=np.frombuffer(raw(prefix+'depth.f32'),dtype='<f4').reshape(m['height'],m['width']);valid=np.frombuffer(raw(prefix+'valid_mask.u8'),dtype='u1').reshape(depth.shape)
        diff=[]
        for x in np.linspace(-.03,.03,5):
            for y in np.linspace(-.03,.03,5):
                world=np.array(ph[t]['object_position_m'])+R@(A@np.array([x,y,0,1]))[:3];u,vv,z=(C@np.r_[world,1])[:3];col,row=round(fx*u/z+cx),round(fy*vv/z+cy)
                if 0<=col<m['width'] and 0<=row<m['height'] and valid[row,col]:diff.append((z-depth[row,col])*1000)
        print(i,n,len(diff),*(round(float(w),3) for w in np.percentile(diff,[0,50,100])),round(float(R[2,2]),6))
