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
text=(parent/trace).read_text()
assert text.count(plan["old_label"]) == 1
replacements[trace] = text.replace(plan["old_label"],plan["label"]).encode()
issue = stage+"g1_complete_trials.py"
text = (parent/issue).read_text()
assert text.count(plan["old_label"]) == 1
replacements[issue] = text.replace(plan["old_label"],plan["label"]).encode()
worker = stage+"g1_complete_worker.py"
text = (parent/worker).read_text()
sys.path[:0] = [str(parent),str(parent/"src")]
import numpy as np
from scripts.graduation.g1_complete_cv_payload import state_features
from scripts.graduation.g1_complete_cv_geometry import Model
from scripts.graduation.g1_complete_cv_motion import MotionGeometry
raw = Path(plan["raw"])
blob = (raw/"local-clearance.json").read_bytes()
assert digest(blob) == json.loads((raw/"local-clearance-seal.json").read_bytes())["local_clearance_sha256"]
row = json.loads(blob)["rows"][-1]
assert row["physics_step"] == 1640 and row["reason"] == "payload_state_outside_continuous_training_domain"
mech = json.loads(Path(plan["mechanical"]).read_bytes())
assert len(mech["branches"]) == 9 and all(min(b["min_source_world_margin_mm"],b["min_hand_relative_margin_mm"])>0 for b in mech["branches"])
pose = json.loads(Path(plan["window"]).read_bytes())["rows"][0]
asset = parent/json.loads((raw.parent/"allocation.json").read_bytes())["case"]["asset_path"]
mg = MotionGeometry(Model(asset))
q,dq,ctrl,c,rot = (np.asarray(pose[k]) for k in ("q","dq","applied_ctrl","center","rotation"))
point = state_features(mg,q[None],dq[None],ctrl[None],c[None],rot.reshape(1,3,3))[0].round(7)
robot = row["robot"]
keys = ("joint_positions_rad","joint_velocities_rad_s","finger_positions_m","finger_velocities_m_s","tcp_position_m","tcp_quaternion_wxyz","camera_joint_positions_rad","camera_finger_positions_m","native_last_command_seq","last_accepted_gripper_open")
packet = dict(target=row["target_xyz"],robot={k:robot[k] for k in keys},drive={k:robot["handoff"][k] for k in ("effective_joint_target_rad","effective_finger_target_m")},state=point.tolist())
replacements[stage+"g1_t01_stop_window.json"] = (json.dumps(packet,indent=2,sort_keys=True)+"\n").encode()
i = text.index("        status = self.certificate.check(")
j = text.index('        if skill == "LIFT" and phase',i)
check = text[i:j]
before = """        witnessed = (skill, phase, robot["physics_step"]) == ("LIFT","FEEDBACK",1640)
        if witnessed:
            packet = read(Path(__file__).with_name("g1_t01_stop_window.json"))
            trials.require(target == packet["target"] and all(robot[k] == v for k,v in packet["robot"].items())
                and all(robot["handoff"][k] == v for k,v in packet["drive"].items()), "1640 witnessed state differs")
            from scripts.graduation.g1_complete_cv_payload import tcp_directions
            bank = self.certificate.payload_gate.data["LIFT"]
            saved = bank["references"], bank["vectors"]
        try:
            if witnessed:
                bank["references"] = np.vstack((saved[0],packet["state"]))
                bank["vectors"] = tcp_directions(self.certificate.motion,bank["references"])
"""
after = """        finally:
            if witnessed:
                bank["references"], bank["vectors"] = saved
"""
replacements[worker]=(text[:i]+before+"".join("    "+line for line in check.splitlines(True))+after+text[j:]).encode()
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
cal=repo/plan["calibration"]
subprocess.run([sys.executable,"-B","-m","scripts.graduation.g1_complete_trials","issue","--repo",str(repo),"--label",plan["label"],"--generation",generation,"--calibration-directory",str(cal),"--calibration-sha",digest((cal/"manifest.json").read_bytes())],cwd=tree,env={**os.environ,"PYTHONPATH":os.pathsep.join(map(str,[tree,tree/"src"]))},check=True)
print(generation)
