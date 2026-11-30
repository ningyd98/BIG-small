"""Causal correction on the original 5/240 joint command grid."""
import re
import mujoco
import numpy as np

from cloud_edge_robot_arm.simulation.mujoco.motion_controller import _rotation_error
from cloud_edge_robot_arm.simulation.mujoco.skill_robot import _DOWNWARD

DT = 5 / 240


def verified_sample(backend, original, read_exposure, episode_id, trace):
    seen = set()

    def sample(previous):
        step, stamp = backend.total_physics_steps, backend.get_sim_time()
        seq = backend.next_command_sequence
        result = original(previous)
        exposure = read_exposure()
        if (backend.total_physics_steps != step or backend.get_sim_time() != stamp
                or backend.next_command_sequence != seq or backend._episode_id != episode_id
                or exposure["episode_id"] != episode_id or exposure["physics_step"] != step
                or exposure["sim_time_s"] != stamp or not exposure["frame_id"]
                or exposure["frame_id"] in seen
                or not re.fullmatch(r"[0-9a-f]{64}",exposure["checksum_sha256"])):
            raise ValueError("stale or unbound training feedback")
        seen.add(exposure["frame_id"])
        trace.feedback[-1].update(frame_id=exposure["frame_id"], checksum_sha256=exposure["checksum_sha256"])
        return result
    return sample


def endpoint_ik(model, initial, target):
    data = mujoco.MjData(model)
    site = model.site("tcp").id
    q = initial.copy()
    jp = np.zeros((3,model.nv))
    jr = np.zeros_like(jp)
    for _ in range(20):
        data.qpos[:7] = q
        mujoco.mj_fwdPosition(model,data)
        err = np.r_[target-data.site_xpos[site],
                    .12*_rotation_error(np.asarray(_DOWNWARD),data.site_xmat[site])]
        if np.linalg.norm(err) < 1e-9:
            return q
        mujoco.mj_jacSite(model,data,jp,jr,site)
        jac = np.vstack([jp[:,:7],.12*jr[:,:7]])
        q += jac.T @ np.linalg.solve(jac @ jac.T + 1e-10*np.eye(6),err)
    raise ValueError("corrected endpoint IK failed")


def correct_suffix(ref, target, elapsed, command, velocity):
    backend = ref.backend
    model = backend._model
    # A vision event precedes dispatch when both grids coincide.
    anchor = max(0,(elapsed-1)//5)
    remaining = len(ref.nodes)-1-anchor
    if remaining < 3:
        raise ValueError("insufficient remaining corrected command grid")
    nodes = ref.nodes.copy()
    if not np.allclose(nodes[anchor],command,atol=1e-10,rtol=0):
        raise ValueError("current command differs from correction anchor")
    incoming = (nodes[anchor]-nodes[anchor-1])/DT if anchor else np.zeros(7)
    if not np.allclose(incoming,velocity,atol=1e-9,rtol=0):
        raise ValueError("current command velocity differs from correction anchor")
    previous_seq = backend.next_command_sequence
    qend = endpoint_ik(model,nodes[-1],target)
    u = np.arange(remaining+1,dtype=float)/remaining
    weight = u**3*(10+u*(-15+6*u))
    nodes[anchor:] += weight[:,None]*(qend-nodes[-1])
    nodes[anchor] = command
    rates = np.diff(nodes[anchor:],axis=0)/DT
    accel = np.diff(np.vstack([velocity,rates,np.zeros(7)]),axis=0)/DT
    bounds = model.jnt_range[:7]
    if (not np.isfinite(nodes).all() or np.any(nodes<bounds[:,0]+.001)
            or np.any(nodes>bounds[:,1]-.001) or np.max(abs(rates))>.5
            or np.max(abs(accel))>.5/.3):
        raise ValueError("corrected command grid exceeds joint limits")
    if (backend._episode_id != ref.episode_id or backend.total_physics_steps != ref.start_step+elapsed
            or abs(backend.get_sim_time()-ref.start_time-elapsed/240)>1e-9
            or backend.next_command_sequence != previous_seq):
        raise ValueError("training correction clock changed before dispatch")
    ref.nodes = nodes
    ref.endpoint = target.copy()
