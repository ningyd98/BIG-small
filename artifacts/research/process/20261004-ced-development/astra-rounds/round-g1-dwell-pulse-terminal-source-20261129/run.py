"""Complete the previously stopped terminal check before any load challenge."""
import importlib.util
from pathlib import Path
import json
import hashlib

import mujoco as mj
import numpy as np

here=Path(__file__).resolve().parent
plan=json.loads((here/"plan.json").read_bytes())
for path,h in plan["inputs"].items():
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==h
prior=next(Path(p) for p in plan["inputs"] if p.endswith("/challenge.py"))
spec=importlib.util.spec_from_file_location("pulse",prior)
pulse=importlib.util.module_from_spec(spec)
spec.loader.exec_module(pulse)
assert plan["conditions"]==pulse.plan["conditions"]
output=Path("experiments/results/g1-dwell-pulse-terminal-source-20261129")
output.mkdir(exist_ok=False)
d=mj.MjData(pulse.model)
mj.mj_setState(pulse.model,d,np.array(pulse.archive[3183]["integration"]),pulse.trace["state_signature"])
mj.mj_step(pulse.model,d)
end=pulse.truth["samples"][3184]
for actual,original in [
    (d.xpos[pulse.obj],end["object_position_m"]),
    (d.geom("object_geom").xpos,end["object_geom_position_m"]),
    (d.geom("object_geom").xmat.ravel(),end["object_geom_rotation_row_major"]),
    (d.qpos[:9],end["joint_positions_rad"]+end["finger_positions_m"]),
    (d.qvel,end["joint_velocities_rad_s"]+end["finger_velocities_m_s"]+
            end["object_linear_velocity_m_s"]+end["object_angular_velocity_rad_s"])]:
    np.testing.assert_array_equal(actual,original)
assert d.time==end["sim_time_s"]
manifest={}
for name,wrench in plan["conditions"].items():
    if name=="control":
        continue
    states=pulse.branch(name,wrench)
    f=output/(name+".json")
    f.write_text(json.dumps(states,separators=(",",":"),allow_nan=False))
    manifest[name]=hashlib.sha256(f.read_bytes()).hexdigest()
print(json.dumps(dict(directory=str(output),files=manifest,terminal_same_fields="exact",
                      new_steps=721,previous_steps=120),indent=2))
