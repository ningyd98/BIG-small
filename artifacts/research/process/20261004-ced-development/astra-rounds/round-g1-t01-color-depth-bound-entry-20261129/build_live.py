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
source = Path(plan["packet"])
packet = json.loads(source.read_bytes())["packet"]
observed = next(Path(p) for p in plan["inputs"] if p.endswith("lift-qualification-trace.json"))
actual = json.loads(observed.read_bytes())["frames"][0]["state"]
assert digest(observed.read_bytes()) == packet["source_sha256"]
assert actual["physics_step"] == packet["step"] == 1504
entry_name = stage+"g1_t01_fixed_solver_entry.json"
packet["native_entry_state"] = actual
replacements[entry_name] = (json.dumps(packet,sort_keys=True,indent=2)+"\n").encode()
guard = '            for field in ARM_PACKET_FIELDS:'
assert text.count(guard) == 1
text = text.replace(guard,'            if self.frames[-1]["state"] != self.entry["native_entry_state"]:\n                raise ValueError("native LIFT state differs from sealed PRE")\n'+guard)
replacements[trace] = text.replace(plan["old_label"],plan["label"]).encode()
issue = stage+"g1_complete_trials.py"
text = (parent/issue).read_text()
assert text.count(plan["old_label"]) == 1
replacements[issue] = text.replace(plan["old_label"],plan["label"]).encode()
worker = stage+"g1_complete_worker.py"
text = (parent/worker).read_text()
i,j=text.index('        bank = self.certificate.payload_gate.data["LIFT"]'),text.index('        status = self.certificate.check(')
text=text[:i]+text[j:]
i,j=text.index('        if witnessed:'),text.index('        if skill == "LIFT" and phase')
replacements[worker]=(text[:i]+text[j:]).encode()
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
