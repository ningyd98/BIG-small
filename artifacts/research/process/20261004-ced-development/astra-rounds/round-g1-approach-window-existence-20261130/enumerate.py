"""Report aggregate necessary-condition bounds only."""
import json
import sys
from pathlib import Path
import numpy as np

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'round-g1-terminal-speed-direction-diagnosis-20261130'))
from diagnose import load,sha,read,angle,locate

def predicates(vel,safe,d):
    speed=np.linalg.norm(vel,axis=1)
    return [bool(((speed>.0025)&(speed<=.020)).all()),bool((vel[:,2]<0).all()),
            bool((vel@vel[0]>=np.cos(np.radians(18))*speed*speed[0]).all()),
            bool(safe.all()),bool((d<=.015).all())]

def scan(lane):
    a=load(lane);s,e=a['s'],a['e']
    names=['feedback','near_at_start','complete','moving_band','down','direction','open_precontact','near_throughout']
    counts=np.zeros(len(names),int); scalar=np.zeros(len(names),int);states=[]
    for i in range(s,e+1,8):
        indices=slice(i,i+9);d=a['d'][indices];v=a['states'][indices,-3:]
        checks=[True,d[0]<=.015,i+8<=e,*predicates(v,a['safe'][indices],d)]
        chain=np.logical_and.accumulate(checks);counts+=chain
        if chain[-2]:states.append(a['states'][i])
        scalar[0]+=1
        if a['d'][i]>.015:continue
        scalar[1]+=1
        if i+8>e:continue
        scalar[2]+=1
        if any(not .0025<np.linalg.norm(x)<=.020 for x in v):continue
        scalar[3]+=1
        if any(x[2]>=0 for x in v):continue
        scalar[4]+=1
        if any(angle(v[0],x)>18 for x in v):continue
        scalar[5]+=1
        if any(not a['op'][t] or min(a['q'][t,7:9])<.035 or a['contacts'][t,[0,1,3]].any() for t in range(i,i+9)):continue
        scalar[6]+=1
        if max(d)<=.015:scalar[7]+=1
    assert np.array_equal(counts,scalar)
    return dict(zip(names,counts.tolist())),states
def controls():
    v=np.tile([0,0,-.012],(9,1));safe=np.ones(9,bool);d=np.full(9,.012)
    out={'positive':all(predicates(v,safe,d))}
    for label,change,index in [('slow',[0,0,-.0025],0),('fast',[0,0,-.021],0),('up',[0,0,.012],1),('angle',[.006,0,-.0104],2)]:
        u=v.copy();u[4]=change;out[label]=not predicates(u,safe,d)[index]
    safe[4]=False;out['contact']=not predicates(v,safe,d)[3];d[6]=.016;out['leaves_radius']=not predicates(v,safe,d)[4]
    probe=np.zeros(24);probe[-1]=-.012;ref=probe.copy();ref[0]=.101
    out['self']=locate(probe,probe[None])==0;out['component']=locate(probe,ref[None]) is None
    return out
if __name__=='__main__':
    plan=read(here/'plan.json')
    for k,h in plan['inputs'].items():assert sha(Path(k))==h
    lanes={k:scan(k) for k in ['fit-a','fit-b','fit-c']}
    pairs={}
    for x,(_,probes) in lanes.items():
        for y,(_,refs) in lanes.items():
            if x==y:continue
            pairs[x+' to '+y]=dict(pair_denominator=len(probes)*len(refs),matched_pairs=sum(locate(p,r[None]) is not None for p in probes for r in refs))
    ctr=controls();assert all(ctr.values())
    print(json.dumps(dict(plan_sha256=sha(here/'plan.json'),counts={k:c for k,(c,_) in lanes.items()},ordered_pairs=pairs,controls=ctr),indent=2))
