"""Short pure torques in the frozen TCP frame; record velocities without camera calls."""
import hashlib
import importlib.util
import json
from pathlib import Path

import mujoco as mj
import numpy as np

here=Path(__file__).resolve().parent
plan=json.loads((here/"plan.json").read_bytes())
for f,h in plan["inputs"].items():
    assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h
src=next(Path(f) for f in plan["inputs"] if f.endswith("/challenge.py"))
spec=importlib.util.spec_from_file_location("pulse",src)
pulse=importlib.util.module_from_spec(spec)
spec.loader.exec_module(pulse)
m=pulse.model
first,last=pulse.first,pulse.last
act=3124
out=Path("experiments/results/g1-hold-torsion-axes-20261129")
out.mkdir(exist_ok=False)
layout=pulse.trace["state_signature"]
seed=np.array(pulse.archive[first]["integration"])
names=["control"]+[f"{axis}_{sign}_{size}" for axis in plan["axis_names"]
                  for sign in plan["signs"] for size in plan["magnitudes_nm"]]
manifest={}


def run(name):
    d=mj.MjData(m)
    fk=mj.MjData(m)
    mj.mj_setState(m,d,seed,layout)
    backend=pulse.MuJoCoPhysicsBackend()
    backend._model,backend._data=m,d
    backend._target_positions=np.array(pulse.archive[first]["arm_target"])
    states=[]
    packet=[]
    applied=np.zeros(3)
    for k in range(first,last+1):
        assert abs(d.time-k/240)<1e-9
        if name=="control":
            if k<last:
                expected=pulse.archive[k]["integration"]
                np.testing.assert_array_equal(d.qpos,expected[1:17])
                np.testing.assert_array_equal(d.qvel,expected[17:32])
            else:
                end=pulse.truth["samples"][last]
                for x,y in [(d.xpos[pulse.obj],end["object_position_m"]),
                            (d.geom("object_geom").xpos,end["object_geom_position_m"]),
                            (d.geom("object_geom").xmat.ravel(),end["object_geom_rotation_row_major"]),
                            (d.qpos[:9],end["joint_positions_rad"]+end["finger_positions_m"]),
                            (d.qvel,end["joint_velocities_rad_s"]+end["finger_velocities_m_s"]+
                             end["object_linear_velocity_m_s"]+end["object_angular_velocity_rad_s"])]:
                    np.testing.assert_array_equal(x,y)
        fk.qpos[:]=d.qpos
        mj.mj_kinematics(m,fk)
        mj.mj_comPos(m,fk)
        mj.mj_collision(m,fk)
        mj.mj_jacSite(m,fk,pulse.jp,pulse.jr,pulse.site)
        v,w=[float(np.linalg.norm(j[:,:7]@d.qvel[:7])) for j in (pulse.jp,pulse.jr)]
        g=fk.geom("object_geom")
        bottom=g.xpos[2]-np.abs(g.xmat.reshape(3,3)[2])@m.geom("object_geom").size
        table=fk.geom("table").xpos[2]+m.geom("table").size[2]
        states.append(dict(step=k,q=d.qpos[:9].tolist(),dq=d.qvel[:9].tolist(),
                           object_velocity=d.qvel[9:15].tolist(),arm=[v+.1*w+pulse.pad[0],w+pulse.pad[1]],
                           clearance=float(bottom-table),lever=float(np.linalg.norm(g.xpos-fk.site_xpos[pulse.site])),
                           bilateral_only={frozenset((c.geom1,c.geom2)) for c in fk.contact}==pulse.pairs))
        if (k-first)%8==0:
            s=np.empty(mj.mj_stateSize(m,layout))
            mj.mj_getState(m,d,s,layout)
            # mj_setState does not reconstruct the preceding integrator's derived buffers.
            packet.append(dict(step=k,integration=s.tolist(),geom_xpos=d.geom_xpos.tolist() if k>first else None,
                               geom_xmat=d.geom_xmat.tolist() if k>first else None))
        if k==last:
            break
        if k!=first:
            backend._total_physics_steps=k
            backend._apply_control()
        if name=="control":
            np.testing.assert_array_equal(d.ctrl,pulse.archive[k]["ctrl"])
        assert not np.any(d.xfrc_applied)
        if k==act and name!="control":
            axis,sign,size=name.split("_")
            rotation=fk.site_xmat[pulse.site].reshape(3,3)
            applied=rotation[:,"xyz".index(axis)]*int(sign)*float(size)
            d.xfrc_applied[pulse.obj,3:]=applied
        mj.mj_step(m,d)
        d.xfrc_applied[pulse.obj]=0
    return dict(name=name,rows=states,shutters=packet,torque_world=applied.tolist())


for name in names:
    result=run(name)
    f=out/(name+".json")
    f.write_text(json.dumps(result,separators=(",",":"),allow_nan=False))
    manifest[name]=hashlib.sha256(f.read_bytes()).hexdigest()
print(json.dumps(dict(directory=str(out),files=manifest,diagnostic_steps=1560,exposures=0),indent=2))
