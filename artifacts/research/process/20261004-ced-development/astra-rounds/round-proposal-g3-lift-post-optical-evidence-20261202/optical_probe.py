"""Replay the original pixel gate before separately inspecting simulator labels."""

import base64
import hashlib
import json
import shutil
import sys
from collections import Counter
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
WORKTREE = ROOT / "cache/worktrees/harness-candidate-v10-phase2-20261121"
ORIGINAL = WORKTREE / "experiments/results/phase-v10-formal-20261122/originals"
REGISTRATION = (
    WORKTREE
    / "artifacts/research/process/20261004-ced-development/astra-rounds"
    / "round-v10-phase5-20261122/registration/protocol.json"
)
ARCHIVE = ROOT / "cache/local-verification/round-v10-phase7-20261123.0z38LJs5/source-v10"
FRAMES = (123, 7028, 11107, 11108, 11109)
ENCODINGS = {
    "rgb_png_base64": "rgb.png",
    "depth_float32_base64": "depth.f32",
    "valid_mask_base64": "mask.u8",
}


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write(path, record):
    with path.open("x") as stream:
        json.dump(record, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


def pixels_by_component(mask):
    width = mask.shape[1]
    height = mask.shape[0]
    pending = set(map(int, np.flatnonzero(mask)))
    groups = []
    while pending:
        seed = min(pending)
        pending.remove(seed)
        queue = [seed]
        group = []
        while queue:
            pixel = queue.pop()
            group.append(pixel)
            y, x = divmod(pixel, width)
            for row in range(max(0, y - 1), min(height, y + 2)):
                for col in range(max(0, x - 1), min(width, x + 2)):
                    neighbour = row * width + col
                    if neighbour in pending:
                        pending.remove(neighbour)
                        queue.append(neighbour)
        groups.append(sorted(group))
    return groups


def qualification(groups):
    supported = sum(len(group) >= 8 for group in groups)
    if not groups:
        return "EMPTY", "target_missing"
    if not supported:
        return "BELOW_AREA_GATE", "target_missing"
    if supported > 1:
        return "AMBIGUOUS", "color_identity_ambiguous"
    return "UNIQUE", None


def verified(path, inventory):
    item = inventory[path]
    file = ORIGINAL / path
    assert not file.is_symlink()
    assert file.stat().st_size == item["bytes"] and sha(file) == item["sha256"], path
    return file


def protocol_identity(path, expected_file_sha, protocol, binding, startup, digest):
    file_sha, content_sha = sha(path), digest(protocol)
    generation = digest(protocol["source_hashes"])
    assert file_sha == expected_file_sha
    assert content_sha == binding["protocol_sha256"] == startup["protocol_sha256"]
    assert generation == protocol["source_generation"] == binding["source_generation"]
    return {"file_sha256": file_sha, "content_sha256": content_sha, "source_generation": generation}


def check_bootstrap_reference(registered, timeline, clock, evidence, field, meta, digest):
    reference = evidence["source_reference"]
    name = reference["acquisition_id"]
    assert registered[field] == clock["acquisition"] == reference
    assert timeline[evidence["timeline_member"]]["acquisition"] == reference
    assert digest == reference["sha256"]
    assert clock["purpose"] == evidence["clock_purpose"]
    assert clock["step_id"] is None and clock["index"] is None
    frame = meta["frame"]
    assert frame["acquisition_id"] == name
    assert meta["capture_source"]["operation_id"] == evidence["operation"]
    assert meta["capture_source"]["physics_step"] == evidence["step"]
    payload = frame["observation_payload"]
    assert clock["observation_id"] == payload["observation_id"] == evidence["observation_id"]
    assert clock["checksum_sha256"] == payload["checksum_sha256"] == evidence["checksum_sha256"]
    assert datetime.fromisoformat(payload["captured_at"]) == datetime.fromisoformat(
        evidence["captured_at"]
    )
    for moment in ("before", "after"):
        use = clock[f"consumption_{moment}"]
        assert use["acquisition_id"] == name and use["step"] == evidence[f"clock_{moment}_step"]


def prepare(out):
    pins = read(HERE / "plan.json")["inputs_sha256"]
    assert all(sha(ROOT / name) == digest for name, digest in pins.items())
    sys.path.insert(0, str(ARCHIVE / "src"))
    from cloud_edge_robot_arm.research import native_calibration_collection as original

    reader = Path(original.__file__)
    assert reader == ARCHIVE / "src/cloud_edge_robot_arm/research/native_calibration_collection.py"
    assert sha(reader) == pins[reader.relative_to(ROOT).as_posix()]
    protocol = original.read_protocol(REGISTRATION.parent, current_sources=False)
    sources = protocol["source_hashes"]
    assert len(sources) == 456
    assert all(sha(ARCHIVE / name) == digest for name, digest in sources.items())
    binding = read(ORIGINAL / "source-binding.json")
    identity = protocol_identity(
        REGISTRATION,
        pins[REGISTRATION.relative_to(ROOT).as_posix()],
        protocol,
        binding,
        read(ORIGINAL.parent / "startup.json"),
        original.digest,
    )
    print(json.dumps(identity, sort_keys=True))
    geometry = binding["geometry"]
    assert geometry == protocol["geometry"]
    assert sha(ARCHIVE / geometry["asset_path"]) == binding["asset_sha256"]
    inventory = read(ORIGINAL / "inventory.json")["files"]
    assert len(inventory) == 55583
    partial = read(verified("partial-originals.json", inventory))
    assert partial["source_hashes"] == sources
    selected = partial["decisions"][-1]
    decisions = selected["inputs"]
    capture = decisions["capture"]
    assert (decisions["skill"], decisions["phase"], capture["step"]) == ("LIFT", "POST", 6240)
    assert capture["acquisition_id"] == "acquisition-11109"
    clock = decisions["tracker_clock"]
    assert clock["acquisition"]["acquisition_id"] == capture["acquisition_id"]
    timeline = read(verified("registration-timeline.json", inventory))
    registered = read(verified("registered-tracker-bootstrap.json", inventory))
    active_reference = timeline["active_tracker_reference_acquisition_id"]
    assert active_reference == "acquisition-124"
    assert timeline["tracker_transition"] == "BOOTSTRAP_TO_DISPATCH_BEFORE_FIRST_ACTION"
    assert timeline["step_before"] == timeline["step_after"] == 120
    review = read(
        HERE.parent / "round-proposal-g3-lift-optical-bootstrap-binding-20261202/plan.json"
    )
    references = review["bindings"]
    for field in ("compiler_reference_acquisition", "acquisition"):
        evidence = references[field]
        clock_path = verified(f"tracker-clock/{evidence['timeline_member']}.json", inventory)
        ref = verified(evidence["source_reference"]["path"], inventory)
        check_bootstrap_reference(
            registered, timeline, read(clock_path), evidence, field, read(ref), sha(ref)
        )
    out.mkdir(mode=0o700)
    for index in (*FRAMES, 124):
        stem = f"frames/acquisition-{index}"
        meta = read(verified(f"{stem}/source-frame.json", inventory))
        path = out / f"acquisition-{index}"
        path.mkdir(mode=0o700)
        frame = meta["frame"]
        assert frame["acquisition_id"] == path.name
        assert len(set(frame["pass_state_hashes"])) == 1
        assert len(frame["pass_state_hashes"]) == meta["pass_count"]
        assert meta["encoded_fields"] == {key: f"{stem}/{n}" for key, n in ENCODINGS.items()}
        for name in ENCODINGS.values():
            src = verified(f"{stem}/{name}", inventory)
            assert frame["file_hashes"][f"{stem}/{name}"] == sha(src)
            shutil.copyfile(src, path / name)
        payload = frame["observation_payload"]
        assert payload["depth_convention"] == "optical_z_m"
        assert all(payload[key] == value for key, value in geometry["camera"].items())
        write(
            path / "projection.json",
            {
                "payload": payload,
                "role": meta["capture_source"]["role"],
                "step": meta["capture_source"]["physics_step"],
                "operation": meta["capture_source"]["operation_id"],
                "state_sha256": frame["pass_state_hashes"][0],
            },
        )
    assert sha(out / "acquisition-123/rgb.png") == sha(out / "acquisition-124/rgb.png")
    assert (
        clock["checksum_sha256"]
        == read(out / "acquisition-11109/projection.json")["payload"]["checksum_sha256"]
    )
    assert all(capture[k]["domain"] == capture["capture"]["domain"] for k in ("consumed",))
    # Project only observation metadata, actual timing and nonlabelled robot feedback.
    allowed_names = {"object_lifted", "object_stable"}
    specs = [item for item in decisions["conditions"] if item["name"] in allowed_names]
    assert {item["name"] for item in specs} == allowed_names
    write(
        out / "scope.json",
        {
            "geometry": geometry,
            "source_generation": binding["source_generation"],
            "original_assigned": binding["assignment_id"],
            "active_reference": active_reference,
            "bootstrap_references": references,
            "tracker_evaluated_at": clock["evaluated_at"],
            "decision_evaluated_at": decisions["evaluation_at"],
            "boottime_intervals": {
                k: [capture[k]["lower_ns"], capture[k]["upper_ns"]] for k in ("capture", "consumed")
            },
            "condition_specs": specs,
            "robot_state": decisions["robot_state"],
        },
    )


def load_observation(directory, cls):
    payload = read(directory / "projection.json")["payload"]
    return cls.model_validate(
        payload
        | {
            key: base64.b64encode((directory / name).read_bytes()).decode("ascii")
            for key, name in ENCODINGS.items()
        }
    )


def component_detail(group, depth, pixels):
    y, x = np.divmod(group, depth.shape[1])
    values = depth[y, x]
    valid = values[(values > 0) & np.isfinite(values)]
    record = {
        "size": len(group),
        "bbox_xywh": [int(x.min()), int(y.min()), int(np.ptp(x)) + 1, int(np.ptp(y)) + 1],
        "centroid_xy": [float(x.mean()), float(y.mean())],
        "valid_depth": len(valid),
        "median_depth_m": float(np.median(valid)) if len(valid) else None,
    }
    return record | ({"pixels": group} if pixels else {})


def pixel_gates(rgb, template):
    color = template.astype(float)
    color /= max(float(color.sum()), 1.0)
    values = rgb.astype(float)
    chroma = values / np.maximum(values.sum(axis=2, keepdims=True), 1.0)
    return np.linalg.norm(chroma - color, axis=2) < 0.14, np.ptp(values, axis=2) > 30


def blind(projected, receipt):
    sys.path.insert(0, str(ARCHIVE / "src"))
    from cloud_edge_robot_arm.contracts import RobotState
    from cloud_edge_robot_arm.edge.evidence.conditions import (
        ConditionSpec,
        OnlineEvidenceSnapshot,
        evaluate_conditions,
    )
    from cloud_edge_robot_arm.research.native_collection_grounding import (
        collection_bootstrap_evidence,
    )
    from cloud_edge_robot_arm.vision.observations import RGBDObservation
    from cloud_edge_robot_arm.vision.pose_markers import PoseMarkerRegistration, detect_pose_marker
    from cloud_edge_robot_arm.vision.tracking import OpenCVTargetTracker, _rgb

    scope = read(projected / "scope.json")
    boot = load_observation(projected / "acquisition-123", RGBDObservation)
    active = load_observation(projected / scope["active_reference"], RGBDObservation)
    grounding = collection_bootstrap_evidence(active, scope["geometry"])
    other = collection_bootstrap_evidence(boot, scope["geometry"])
    assert tuple(grounding["original_pixel_target"]) == tuple(other["original_pixel_target"])
    ref = OpenCVTargetTracker._inspect_frozen_geometry(active, grounding, {})
    registration = PoseMarkerRegistration(**scope["geometry"]["pose_marker"])
    frames = {}
    for index in FRAMES:
        name = f"acquisition-{index}"
        directory = projected / name
        obs = load_observation(directory, RGBDObservation)
        projected_metadata = read(directory / "projection.json")
        rgb = cv2.cvtColor(
            cv2.imread(str(directory / "rgb.png"), cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB
        )
        assert np.array_equal(rgb, _rgb(obs))
        x, y = grounding["original_pixel_target"]
        template = _rgb(active)[y, x].astype(float)
        template /= max(float(template.sum()), 1.0)
        assert np.array_equal(template, ref.target_color)
        distance, intensity = pixel_gates(rgb, _rgb(active)[y, x])
        mask = distance & intensity
        independent = pixels_by_component(mask)
        count, labels, _, _ = cv2.connectedComponentsWithStats(
            mask.astype(np.uint8), connectivity=8
        )
        assert independent == sorted(np.flatnonzero(labels == i).tolist() for i in range(1, count))
        status, reason = qualification(independent)
        native_geometry, native_reason = ref._geometry(obs, ref.target_color, target=True)
        if reason is not None:
            assert native_geometry is None and native_reason == reason
        depth = np.fromfile(directory / "depth.f32", dtype="<f4").reshape(mask.shape)
        modes = {}
        for mode in ("NONE", "SUBPIX"):
            debug = {}
            marker = detect_pose_marker(
                obs, registration, corner_refinement=mode, diagnostics=debug
            )
            modes[mode] = {"status": marker.status, "reason": marker.reason, "diagnostics": debug}
        record = {
            "step": projected_metadata["step"],
            "role": projected_metadata["role"],
            "operation": projected_metadata["operation"],
            "observation_sha256": obs.checksum_sha256,
            "state_sha256": projected_metadata["state_sha256"],
            "status": status,
            "native_reason": native_reason,
            "marker": modes,
            "gates": {
                label: {
                    "pixels": int(mask.sum()),
                    "sha256": hashlib.sha256(mask.astype(np.uint8).tobytes()).hexdigest(),
                }
                for label, mask in (
                    ("distance", distance),
                    ("intensity", intensity),
                    ("intersection", mask),
                )
            },
            "components": [component_detail(group, depth, True) for group in independent],
        }
        if index == 11109:
            tracking_time = datetime.fromisoformat(scope["tracker_evaluated_at"])
            condition_time = datetime.fromisoformat(scope["decision_evaluated_at"])
            assert ref._binding_reason_at(obs, tracking_time) is None
            assert native_geometry is None and native_reason == "color_identity_ambiguous"
            specs = [ConditionSpec(**spec) for spec in scope["condition_specs"]]
            evidence = OnlineEvidenceSnapshot(
                obs,
                RobotState.model_validate(scope["robot_state"]),
                {
                    spec.name: {
                        "source": "rgbd_estimate",
                        "observation_id": obs.observation_id,
                        "target_id": spec.target_id,
                        "identity_confirmed": False,
                        "reasons": [native_reason],
                    }
                    for spec in specs
                },
            )
            record["verdicts"] = [
                asdict(verdict)
                for verdict in evaluate_conditions(specs, evidence, now=condition_time)
            ]
            record["tracker_age_s"] = (tracking_time - obs.captured_at).total_seconds()
            record["decision_age_s"] = (condition_time - obs.captured_at).total_seconds()
        frames[name] = record
    library = next(Path(cv2.__file__).parent.glob("cv2*.so"))
    write(
        receipt,
        {
            "frames": frames,
            "template_xy": grounding["original_pixel_target"],
            "template_rgb": _rgb(active)[y, x].tolist(),
            "cv2_version": cv2.__version__,
            "cv2_binary_sha256": sha(library),
            "cv2_build_sha256": hashlib.sha256(cv2.getBuildInformation().encode()).hexdigest(),
            "python": sys.version,
        },
    )


def visible_surfaces(projected, name, frame, inventory, template):
    base = f"frames/{name}"
    meta = read(verified(f"{base}/source-frame.json", inventory))
    shape = np.array(
        [meta["frame"]["observation_payload"][key] for key in ("height", "width")], dtype=int
    )
    rgb_file = verified(f"{base}/rgb.png", inventory)
    depth_file = verified(f"{base}/depth.f32", inventory)
    mask_file = verified(f"{base}/mask.u8", inventory)
    instance_file = verified(f"{base}/instances.i32", inventory)
    for file in (rgb_file, depth_file, mask_file):
        assert sha(file) == sha(projected / name / file.name)
    assert set(meta["frame"]["pass_state_hashes"]) == {frame["state_sha256"]}
    if not meta["instances_available"]:
        assert meta["pass_count"] == 2 and instance_file.stat().st_size == 0
        return {"instances": "UNAVAILABLE", "reason": "two_render_passes"}
    assert meta["pass_count"] == 3 and meta["instance_count"] == int(shape.prod())
    instances = np.fromfile(instance_file, dtype="<i4").reshape(shape)
    depth = np.fromfile(depth_file, dtype="<f4").reshape(shape)
    valid = np.fromfile(mask_file, dtype="u1").reshape(shape).astype(bool)
    assert np.array_equal(valid, np.isfinite(depth) & (depth > 0))
    rgb = cv2.cvtColor(cv2.imread(str(rgb_file), cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
    distance, intensity = pixel_gates(rgb, template)
    mask = distance & intensity
    assert pixels_by_component(mask) == [c["pixels"] for c in frame["components"]]
    assert (
        hashlib.sha256(mask.astype(np.uint8).tobytes()).hexdigest()
        == frame["gates"]["intersection"]["sha256"]
    )
    labels = {int(i): label for i, label in meta["instance_labels"].items()}
    assert sum(label == "object_geom" for label in labels.values()) == 1
    obj = instances == next(i for i, label in labels.items() if label == "object_geom")

    def label(i):
        return labels.get(int(i), f"unlabelled:{int(i)}")

    attribution = []
    combined = np.zeros_like(instances)
    for index, component in enumerate(frame["components"], start=1):
        coordinates = component["pixels"]
        combined.ravel()[coordinates] = index
        if len(coordinates) >= 8:
            attribution.append(
                {
                    "component": index,
                    "pixels": len(coordinates),
                    "surfaces": dict(Counter(map(label, instances.ravel()[coordinates]))),
                }
            )
    record = {
        "instances": "OFFLINE_NEAREST_SURFACE",
        "instances_sha256": sha(instance_file),
        "visible_object_pixels": int(obj.sum()),
        "visible_object_pixels_inside_color_gate": int((obj & mask).sum()),
        "visible_object_pixels_outside_color_gate": int((obj & ~mask).sum()),
        "all_visible_object_components": [
            component_detail(group, depth, False) for group in pixels_by_component(obj)
        ],
        "color_selected_object_components": [
            component_detail(group, depth, False) for group in pixels_by_component(obj & mask)
        ],
        "candidate_attribution": attribution,
    }
    if name == "acquisition-11109":
        included = [
            component["pixels"] for component in frame["components"] if component["size"] >= 8
        ]
        assert len(included) == 2 and len(attribution) == 2
        locations = np.concatenate(included)
        rows, cols = np.divmod(locations, mask.shape[1])
        roi = []
        for y in range(max(0, rows.min() - 1), min(mask.shape[0], rows.max() + 2)):
            for x in range(max(0, cols.min() - 1), min(mask.shape[1], cols.max() + 2)):
                roi.append(
                    {
                        "x": x,
                        "y": y,
                        "passes_distance": bool(distance[y, x]),
                        "passes_intensity": bool(intensity[y, x]),
                        "selected": bool(mask[y, x]),
                        "component": int(combined[y, x]),
                        "surface": label(instances[y, x]),
                        "optical_z_m": float(depth[y, x]) if valid[y, x] else None,
                    }
                )
        record["roi_plus_one_pixel"] = roi
        gap = [
            p
            for p in roi
            if cols.min() <= p["x"] <= cols.max()
            and max(included[0]) // mask.shape[1] < p["y"] < min(included[1]) // mask.shape[1]
        ]
        record["between_candidates"] = {
            "not_selected": sum(not pixel["selected"] for pixel in gap),
            "surfaces": dict(Counter(pixel["surface"] for pixel in gap)),
        }
    return record


def unblind(projected, first_receipt, second_receipt, receipt):
    assert first_receipt.read_bytes() == second_receipt.read_bytes()
    sealed = read(first_receipt)
    template = np.array(sealed["template_rgb"], dtype=np.uint8)
    inventory = read(ORIGINAL / "inventory.json")["files"]
    expected = read(verified("partial-originals.json", inventory))["decisions"][-1]
    expected_names = {"object_lifted", "object_stable"}
    original_verdicts = [
        v for v in expected["inputs"]["verdicts"] if v["condition_name"] in expected_names
    ]
    assert sealed["frames"]["acquisition-11109"]["verdicts"] == original_verdicts
    assert expected["decision"]["phase"] == "POST" and expected["decision_kind"] == "STOP"
    surfaces = {
        name: visible_surfaces(projected, name, frame, inventory, template)
        for name, frame in sealed["frames"].items()
    }
    assert (
        surfaces["acquisition-11109"]["instances_sha256"]
        == surfaces["acquisition-11107"]["instances_sha256"]
    )
    write(
        receipt,
        {
            "blind_receipt_sha256": sha(first_receipt),
            "original_decision": "STOP",
            "original_qualification": expected["decision"]["native_qualification"],
            "verdicts_match": True,
            "frame_surfaces": surfaces,
            "occlusion_causation": "UNKNOWN",
        },
    )


if __name__ == "__main__":
    operation, *paths = sys.argv[1:]
    {"prepare": prepare, "blind": blind, "unblind": unblind}[operation](*map(Path, paths))
