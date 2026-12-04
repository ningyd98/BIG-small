"""Copy only RGB-D to the blinded lane, while retaining source bindings for scoring."""

import hashlib
import json
from datetime import datetime, timedelta
from pathlib import Path
import shutil
import sys

base = Path(sys.argv[1])
project = Path("/home/ningyd/文档/ChatGPT/BIGsmall")
cache = project / "cache/research/proposal-all-tests-sol62-20261130"


def read(path):
    return json.loads(path.read_bytes())


def h(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    with path.open("x") as stream:
        json.dump(value, stream, sort_keys=True, indent=2)
        stream.write("\n")


motion = cache / "g3-marked-family-target-motion-02"
static = cache / "g3-marked-family-passive-collection-01"
cam = read(motion / "registration.json")
setup = {
    "camera": cam["camera"],
    "marker": cam["marker"],
    "marker_in_object_m": [0.0, 0.1, 0.03505],
    "object_half_extent_m": [0.035] * 3,
    "nominal_gaussian_sd_m": 0.001,
}
manifest = []
for label, mode, root in (
    ("passive-21", "passive", static),
    ("target-motion-601", "motion", motion),
):
    terminal = read(root / "session/terminal.json")
    manifest.append(
        dict(
            label=label,
            mode=mode,
            root=str(root),
            renderer="llvmpipe",
            ancestor="r593-parent-motion-and-passive",
            registration_sha256=h(root / "registration.json"),
            **{name: h(root / "session" / name) for name in ("physics.jsonl", "frames.jsonl")},
        )
    )
write(
    base / "fit-in/manifest.json",
    dict(
        setup=setup,
        fit_series=manifest,
        excluded_series=[
            dict(series="hardware-renderer-601", why="NVIDIA vs llvmpipe renderer"),
            dict(
                series="r593-yaw-011-held-examples", why="development evaluation domain, unseen yaw"
            ),
        ],
    ),
)

rounds = project / "artifacts/research/process/20261004-ced-development/astra-rounds"
previous = Path("/tmp/bigsmall-abc-stage-isolation-20261203")
plan = read(previous / "astra/plan.json")
prior = read(previous / "audit-02.json")
older_cases = [
    c for c in plan["cases"] if "historical independent no-model render control" == c["source"]
]
old_run = cache / "g3-r593-workbench-reset-20261205/attempt-03"
exec_receipt = read(old_run / "execution.json")
work_frame = (old_run / "application" / exec_receipt["job_artifacts"]["r593_reset"]).parent
actual = Path("/tmp/bigsmall-r593-contour-diagnostic.FLWpZL")
cases = [
    dict(
        root=actual / "frame",
        label="original-120",
        kind="CLEAR_ORIGINAL",
        truth=actual / "projection.json",
    ),
    dict(
        root=work_frame,
        label="original-0",
        kind="CLEAR_WITH_ORIGINAL_INSTANCE",
        truth=work_frame / "r593-reset.json",
    ),
]
for item in older_cases:
    folder = Path(item["root"])
    result = read(folder / "result.json")
    derived = [row for row in prior["rows"] if row["case"] == item["id"]]
    assert len(derived) == 1
    assert result["occluder_instance_pixels_offline_only"] == item["observed_occluder_pixels"]
    assert h(folder / "rgb.png") == result["rgb_sha256"]
    assert derived[0]["A"]["first_unrecovered_result"] == result["reason"]
    cases.append(
        dict(
            root=folder,
            label=item["id"],
            kind="REAL_OCCLUSION_DIFFERENT_CAMERA",
            truth=folder / "result.json",
            occluder_pixels=item["observed_occluder_pixels"],
            legacy_rejection=derived[0]["B"]["first_unrecovered_result"],
        )
    )
cases += [
    dict(
        root=actual / "frame",
        label="calibration-change",
        kind="DERIVED_WRONG_CALIBRATION",
        patch_calibration=True,
    ),
    dict(root=actual / "frame", label="age-change", kind="DERIVED_STALE", stale=True),
]

# Fixed diagnostic sensitivity, selected before the readers run. It grants no clearance.
rule = dict(
    empirical_scales=[1.0, 2.0, 4.0],
    diagnostic_separation_m=0.01,
    max_age_s=5.0,
    formal_bound_required=True,
)
blinded = []
labels = []
for n, case in enumerate(cases, 1):
    token = f"case-{n:02d}"
    root = case["root"]
    leaf = base / "blind-in" / token
    leaf.mkdir()
    meta = read(root / "observation.json")
    filtered = {
        key: meta[key]
        for key in (
            "calibration_version",
            "camera_to_world",
            "captured_at",
            "depth_convention",
            "height",
            "intrinsics",
            "sim_time_s",
            "source",
            "width",
        )
    }
    filtered.update(frame_id=token, episode_id="blind-" + token, scene_id="blind")
    if case.get("patch_calibration"):
        filtered["calibration_version"] = "unregistered"
    write(leaf / "observation.json", filtered)
    shutil.copyfile(root / "rgb.png", leaf / "rgb.png")
    shutil.copyfile(root / "depth.f32", leaf / "depth.f32")
    shutil.copyfile(root / "valid_mask.u8", leaf / "mask.u8")
    now = datetime.fromisoformat(meta["captured_at"]) + timedelta(
        seconds=6 if case.get("stale") else 0.1
    )
    payload = dict(
        id=token,
        evaluation_at=now.isoformat(),
        hashes={path.name: h(path) for path in sorted(leaf.iterdir())},
    )
    blinded.append(payload)
    label = {
        k: case[k] for k in ("label", "kind", "occluder_pixels", "legacy_rejection") if k in case
    }
    label.update(
        id=token,
        original_frame_sha256=meta["checksum_sha256"],
        original_observation_metadata_sha256=h(root / "observation.json"),
        original_rgb_sha256=h(root / "rgb.png"),
    )
    if "truth" in case:
        label["original_truth_sha256"] = h(case["truth"])
    if case["kind"] == "CLEAR_ORIGINAL":
        data = read(case["truth"])
        assert data["projected_missing_instance"] == data["projected_foreground_blockers"] == {}
        label.update(
            projected_pixels=data["projected_target_pixels"],
            independent_instance_pixels=data["labelled_target_pixels"],
        )
    if case["kind"] == "CLEAR_WITH_ORIGINAL_INSTANCE":
        # Score-time copy, not a blind input.
        score_folder = base / "score-in" / token
        score_folder.mkdir()
        for name in ("instance_geom_ids.i32", "observation.json", "r593-reset.json"):
            shutil.copyfile(root / name, score_folder / name)
    labels.append(label)
write(base / "blind-in/manifest.json", dict(rule=rule, cases=blinded))
write(
    base / "score-in/labels.json",
    dict(cases=labels, previous_audit_sha256=h(previous / "audit-02.json")),
)
write(base / "score-in/shuffled-labels.json", dict(cases=list(reversed(labels))))
