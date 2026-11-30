"""Endpoint static force balance only. No time advancement."""
from pathlib import Path
import gzip,hashlib,json,sys
import mujoco as mj
import numpy as np
r=Path(__file__).resolve().parent;plan=json.loads((r/'plan.json').read_bytes())
for f,h in plan['inputs'].items():assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h
xml=next(k for k in plan['inputs'] if k.endswith('.xml'));m=mj.MjModel.from_xml_path(xml);m.opt.timestep=1/240
assert m.opt.integrator==mj.mjtIntegrator.mjINT_RK4
flag=mj.mjtState.mjSTATE_INTEGRATION
gain=m.actuator_gainprm[:7,0];bounds=m.actuator_ctrlrange[:7]
def restore(packed,q,v,old_ctrl,new_ctrl):
    d=mj.MjData(m);mj.mj_setState(m,d,packed,flag)
    assert np.array_equal(q,d.qpos) and np.array_equal(v,d.qvel) and np.array_equal(old_ctrl,d.ctrl)
    d.ctrl[:]=new_ctrl;mj.mj_forward(m,d);M=np.empty((m.nv,m.nv));mj.mj_fullM(m,M,d.qM)
    assert np.max(abs(d.xfrc_applied))==0
    return d,M
out={}
for case,(lo,hi) in plan['bounds'].items():
    directory=Path(next(f for f in plan['inputs'] if f.endswith(case+'/normal.npz'))).parent
    contacts=json.loads(gzip.decompress((directory/'contact-manifolds.json.gz').read_bytes()))
    commands=json.loads((directory/'commands.json').read_bytes());rows=[]
    with np.load(directory/'normal.npz') as z,np.load(directory/'restart.npz') as rz:
        assert np.array_equal(z['step'],rz['step']) and np.array_equal(z['command_q'],rz['command_q'])
        for k in range(lo,hi):
            t=k+1
            cmd=next(x for x in reversed(commands) if x['physics_step']<=k and x['type']=='joint_target' and x['accepted'])
            u=z['command_q'][t];assert np.array_equal(cmd['applied_target_positions_rad'],u)
            q,v=z['q'][k],z['qvel'][k];ctrl=z['ctrl'][t]
            d,M=restore(rz['packed'][k],q,v,z['ctrl'][k],ctrl)
            tau=dict(actuator=d.qfrc_actuator.copy(),passive=d.qfrc_passive.copy(),minus_bias=-d.qfrc_bias.copy(),
                     applied=d.qfrc_applied.copy(),constraint=d.qfrc_constraint.copy())
            total=sum(tau.values());a=d.qacc.copy();fd=(z['qvel'][t]-v)*240
            if sys.argv[1]=='native':
                inverse=np.empty((m.nv,m.nv));mj.mj_solveM(m,d,inverse,np.eye(m.nv));weights=inverse[1]
            else:weights=np.linalg.solve(M,np.eye(m.nv)[:,1])
            per_axis=weights*total;direct=total[1]/M[1,1];inertial=-M[1]*a/M[1,1];inertial[1]=0
            bias=np.empty(m.nv);mj.mj_rne(m,d,0,bias);assert np.allclose(bias,d.qfrc_bias,rtol=0,atol=1e-10)
            stationary=mj.MjData(m);stationary.qpos[:]=d.qpos;mj.mj_forward(m,stationary)
            grav=stationary.qfrc_bias.copy()
            base=q[:7]+np.clip(u-q[:7],-.1,.1)
            predicted_ctrl=np.clip(base+bias[:7]/gain,bounds[:,0],bounds[:,1])
            arm_act=gain*(ctrl[:7]-q[:7])+m.actuator_biasprm[:7,2]*v[:7]
            observed_contacts=contacts[k];assert observed_contacts[0]==k
            endd,_=restore(rz['packed'][t],z['q'][t],z['qvel'][t],ctrl,ctrl)
            rows.append(dict(step=k,next_step=t,cmd_step=cmd['physics_step'],pre_q=q[:7].tolist(),pre_dq=v[:7].tolist(),
                             target=u.tolist(),actual_ctrl=ctrl.tolist(),gravity_nm=grav[:7].tolist(),ctrl_error_rad=float(np.max(abs(ctrl[:7]-predicted_ctrl))),
                             bias_nm=bias[:7].tolist(),velocity_bias_nm=(bias[:7]-grav[:7]).tolist(),
                             ctrl_wrong_clock_error_rad=float(np.max(abs(z['ctrl'][k,:7]-predicted_ctrl))),
                             ctrl_saturated=bool(np.any((ctrl[:7]<=bounds[:,0])|(ctrl[:7]>=bounds[:,1]))),
                             archived_effective_compensation_nm=(gain*(ctrl[:7]-base)).tolist(),
                             actuator_formula_error_nm=float(np.max(abs(arm_act-d.qfrc_actuator[:7]))),
                             tau_j2_nm={key:val[1] for key,val in tau.items()},mass_row=M[1].tolist(),
                             actuator_split_j2_nm=dict(position=gain[1]*(base[1]-q[1]),velocity=m.actuator_biasprm[1,2]*v[1],
                                                       effective_compensation=gain[1]*(ctrl[1]-base[1])),
                             inverse_mass_per_axis_rad_s2=per_axis.tolist(),own_inverse=per_axis[1],other_inverse=per_axis.sum()-per_axis[1],
                             diagonal_direct=direct,other_inertia=inertial.sum(),inertial_per_axis=inertial.tolist(),
                             static_qacc=a[1],actual_interval_qacc=fd[1],static_minus_interval=a[1]-fd[1],end_static=endd.qacc[1],
                             mass_equation_max_nm=float(np.max(abs(M@a-total))),
                             acceleration_equation_error=float(max(abs(per_axis.sum()-a[1]),abs(direct+inertial.sum()-a[1]))),
                             archived_pairs=[[c[0],c[1]] for c in observed_contacts[1]],archived_finger_force_N=z['force_N'][k].tolist(),
                             archived_contact_normal_sum_N=sum(c[-1][0] for c in observed_contacts[1]),
                             isolated_body_forces_max=float(np.max(abs(d.xfrc_applied))),applied_generalized_max=float(np.max(abs(d.qfrc_applied)))))
    out[case]=rows
print(json.dumps(out,indent=2))
