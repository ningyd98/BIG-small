"""Pair control laws at an identical state, with no integration on either copy."""
import mujoco
import numpy as np


def paired(native, old_target, new_target):
    model,data=native._model,native._data
    spec=mujoco.mjtState.mjSTATE_INTEGRATION
    state=np.empty(mujoco.mj_stateSize(model,spec))
    mujoco.mj_getState(model,data,state,spec)
    gain=model.actuator_gainprm[:7,0]
    bias=data.qfrc_bias[:7].copy()
    bounds=model.actuator_ctrlrange[:7]
    q=data.qpos[:7].copy()
    assert np.array_equal(q,new_target)
    cases={}
    for name,target in (("retained",old_target),("brake",new_target)):
        clone=mujoco.MjData(model)
        mujoco.mj_setState(model,clone,state,spec)
        check=np.empty_like(state)
        mujoco.mj_getState(model,clone,check,spec)
        assert np.array_equal(check,state)
        error=target-q
        pre=q+np.clip(error,-.1,.1)+bias/gain
        ctrl=np.clip(pre,bounds[:,0],bounds[:,1])
        if name=="brake":
            assert np.array_equal(ctrl,data.ctrl[:7])
        clone.ctrl[:7]=ctrl
        mujoco.mj_forward(model,clone)
        jac=np.zeros((3,model.nv))
        mujoco.mj_jac(model,clone,jac,None,clone.geom("object_geom").xpos.copy(),model.body("panda_hand").id)
        cases[name]=dict(ctrl=ctrl.tolist(),joint_error=error.tolist(),slew_clipped=(abs(error)>.1).tolist(),
                         ctrl_clipped=(pre!=ctrl).tolist(),torque=clone.qfrc_actuator[:7].tolist(),
                         contact_and_constraint=clone.qfrc_constraint[:7].tolist(),passive=clone.qfrc_passive[:7].tolist(),
                         bias=clone.qfrc_bias[:7].tolist(),qacc=clone.qacc.tolist(),
                         hand_jacobian_z=jac[2].tolist(),fingers=clone.ctrl[7:9].tolist())
    return cases


def snapshot(native):
    d=native._data
    return dict(tick=native.total_physics_steps,q=d.qpos[:7].tolist(),v=d.qvel[:7].tolist(),
                ctrl=d.ctrl[:7].tolist(),torque=d.qfrc_actuator[:7].tolist(),
                constraint=d.qfrc_constraint[:7].tolist(),passive=d.qfrc_passive[:7].tolist(),bias=d.qfrc_bias[:7].tolist(),
                command_target=native._target_positions.tolist(),fingers=d.ctrl[7:9].tolist(),
                contacts=native.current_physics_observation().contact_pairs)
