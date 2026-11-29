"""Exercise the working-tree clearance constructor and archived source-support feedback."""
import json
import sys
from pathlib import Path

import numpy as np

from scripts.graduation.g1_complete_cv_clearance import LocalClearance

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "round-g1-source-stop-envelope-refit-20261126"))
import precheck_expansion as archive

manifest = archive.source("calibration/manifest.json")
reg = archive.read(manifest)
asset = Path(archive.PANDA)
guard = LocalClearance(
    {"camera": reg["primary_camera"], "pose_marker": {"marked_asset_sha256": reg["asset_sha256"]}},
    asset, manifest.parent, calibration_sha256=archive.sha(manifest), isolated_scene=True,
)
selector = guard.payload_gate.source_speed_class
eligible = [0.075, 0.15, 0.25]
assert [selector(s) for s in eligible] == list(map(str, eligible))
assert [selector(np.nextafter(s, np.inf)) for s in eligible] == ["0.15", "0.25", None]
assert selector(0.4) is None
old = archive.read(archive.source("runtime/scripts/graduation/g1_complete_cv_source_motion_profile.json"))
for key, (pad, _) in guard.payload_gate.source_classes.items():
    assert np.all(pad >= 1.25 * np.array(old["classes"][key]["world"]) + 0.0005)

views = {k: guard.maps[k] for k in archive.VIEWS}
rows = {}
for case in archive.PLAN["known"]:
    name, step = case["case"], case["tick"]
    frame, robot, evidence = archive.bind_grid(name, step) if name == "grid04" else archive.bind_t01(step)
    assert frame.frame_id == robot["frame_id"] == evidence["frame_id"]
    assert evidence["source_table_support"]["qualified"]
    result = archive.evaluate(guard.payload_gate, robot, evidence, views, None, None, None, None)
    predicate = result["predicate"]
    assert predicate["registered_source_speed_class"] == case["class"]
    assert predicate["reason"] == evidence["short_motion"]["reason"]
    assert result["minimum_best_view_m"][1] > 0
    rows[name] = dict(step=step, speed_class=case["class"], reason=predicate["reason"],
                      minimum_best_view_m=result["minimum_best_view_m"])
print(json.dumps(rows, indent=2, sort_keys=True))
