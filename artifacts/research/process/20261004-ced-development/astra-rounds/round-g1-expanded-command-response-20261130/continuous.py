"""Second independent check using raw commands and continuous nine-tick same-track windows."""
import gzip,hashlib,json,sys
from pathlib import Path
import mujoco as mj
import numpy as np
r=Path(__file__).resolve().parent;purpose=sys.argv[1];output=Path(sys.argv[2])
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
receipt=read(r.parent/'round-g1-additional-training-source-audit-20261130/course-receipt.json')
prior=read(r.parent/'round-g1-training-command-response-transfer-20261130/read-1/result.json')['candidate']
part=read(r/(purpose+'.json'));split={tuple(i['pose']):i['role'] for i in read(r/'plan.json')['split']}
logs=json.loads(gzip.decompress((r.parent/'round-g1-training-visual-reference-update-20261130/final-recording.json.gz').read_bytes()))
model=mj.MjModel.from_xml_path(next(k for k in receipt['inputs'] if k.endswith('.xml')))
data=mj.MjData(model);site=model.site('tcp').id
def fk(q):
    p=np.empty((len(q),3))
    for i,v in enumerate(q):
        data.qpos[:7]=v;mj.mj_kinematics(model,data);p[i]=data.site_xpos[site]
    return p
def xrows(u,t):
    j=(t-1)//5;phase=t-j*5
    v=(u[j]-u[j-1])*48;prev=(u[j-1]-u[j-2])*48;acc=(v-prev)*48
    q=u[j]+v*phase[:,None]/240
    return np.c_[u[j],v,prev,acc,240*(fk(q+v/240)-fk(q))]
probes={};result={}
for c in prior:
    key=c['case']+'/'+c['mode']
    rows=next(j for j in logs if (j['case'],j['mode'])==(c['case'],c['mode']))['commands']
    probes[key]=(c['anchor'],xrows(np.array([x[1] for x in rows]),np.arange(c['anchor'],c['anchor']+9)))
    result[key]=dict(windows=0,courses=0,poses=set())
for row in receipt['rows']:
    if 'pose' not in row or split[tuple(row['pose'])]!=purpose:continue
    path=Path(row['path']);a=read(path);s=a['source_return_step'];n=a['actions'][0]['end']-s
    p=path.with_name('commands.json');assert sha(p)==part['files'][str(p)]
    log=[c for c in read(p) if c['accepted'] and c['type']=='joint_target' and s<=c['physics_step']<s+n]
    assert np.array_equal([c['physics_step']-s for c in log],np.arange(0,n,5))
    t=np.arange(11,n+1);x=xrows(np.array([c['applied_target_positions_rad'] for c in log]),t)
    for k,(anchor,y) in probes.items():
        beg=np.flatnonzero((t<=n-8)&(t%5==anchor%5))
        ok=np.ones(len(beg),bool)
        for i in range(9):
            hist=x[beg+i];v=y[i,-3:];rate=np.linalg.norm(v);speeds=np.linalg.norm(hist[:,-3:],axis=1)
            ok &= (abs(hist[:,:28]-y[i,:28])<=np.repeat([.10,.10,.10,4.8],7)).all(axis=1)
            ok &= (speeds>.0025)&(hist[:,-3:]@v>=speeds*rate*np.cos(np.deg2rad(18)))
        if ok.any():
            result[k]['windows']+=int(ok.sum());result[k]['courses']+=1;result[k]['poses'].add(tuple(row['pose']))
for v in result.values():v['poses']=len(v['poses'])
output.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
