"""Measure each sealed RGB-D packet under its own reset identity."""
from collections import Counter
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path

from cloud_edge_robot_arm.vision.observations import RGBDObservation
from scripts.graduation.g1_complete_cv_handoff_optics import measured_pose, rigid_pose
from scripts.graduation.g1_complete_cv_optical_identity import bind_allocation

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


plan = read(HERE/"plan.json")
raw = Path(plan["output"])
seal = read(raw/"seal.json")
for name,digest in seal.items():
    assert sha(raw/name)==digest,name
attempt = read(raw/"attempt.json")
assert attempt == dict(plan_sha256=sha(HERE/"plan.json"),driver_sha256=sha(HERE/"capture.py"))
template, = [Path(n) for n in plan["inputs"] if n.endswith("/cvfix-t02/allocation.json")]
assert sha(template)==plan["inputs"][str(template)]
base = read(template)
gen = base["runtime_build_sha256"]
rt = Path(plan["runtime"]).parent.parent/gen/"runtime-source"
manifest = rt/"runtime-build.json"
assert sha(manifest)==gen
name = "scripts/graduation/g1_visibility_vision.py"
assert sha(rt/name)==read(manifest)["runtime_files_sha256"][name]
spec = importlib.util.spec_from_file_location("historical_marker",rt/name)
observer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(observer)
result = {}
seen = set()
for slot,cut in plan["cutoffs"].items():
    directory = raw/("frames-"+slot)
    ids = read(directory/"reset.json")
    assert ids["at"]==0 and ids["scene"]=="g1.continuous-payload/g1-lift-grid-"+slot
    allocation = base | dict(case=base["case"] | dict(scene_id=ids["scene"]))
    blob = json.dumps(allocation,sort_keys=True).encode()
    g = base["geometry"]
    identity = bind_allocation(blob,allocation_sha256=hashlib.sha256(blob).hexdigest(),
                 generation_sha256=gen,calibration_sha256=sha(Path(base["calibration_directory"])/"manifest.json"),
                 asset_sha256=sha(rt/g["asset_path"]),reset_scene_id=ids["scene"],reset_episode_id=ids["episode"])
    rows = []
    for offset in range(0,241,8):
        file = directory/f"{offset:03}.json.gz"
        assert seal[str(file.relative_to(raw))]==sha(file)
        frame = RGBDObservation.model_validate_json(gzip.decompress(file.read_bytes()))
        assert frame.frame_id not in seen
        seen.add(frame.frame_id)
        m = observer.measure_frame(frame,g)
        assert identity.matches(frame,m,g,cut+offset)
        pose = rigid_pose(frame,m,g,identity=identity,physics_step=cut+offset)
        assert not rigid_pose(frame,m,g,identity=identity,physics_step=cut+offset+8)
        assert not rigid_pose(frame,m | dict(episode_id="wrong"),g,identity=identity,physics_step=cut+offset)
        basic = pose or measured_pose(frame,m,g) or {}
        rows.append(dict(offset=offset,step=cut+offset,checksum=frame.checksum_sha256,
                    method=basic.get("method"),qualified=bool(pose),
                    center_m=pose["center_m"] if pose else None,
                    bound_m=pose["center_error_m"] if pose else None))
    result[slot]=dict(qualified=sum(r["qualified"] for r in rows),
                      first_rejection=next((r["offset"] for r in rows if not r["qualified"]),None),
                      methods=dict(Counter(str(r["method"]) for r in rows)),rows=rows)
print(json.dumps(dict(seal_sha256=sha(raw/"seal.json"),slots=result),sort_keys=True,indent=2))
