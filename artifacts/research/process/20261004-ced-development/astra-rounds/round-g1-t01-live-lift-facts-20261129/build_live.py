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
name=stage+"dynamic_vision.py"
text=(parent/name).read_text()
anchor="    def admission(self, obs, phase, contract, step, binding, started, clearance):"
assert text.count(anchor)==1
text=text.replace(anchor, "    def visual_facts(self, obs, state, phase, step):\n        return self.color.facts(obs,state)\n\n"+anchor)
old="obs, state, self.color.facts(obs, state), 1, 1"
assert text.count(old)==1
replacements[name]=text.replace(old,"obs, state, self.visual_facts(obs, state, phase, step), 1, 1").encode()
name=stage+"g1_complete_worker.py"
text=(parent/name).read_text()
assert text.count(anchor)==1
hook="""    def visual_facts(self, obs, state, phase, step):
        facts = super().visual_facts(obs, state, phase, step)
        if (step.skill.value,phase) != ("LIFT","POST"):
            return facts
        from scripts.graduation.g1_t01_lift_facts import derive
        try:
            extra, witness = derive(self, obs)
        except (ValueError, KeyError, TypeError, IndexError, StopIteration) as exc:
            self.action["development_lift_facts"] = {"unavailable": str(exc)}
            return facts
        updated = dict(facts)
        applied = []
        for key,item in extra.items():
            original = facts.get(key) or {}
            if type(original.get("value")) is not bool:
                updated[key] = item
                applied.append(key)
        self.action["development_lift_facts"] = dict(witness, applied=applied)
        return updated

"""
replacements[name]=text.replace(anchor,hook+anchor).encode()
replacements[stage+"g1_t01_lift_facts.py"]=(here/"lift_facts.py").read_bytes()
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
