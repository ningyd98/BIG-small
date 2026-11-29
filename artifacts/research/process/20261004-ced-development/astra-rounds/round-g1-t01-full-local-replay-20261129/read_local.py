"""Replay the archived owner inputs in acquisition order against the current local checker."""
import hashlib
import json
import sys
from pathlib import Path
from time import perf_counter_ns

from scripts.graduation.g1_complete_cv_clearance import LocalClearance, _DOWNWARD
from scripts.graduation.g1_complete_cv_optical_identity import bind_allocation
from scripts.graduation.g1_visibility_trials import device

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "round-g1-t01-lift55-optical-first-stop-20261126"))
import first_stop_readback as arc

for file, digest in arc.read(here / "plan.json")["inputs"].items():
    assert arc.sha(Path(file)) == digest, file
a, seal, _, _ = arc.bound_sources()
raw = arc.RAW
receipt = arc.read(raw / "receipt.json")
vision_seal = arc.read(raw / "online-vision-seal.json")
assert vision_seal["acquisition_sha256"] == receipt["capture_sha256"]
markers = arc.pinned(raw / "online-vision.json", vision_seal["online_vision_sha256"])["frames"]
local = arc.read(raw / "local-clearance.json")
index = arc.pinned(raw / "pixel-index.json", seal["index_sha256"])
indexed = {x["frame_id"]: x for x in index["frames"]}
assert len(indexed) == len(index["frames"])
geom = a["geometry"]
asset = Path(geom["asset_path"])
base = raw.parents[3] / "builds" / a["runtime_build_sha256"] / "runtime-source"
scene, episode = arc.native_reset_ids(arc.pinned(raw / "reset-observed.json", receipt["reset_sha256"]),
                                      a["case"]["scene_id"], receipt["physical_reset"]["episode_id"])
binding = bind_allocation((raw.parent / "allocation.json").read_bytes(),
                          allocation_sha256=receipt["allocation_sha256"], generation_sha256=arc.sha(base / "runtime-build.json"),
                          calibration_sha256=arc.sha(arc.CALIBRATION / "manifest.json"), asset_sha256=arc.sha(asset),
                          reset_scene_id=scene, reset_episode_id=episode)
passives = {x["frame_id"]: x for x in local["passive_payload_samples"]}
status_log = []
out = dict(compared=0, passive=0, selected={}, historical_marker_source="sealed online measurement",
           new_exposures=0, physics_steps=0)
with device(Path("experiments/results/g1-visibility-pose-repair-20261124")):
    gate = LocalClearance(geom, asset, arc.CALIBRATION, calibration_sha256=a["calibration_sha256"],
                          isolated_scene=True, optical_identity=binding)
    try:
        for row in local["rows"]:
            step, phase, fid = row["physics_step"], row["phase"], row["frame_id"]
            started = perf_counter_ns()
            frame = arc.frame_from_row(raw, indexed[fid], episode, scene, geom)
            marker = markers[fid]["measurement"]
            assert marker["checksum"] == frame.checksum_sha256 == row["checksum_sha256"]
            load_ms = (perf_counter_ns()-started)/1e6
            if fid in passives:
                prior = passives.pop(fid)
                skill, label = prior["label"].split("/")
                observed = gate.observe_payload_frame(frame, marker, prior["robot"], skill, label)
                assert observed == prior["evidence"]
                out["passive"] += 1
            started = perf_counter_ns()
            result = gate.check(frame, marker, row["robot"], row["skill"], row["target_xyz"], _DOWNWARD,
                                phase="PRE" if phase == "STATIC_SELECTION" else phase)
            elapsed = (perf_counter_ns()-started)/1e6
            original = row["evidence"]
            checks = {k: result.get(k) == original.get(k) for k in
                      ("status", "reason", "depth", "payload_observation", "source_table_support")}
            status_log.append([step, fid, phase, result["status"], result["reason"], checks])
            if not all(checks.values()):
                out["first_difference"] = dict(step=step, phase=phase, checks=checks,
                                               original=original["reason"], current=result["reason"])
                break
            out["compared"] += 1
            if step in (1840,1848) and phase=="FEEDBACK":
                out["selected"][step] = dict(archived_frame_read_ms=load_ms, local_wall_ms=elapsed,
                   original_capture_to_result_ms=row["capture_through_gate_ms"], original_local_ms=original["check_ms"],
                   verdict=result["status"], reason=result["reason"], unknown_uv=result["depth"]["unmatched_pixels_uv"])
    finally:
        gate.close()
out["history_sha256"] = hashlib.sha256(json.dumps(status_log,sort_keys=True).encode()).hexdigest()
out["exact_replay"] = not passives and out["compared"] == len(local["rows"])
print(json.dumps(out, indent=2))
