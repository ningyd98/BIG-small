"""Compute a gravity-balanced position target from registered geometry and optical input."""
from pathlib import Path

import mujoco
import numpy as np


def target_for(model_path, pose, encoder, retained):
    m=mujoco.MjModel.from_xml_path(str(Path(model_path).resolve()))
    d=mujoco.MjData(m)
    q=np.asarray(encoder["camera_joint_positions_rad"])
    d.qpos[:7]=q
    d.qpos[7:9]=encoder["camera_finger_positions_m"]
    mujoco.mj_kinematics(m,d)
    mujoco.mj_comPos(m,d)
    obj=m.body("object")
    assert obj.mass[0]>0 and not np.any(m.body_parentid==obj.id)
    center=np.asarray(pose["center_m"])+np.asarray(pose["rotation"])@obj.ipos
    jac=np.zeros((3,m.nv))
    mujoco.mj_jac(m,d,jac,None,center,m.body("panda_hand").id)
    weight=-obj.mass[0]*m.opt.gravity
    torque=jac[:,:7].T@weight
    kp=m.actuator_gainprm[:7,0]
    assert np.all(kp>0) and np.array_equal(m.actuator_trnid[:7,0],np.arange(7))
    static=q+torque/kp
    retained=np.asarray(retained)
    assert np.all(np.abs(retained-q)<.1)
    mujoco.mj_fwdPosition(m,d)
    full_mass=np.zeros((m.nv,m.nv))
    mujoco.mj_fullM(m,full_mass,d.qM)
    tcp_linear=np.zeros((3,m.nv))
    tcp_angular=np.zeros((3,m.nv))
    mujoco.mj_jacSite(m,d,tcp_linear,tcp_angular,m.site("tcp").id)
    response=np.vstack((tcp_linear[:2,:7],tcp_angular[:,:7]))@np.linalg.solve(full_mass[:7,:7],np.diag(kp))
    _,singular,vt=np.linalg.svd(response,full_matrices=True)
    assert singular[-1]>1e-9*singular[0]
    basis=vt[5:]
    raw_change=static-retained
    change=basis.T@(basis@raw_change)
    residual=response@change
    assert np.max(np.abs(residual))<1e-9
    target=retained+change
    assert np.all(np.abs(target)<2.8) and np.all(np.abs(target-q)<.1)
    return dict(raw_response=(response@raw_change).tolist(),projected_response=residual.tolist(),
                projected_increment=change.tolist(),static=static.tolist(),singular=singular.tolist(),target=target.tolist(),q=q.tolist(),tau=torque.tolist(),mass_kg=float(obj.mass[0]),
                center_m=center.tolist(),gains=kp.tolist(),frame_id=pose["frame_id"],checksum=pose["checksum_sha256"])
