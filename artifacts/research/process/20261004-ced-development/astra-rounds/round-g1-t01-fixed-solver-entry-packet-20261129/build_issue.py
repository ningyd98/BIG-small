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
assert original.count("train-t01-fixed-solver-01") == 1
original = original.replace("train-t01-fixed-solver-01", plan["label"])
marker = '        if phase == "PRE" and original["status"] == "CLEAR":'
record = """            self.frames[-1]["entry_packet"] = dict(
                step=robot["physics_step"], target=target,
                command_seq=robot["handoff"]["entry_command_seq"],
                gripper_open=robot["last_accepted_gripper_open"],
                robot={key: robot[key] for key in ARM_PACKET_FIELDS},
                drive={key: robot["handoff"][key] for key in DRIVE_FIELDS},
            )
"""
assert original.count(marker) == 1
original = original.replace(marker + "\n", marker + "\n" + record)
marker = "    def publish(self):"
assert original.count(marker) == 1
original = original.replace(marker, '            raise ValueError("entry recording boundary before dispatch")\n\n' + marker)
assert original.count("DEVELOPMENT_STEP_LIMIT = 2408") == 1
replacements[trace] = original.replace("DEVELOPMENT_STEP_LIMIT = 2408", "DEVELOPMENT_STEP_LIMIT = 1632").encode()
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
