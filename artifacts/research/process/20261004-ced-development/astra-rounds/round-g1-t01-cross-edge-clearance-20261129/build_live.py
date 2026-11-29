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
plan = json.loads((here / "live-plan.json").read_bytes())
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
import ast
module=Path(plan["previous"]).read_text()
node,=[n for n in ast.parse(module).body if isinstance(n,ast.FunctionDef) and n.name=="candidate"]
fn=ast.get_source_segment(module,node).replace("step, omit=None","step, identity, geo, omit=None")
replay=(here/"replay.py").read_text()
node,=[n for n in ast.parse(replay).body if isinstance(n,ast.FunctionDef) and n.name=="recovered"]
recover=ast.get_source_segment(replay,node).replace("candidate(frame,marker,physics_step)","candidate(frame,marker,physics_step,identity,geometry)")
imports="""import sys
import linecache
import numpy as np
from scripts.graduation.g1_complete_cv_calibrate import axial
from scripts.graduation.g1_complete_cv_handoff_optics import _fit_plane,_pixels,_rays,_opposite_edges,CALIBRATION,rigid_pose
"""
replacements[stage+"g1_t01_cross_edge.py"]=(imports+"\n"+fn+"\n\n"+recover+"\n").encode()
raw=private/"batches"/plan["old_label"]/"cvfix-t01/instance"
data=(raw/"local-clearance.json").read_bytes()
assert digest(data)==json.loads((raw/"local-clearance-seal.json").read_bytes())["local_clearance_sha256"]
row=json.loads(data)["rows"][-1]
assert row["physics_step"]==2672 and row["reason"]=="unqualified_current_payload_relation"
packet=dict(target=row["target_xyz"],robot={k:row["robot"][k] for k in ("joint_positions_rad","joint_velocities_rad_s","camera_finger_positions_m","camera_joint_positions_rad","native_last_command_seq")})
replacements[stage+"g1_t01_cross_edge_packet.json"]=(json.dumps(packet,sort_keys=True,indent=2)+"\n").encode()
pos=text.index("            status = self.certificate.check(")
end=text.index("        finally:",pos)
guard="""            from contextlib import nullcontext
            from unittest.mock import patch
            if (skill,phase,robot["physics_step"])==("LIFT","FEEDBACK",2672):
                from scripts.graduation.g1_t01_cross_edge import recovered
                packet=read(Path(__file__).with_name("g1_t01_cross_edge_packet.json"))
                trials.require(target==packet["target"] and all(robot[k]==v for k,v in packet["robot"].items()),"cross-edge observation state differs")
                observation_scope=patch("scripts.graduation.g1_complete_cv_clearance.rigid_pose",recovered)
            else:
                observation_scope=nullcontext()
            with observation_scope:
"""
replacements[worker]=(text[:pos]+guard+"".join("    "+l for l in text[pos:end].splitlines(True))+text[end:]).encode()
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
