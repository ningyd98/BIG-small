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
assert original.count("train-t01-fixed-full-live-01")==1
replacements[trace]=original.replace("train-t01-fixed-full-live-01",plan["label"]).encode()
checks=json.loads((here/"mechanical.public.json").read_bytes())["branches"]
assert len(checks)==9 and all(r["min_source_world_margin_mm"]>=0 and r["min_hand_relative_margin_mm"]>=0
    and not r["extra_pairs"] and not r["missing_contacts"]["left_finger_geom"] and not r["missing_contacts"]["right_finger_geom"] for r in checks)
last=json.loads((here/"optical.public.json").read_bytes())[-1]["selected"][-1]
assert last["step"]==1736 and last["status"]=="CLEAR" and last["reference"]==315
packet_file=stage+"g1_t01_stop_window.json"
base=json.loads((parent/packet_file).read_bytes())
raw=Path(plan["case"])/"instance"
local=(raw/"local-clearance.json").read_bytes()
assert digest(local)==json.loads((raw/"local-clearance-seal.json").read_bytes())["local_clearance_sha256"]
r=json.loads(local)["rows"][-1]
assert r["frame_id"]==last["frame_id"]
second=dict(target=r["target_xyz"],robot={k:r["robot"][k] for k in base["robot"]},
    drive={k:r["robot"]["handoff"][k] for k in base["drive"]},point=base["point"])
base["second"]=second
replacements[packet_file]=(json.dumps(base,sort_keys=True,indent=2)+"\n").encode()
worker=stage+"g1_complete_worker.py"
code=(parent/worker).read_text()
needle='(skill,phase,robot["physics_step"]) == ("LIFT","FEEDBACK",1720)'
assert code.count(needle)==code.count("packet = self._window_packet\n")==1
replacements[worker]=code.replace(needle,'(skill,phase) == ("LIFT","FEEDBACK") and robot["physics_step"] in (1720,1736)').replace("packet = self._window_packet\n",'packet = self._window_packet if robot["physics_step"] == 1720 else self._window_packet["second"]\n').encode()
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
