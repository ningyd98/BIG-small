"""Static site Jacobian analysis of fixed archived feedback intervals."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
import mujoco as mj
r=Path(__file__).resolve().parent
reg=json.loads((r/'plan.json').read_bytes())
for f,h in reg['inputs'].items():assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h
xml=next(f for f in reg['inputs'] if f.endswith('.xml'));m=mj.MjModel.from_xml_path(xml);d=mj.MjData(m);site=m.site('tcp').id
def fk(q):
    d.qpos[:7]=q;mj.mj_kinematics(m,d);return d.site_xpos[site].copy()
def jac(q):
    if sys.argv[1]=='difference':
        axes=np.eye(7)*1e-6
        return np.array([(fk(q+ax)-fk(q-ax))/(2e-6) for ax in axes]).T
    d.qpos[:7]=q;mj.mj_kinematics(m,d);mj.mj_comPos(m,d)
    jp=np.zeros((3,m.nv));mj.mj_jacSite(m,d,jp,None,site);return jp[:,:7]
def angle(v,w):
    return float(np.degrees(np.arccos(np.clip(v@w/(np.linalg.norm(v)*np.linalg.norm(w)),-1,1))))
out={}
for key,(start,end) in reg['bounds'].items():
    base=Path('experiments/results/g1-skill-handoff-20261125/physical-capture-01')/key
    act=next(a for a in json.loads((base/'actions.json').read_bytes()) if a['stage']=='APPROACH');origin=act['start_step']
    commands=[c for c in json.loads((base/'commands.json').read_bytes()) if c['type']=='joint_target' and c['accepted']]
    bank={c['physics_step']:np.array(c['applied_target_positions_rad']) for c in commands}
    rec=[]; targets=[]
    with np.load(base/'normal.npz') as z:
        for k in range(start,end+1):
            assert z['step'][k]==k and z['stage'][k]=='APPROACH'
            q,zv=z['q'][k,:7],z['qvel'][k,:7]
            p=fk(q);assert np.max(np.abs(p-z['tcp'][k]))<1e-8
            v=(fk(q+zv/240)-p)*240000
            J=jac(q);parts=(J*zv).T*1000
            t=max(i for i in bank if i<k);u=bank[t];assert np.array_equal(u,z['command_q'][k,:7])
            prior=max(i for i in bank if i<t);delta=u-bank[prior];cmd=bank.get(k)
            actual=(z['tcp'][k]-z['tcp'][k-1])*240000
            rec.append(dict(step=k,feedback=(k-origin)%8==0,issued=k in bank,applied_from=t,
                            q=q.tolist(),dq=zv.tolist(),applied=u.tolist(),error_rad=(u-q).tolist(),
                            issued_target=None if cmd is None else cmd.tolist(),issued_change=None if cmd is None else (cmd-u).tolist(),
                            speed=float(np.linalg.norm(v)),v=v.tolist(),position_difference_velocity=actual.tolist(),
                            angle_deg=angle(v,v if not rec else np.array(rec[0]['v'])),parts=parts.tolist(),
                            sum_residual=float(np.linalg.norm(parts.sum(0)-v))))
        for t in sorted(i for i in bank if start-10<=i<=end):
            prev=max(i for i in bank if i<t);prevprev=max(i for i in bank if i<prev)
            assert t-prev==5 and (t-origin)%5==0
            dv=bank[t]-bank[prev];acc=(dv-(bank[prev]-bank[prevprev]))/(5/240)**2
            targets.append(dict(step=t,dominant=int(np.argmax(abs(dv)))+1,delta_rad=dv.tolist(),acc_rad_s2=acc.tolist()))
    first=np.array(rec[0]['parts']);last=np.array(rec[-1]['parts']);net=last-first
    out[key]=dict(origin=origin,endpoint=act['details']['target_pose'],rows=rec,commands=targets,delta_parts=net.tolist(),
                  rank=list(map(int,np.argsort(-np.linalg.norm(net,axis=1))+1)))
print(json.dumps(out,indent=2))
