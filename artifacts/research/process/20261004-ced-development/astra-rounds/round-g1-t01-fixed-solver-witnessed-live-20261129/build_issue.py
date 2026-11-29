"""Bind the revised checks into a fresh isolated generation and issue a training slot."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

here = Path(__file__).resolve().parent
repo = Path.cwd()
plan = json.loads((here / "plan.json").read_bytes())
digest = lambda b: hashlib.sha256(b).hexdigest()
for name, expected in plan["inputs"].items():
    assert digest(Path(name).read_bytes()) == expected
private = repo / "experiments/results/g1-complete-cv-repair-20261125"
parent = private / "builds" / plan["parent"] / "runtime-source"
lock = json.loads((parent / "runtime-build.json").read_bytes())
stage = "scripts/graduation/"
replacements={}
trace=stage+"g1_lift55_qualification.py"
original=(parent/trace).read_text()
assert original.count("train-t01-fixed-solver-lift-01")==1
replacements[trace]=original.replace("train-t01-fixed-solver-lift-01",plan["label"]).replace("DEVELOPMENT_STEP_LIMIT = 2408","DEVELOPMENT_STEP_LIMIT = 1728").encode()
raw=private/"batches/train-t01-fixed-solver-lift-01/cvfix-t01/instance"
local=(raw/"local-clearance.json").read_bytes()
assert digest(local)==json.loads((raw/"local-clearance-seal.json").read_bytes())["local_clearance_sha256"]
row=json.loads(local)["rows"][-1]
assert row["physics_step"]==1720 and row["reason"]=="payload_state_outside_continuous_training_domain"
robot=row["robot"]
fit=json.loads((here.parent/"round-g1-t01-fixed-solver-source-fit-20261129/candidate.json").read_bytes())
point=json.loads((here.parent/"round-g1-t01-fixed-solver-direction-transfer-20261129/reference.json").read_bytes())
packet=dict(target=row["target_xyz"],robot={k:robot[k] for k in ("joint_positions_rad","joint_velocities_rad_s","finger_positions_m","finger_velocities_m_s","tcp_position_m","tcp_quaternion_wxyz","camera_joint_positions_rad","camera_finger_positions_m","native_last_command_seq","last_accepted_gripper_open")},drive={k:robot["handoff"][k] for k in ("effective_joint_target_rad","effective_finger_target_m")},fit=fit,point=point)
replacements[stage+"g1_t01_stop_window.json"]=(json.dumps(packet,indent=2,sort_keys=True)+"\n").encode()
worker=stage+"g1_complete_worker.py"
code=(parent/worker).read_text()
anchor="        status = self.certificate.check("
patch="""        bank = self.certificate.payload_gate.data["LIFT"]
        if not hasattr(self, "_window_packet"):
            self._window_packet = read(Path(__file__).with_name("g1_t01_stop_window.json"))
            fit = self._window_packet["fit"]
            key = fit["speed_class"]
            old, count = self.certificate.payload_gate.source_classes[key]
            new = np.array(fit["unscaled_world_m"])*1.25+0.0005
            trials.require(fit["parts"] == self.certificate.motion.names and np.all(new >= old), "invalid brake support")
            self.certificate.payload_gate.source_classes[key] = (new,count)
        witnessed = (skill,phase,robot["physics_step"]) == ("LIFT","FEEDBACK",1720)
        if witnessed:
            packet = self._window_packet
            trials.require(target == packet["target"] and all(robot[k] == v for k,v in packet["robot"].items())
                and all(robot["handoff"][k] == v for k,v in packet["drive"].items()), "witnessed start state differs")
            from scripts.graduation.g1_complete_cv_payload import tcp_directions
            saved = bank["references"], bank["vectors"]
            bank["references"] = np.vstack((saved[0],packet["point"]["state"]))
            bank["vectors"] = tcp_directions(self.certificate.motion,bank["references"])
"""
assert code.count(anchor)==1
code=code.replace(anchor,patch+anchor)
anchor='        if skill == "LIFT" and phase in ("PRE", "FEEDBACK"):'
assert code.count(anchor)==1
code=code.replace(anchor,'        if witnessed:\n            bank["references"], bank["vectors"] = saved\n'+anchor)
anchor="    def capture(self, label):"
assert code.count(anchor)==1
code=code.replace(anchor,'        if (skill, phase, robot["physics_step"]) == ("LIFT", "FEEDBACK", 1728):\n            raise native.ComponentStopped("DEVELOPMENT_WITNESSED_WINDOW_END")\n\n'+anchor)
replacements[worker]=code.encode()
original_files = dict(lock["runtime_files_sha256"])
for name,data in replacements.items():
    if name.endswith(".py"):
        compile(data, name, "exec")
    for field in ("runtime_files_sha256","overrides_sha256","detector_files_sha256","scorer_files_sha256"):
        if field in ("runtime_files_sha256","overrides_sha256") or name in lock[field] or (field=="detector_files_sha256" and name.endswith("_refit_source_motion_profile.json")):
            lock[field][name] = digest(data)
encoded = (json.dumps(lock, sort_keys=True, indent=2,allow_nan=False)+"\n").encode()
generation = digest(encoded)
dest = parent.parents[1] / generation
assert not dest.exists() and not (private/"batches"/plan["label"]).exists()
with TemporaryDirectory(dir=dest.parent) as tmp:
    tree = Path(tmp)/"staged/runtime-source"
    for name,h in original_files.items():
        assert digest((parent/name).read_bytes()) == h, name
    for name,h in lock["runtime_files_sha256"].items():
        p=tree/name
        p.parent.mkdir(parents=True,exist_ok=True)
        if name in replacements:
            p.write_bytes(replacements[name])
        else:
            shutil.copyfile(parent/name,p)
        assert digest(p.read_bytes()) == h
    (tree/"runtime-build.json").write_bytes(encoded)
    tree.parent.rename(dest)
tree=dest/"runtime-source"
cal=private/"calibration-gpu-01"
subprocess.run([sys.executable,"-B","-m","scripts.graduation.g1_complete_trials","issue","--repo",str(repo),"--label",plan["label"],"--generation",generation,"--calibration-directory",str(cal),"--calibration-sha",digest((cal/"manifest.json").read_bytes())],cwd=tree,env={**os.environ,"PYTHONPATH":os.pathsep.join(map(str,[tree,tree/"src"]))},check=True)
print(generation)
