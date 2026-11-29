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
amendment = json.loads((here/"startup-amendment.json").read_bytes())
assert hashlib.sha256((here/"plan.json").read_bytes()).hexdigest()==amendment["original_plan_sha256"]
plan["label"] = amendment["label"]
digest = lambda b: hashlib.sha256(b).hexdigest()
for name, expected in plan["inputs"].items():
    assert digest(Path(name).read_bytes()) == expected
private = repo / "experiments/results/g1-complete-cv-repair-20261125"
parent = private / "builds" / plan["parent"] / "runtime-source"
lock = json.loads((parent / "runtime-build.json").read_bytes())
stage = "scripts/graduation/"
replacements={}
def edit(name, before, after, count=1):
    source = replacements.get(name, (parent/name).read_bytes()).decode()
    assert source.count(before) == count, (name, before)
    replacements[name] = source.replace(before, after).encode()

cal = repo / plan["calibration"]
manifest = json.loads((cal/"manifest.json").read_bytes())
assert manifest["schema"] == "g1.controlled-workspace.color-calibration.v1"
candidate_id = manifest["primary_camera"]["calibration_version"]
assert candidate_id == "3aa995b5f0406d05"
for name in plan["inputs"]:
    if name.startswith(("src/",stage)):
        replacements[name] = Path(name).read_bytes()
camera = "src/cloud_edge_robot_arm/simulation/mujoco/camera.py"
old = (parent/camera).read_text()
budget = old[old.index("# Independent request budget"):old.index("class MuJoCoRGBDCamera")]
increment = old[old.index("        counts = _qualification_capture_counts.get()"):old.index("        captured_at =")]
edit(camera, "import hashlib", "from contextvars import ContextVar\nimport hashlib")
edit(camera, "class MuJoCoRGBDCamera:", budget+"class MuJoCoRGBDCamera:")
edit(camera, "        captured_at =", increment+"        captured_at =")
backend = "src/cloud_edge_robot_arm/simulation/mujoco/backend.py"
edit(backend, "height=self._config.camera_height,", "height=self._config.camera_height, depth_source=self._config.depth_source,",3)
asset = stage+"g1_dual_asset.py"
edit(asset, 'calibration_version=_sha(np.asarray(intrinsics + extrinsics, dtype="<f8").tobytes())[:16]',
     'calibration_version=_sha(np.asarray(intrinsics + extrinsics, dtype="<f8").tobytes() + b"\\x00mujoco-color-buffer-v1")[:16]')
ground = "src/cloud_edge_robot_arm/research/native_collection_grounding.py"
edit(ground, 'np.asarray(intrinsics + transform, dtype="<f8").tobytes()', 'np.asarray(intrinsics + transform, dtype="<f8").tobytes() + (b"\\x00mujoco-color-buffer-v1" if family.family_id == _g1_dual.FAMILY else b"")')
dual = stage+"g1_dual_trials.py"
edit(dual, "class RegisteredAssemblyBackend(TranslatedBackend):", """class RegisteredAssemblyBackend(TranslatedBackend):
    def initialize(self, config):
        from cloud_edge_robot_arm.simulation.config import DepthSource
        super().initialize(config.model_copy(update={"depth_source": DepthSource.COLOR_BUFFER}))
""")
worker = stage+"g1_complete_worker.py"
edit(worker, "                isolated_scene=isolated,", "                isolated_scene=isolated,\n                depth_source=cfg.depth_source,")
servo="src/cloud_edge_robot_arm/vision/servo.py"
edit(servo, "hashlib.sha256(raw).hexdigest()[:16]", 'hashlib.sha256(raw + b"\\x00mujoco-color-buffer-v1").hexdigest()[:16]')
edit(stage+"g1_lift55_qualification.py","train-t01-fixed-two-windows-01",plan["label"])
trials=stage+"g1_complete_trials.py"
edit(trials, "    calibration_path = calibration_path.resolve()", f"""    require(label == {plan['label']!r} and calibration == {digest((cal/'manifest.json').read_bytes())!r}, "unregistered candidate training identity")
    calibration_path = calibration_path.resolve()""")
edit(trials,"    geometry = asset.geometry_descriptor()", """    geometry = asset.geometry_descriptor()
    require(geometry["camera"] == pinned(calibration_path / "manifest.json", calibration)["primary_camera"], "candidate camera differs")""")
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
