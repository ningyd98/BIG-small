"""Derive and exclusively freeze one new training reference without validation inputs."""
import json
from pathlib import Path
import numpy as np
from train import HERE, OUT, digest, write
from scripts.graduation.perception_io import ROOT
from scripts.graduation.g1_complete_cv_geometry import Model
from scripts.graduation.g1_complete_cv_motion import MotionGeometry, support_axes
from scripts.graduation.g1_complete_cv_motion_fit import _signed_peaks
from scripts.graduation.g1_complete_cv_support_domain import state_rows

def read():
    seal=json.loads((OUT/'seal.json').read_bytes())
    assert seal['role']=='train' and seal['seed']==91261 and seal['plan']==digest(HERE/'plan.json') and seal['entry']==digest(HERE/'train.py')
    modes=['retained','previous','current']
    expected={'normal','immediate',*modes,*(f'{m}-{i}' for m in modes for i in range(1,9))}
    assert {n+'.npz' for n in expected}==set(seal['members'])
    assert set(seal['metadata'])=={'commands.json','claim.json','anchor.json'}
    for n,h in (seal['members']|seal['metadata']).items(): assert digest(OUT/n)==h
    assert seal['steps']==seal['anchor']+8+24+6000<=7624
    asset=ROOT/'assets/robots/franka_panda/scene_g1_development_dual_id7_minusx130_id8_plusx130_end_wings_v1.xml'
    g=MotionGeometry(Model(asset)); axes=support_axes()
    shape=(len(g.names),len(axes)); normal=np.zeros(shape);stop=normal.copy();rate=normal.copy();increment=np.zeros(3)
    anchor=seal['anchor']
    with np.load(OUT/'normal.npz') as z:
        assert np.array_equal(z['step'],np.arange(anchor+9)) and np.all(z['stage'][anchor:]=='APPROACH')
        q=z['q'][anchor];v=z['dq'][anchor];c=z['center'][anchor];r=z['rotation'][anchor]
        assert 0 < z['tcp'][anchor,2]-.045 <= .010
        state=state_rows(g,q[None,:7],q[None,7:9],v[None,:7],v[None,7:9],c[None])[0]
    for name in sorted(expected-{'normal'}):
        with np.load(OUT/(name+'.npz')) as z:
            pos=z['q'];vel=z['dq'];rot=z['rotation'];ctr=z['center']; start=int(z['step'][0]);length=8 if name in modes else 240
            relative=0 if name in modes or name=='immediate' else int(name.rsplit('-',1)[1])
            assert start==anchor+relative and np.array_equal(z['step'],np.arange(start,start+length+1))
            if name in modes or name=='immediate': assert np.array_equal(pos[0],q)
            else:
                with np.load(OUT/(name.rsplit('-',1)[0]+'.npz')) as parent:
                    assert np.array_equal(pos[0],parent['q'][relative]) and np.array_equal(vel[0],parent['dq'][relative])
            points,speed=g.vertex_velocities(pos[:,:7],pos[:,7:9],vel[:,:7],vel[:,7:9],ctr,rot,vel[:,9:12],(rot@vel[:,12:15,None])[:,:,0])
            rate=np.maximum(rate,_signed_peaks(np.concatenate([speed,720*np.diff(points,axis=0)-speed[:-1]-speed[1:]]),axes))
            if name in modes:
                states=state_rows(g,pos[:,:7],pos[:,7:9],vel[:,:7],vel[:,7:9],ctr)
                increment=np.maximum(increment,abs(states[:,-3:]-state[-3:]).max(0))
                for i in range(1,9):
                    cc,rr=g.forecast(q[None,:7],q[None,7:9],v[None,:7],v[None,7:9],c[None],r[None],i/240,False)
                    normal=np.maximum(normal,_signed_peaks(points[i:i+1]-g.vertices(cc,rr),axes))
            else: stop=np.maximum(stop,_signed_peaks(points-points[0],axes))
    rounded=lambda a:(np.ceil(a*1e8)/1e8).tolist()
    write(OUT/'candidate.json',dict(training_seal=digest(OUT/'seal.json'),reader=digest(Path(__file__)),state=state.round(7).tolist(),parts=g.names,normal=rounded(normal),stop=rounded(stop),rate=rounded(rate),increment=rounded(increment)))
if __name__=='__main__': read()
