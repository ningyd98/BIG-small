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
assert original.count("train-t01-fixed-two-windows-01")==original.count("DEVELOPMENT_STEP_LIMIT = 3552")==1
replacements[trace]=original.replace("train-t01-fixed-two-windows-01",plan["label"]).replace("DEVELOPMENT_STEP_LIMIT = 3552","DEVELOPMENT_STEP_LIMIT = 1784").encode()
camera="src/cloud_edge_robot_arm/simulation/mujoco/camera.py"
source=(parent/camera).read_text()
needle="        valid = np.isfinite(depth) & (depth > 0) & (depth < 10.0)"
assert source.count(needle)==1
source=source.replace(needle, '        tick = round(float(data.time)*240)\n        staged = depth.copy() if tick in (1776,1784) else None\n'+needle)
needle="        # MuJoCo camera:"
assert source.count(needle)==1
source=source.replace(needle, """        if staged is not None:
            from pathlib import Path
            folder = Path("""+repr(str((repo/plan["output"]).resolve()))+""")
            counter = getattr(self,"_stage_observations",0)
            with (folder/f"{tick}-{counter}.npz").open("xb") as fp:
                np.savez(fp, raw=staged, final=depth, valid=valid, rgb=rgb, time=data.time, noise_std_m=noise_std_m)
            self._stage_observations = counter + 1
"""+needle)
replacements[camera]=source.encode()
(repo/plan["output"]).mkdir()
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
