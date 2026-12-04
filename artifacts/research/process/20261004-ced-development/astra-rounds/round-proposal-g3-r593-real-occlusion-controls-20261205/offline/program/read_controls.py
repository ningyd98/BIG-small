"""Separate the opaque capture payload and evaluate it against original instances."""

from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
import shutil
from unittest.mock import patch

import numpy as np

from support_geometry import digest, load, ray_box, rays, read_observation, save


def verify_case(output: Path, registration: dict, terminal_row: dict):
    folder = output / registration["id"]
    term = load(folder / "terminal.json")
    assert digest((folder / "terminal.json").read_bytes()) == terminal_row["terminal_sha256"]
    assert term["registered_case"] == registration
    assert term["physics_steps"] == 120 and term["shutter_count"] == 1
    assert term["commands"] == term["faults"] == 0
    assert term["bytes"] <= 536870912 and "llvmpipe" in term["renderer"]["renderer"]
    assert term["model"]["runtime"]["sensor_noise_std_m"] == 0.001
    assert term["model"]["spec_xml_sha256"] == registration["compiled_xml_sha256"]
    for name, expected in term["files"].items():
        assert digest((folder / "original" / name).read_bytes()) == expected
    folder = folder / "original"
    meta = load(folder / "observation.json")
    assert len(meta["pass_state_hashes"]) == 3 and len(set(meta["pass_state_hashes"])) == 1
    assert meta["checksum_sha256"] == term["frame_checksum_sha256"]
    assert meta["episode_id"] == term["state"]["episode_id"]
    return folder, term, meta


def inputs(originals: Path, registry: Path) -> list:
    document = load(registry / "manifest.json")
    status = load(originals / "terminal.json")
    assert digest((registry / "manifest.json").read_bytes()) == status["registered_manifest_sha256"]
    assert status["formal_slots"] == status["commands"] == status["cloud_requests"] == 0
    assert len(document["cases"]) == len(status["cases"]) == 9
    return [
        (case, *verify_case(originals, case, row))
        for case, row in zip(document["cases"], status["cases"], strict=True)
    ]


def prepare_blind(originals: Path, registry: Path, target: Path):
    sources = inputs(originals, registry)
    target.mkdir()
    blind_cases = []
    for case, folder, _, meta in sorted(sources, key=lambda row: row[0]["id"]):
        token = case["id"]
        leaf = target / token
        leaf.mkdir()
        values = {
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
        values.update(frame_id=token, episode_id="blind-" + token, scene_id="blind")
        save(leaf / "observation.json", values)
        for original, name in (
            ("rgb.png", "rgb.png"),
            ("depth.f32", "depth.f32"),
            ("valid_mask.u8", "mask.u8"),
        ):
            shutil.copyfile(folder / original, leaf / name)
        now = datetime.fromisoformat(meta["captured_at"]) + timedelta(milliseconds=100)
        blind_cases.append(
            dict(
                id=token,
                evaluation_at=now.isoformat(),
                hashes={path.name: digest(path.read_bytes()) for path in sorted(leaf.iterdir())},
            )
        )
    save(
        target / "manifest.json",
        dict(
            rule=dict(
                empirical_scales=[1.0, 2.0, 4.0],
                diagnostic_separation_m=0.01,
                max_age_s=5.0,
                formal_bound_required=True,
            ),
            cases=blind_cases,
        ),
    )


def archived_legacy(observation, geometry):
    from cloud_edge_robot_arm.research.native_collection_grounding import (
        bootstrap_collection_tracker,
    )
    from cloud_edge_robot_arm.vision import tracking

    class ReplayClock(datetime):
        @classmethod
        def now(cls, tz=None):
            return observation.captured_at + timedelta(milliseconds=100)

    with patch.object(tracking, "datetime", ReplayClock):
        try:
            bootstrap_collection_tracker(observation, geometry)
        except ValueError as error:
            return dict(decision="REFUSED", reason=str(error))
    return dict(decision="CLEARED", reason=None)


def score(originals: Path, registry: Path, sealed: Path, blind: Path, result: Path):
    from cloud_edge_robot_arm.research.native_r593_action_collection import (
        CONFIG,
        ROOT,
        build_r593_action_protocol,
    )

    rows = {row["id"]: row for row in load(sealed)["rows"]}
    cases = {item["id"]: item for item in load(blind / "manifest.json")["cases"]}
    assert len(rows) == len(cases) == 9
    assert digest((blind / "manifest.json").read_bytes()) == load(sealed)["manifest_sha256"]
    geometry = build_r593_action_protocol(ROOT / CONFIG)["geometry"]
    shapes = defaultdict(list)
    scenes = []
    for case, folder, term, meta in inputs(originals, registry):
        token = case["id"]
        row = rows[token]
        compare = read_observation(blind / token, cases[token]["hashes"])
        assert digest((folder / "rgb.png").read_bytes()) == cases[token]["hashes"]["rgb.png"]
        assert digest((folder / "depth.f32").read_bytes()) == cases[token]["hashes"]["depth.f32"]
        assert digest((folder / "valid_mask.u8").read_bytes()) == cases[token]["hashes"]["mask.u8"]
        assert all(
            meta[key] == compare.model_dump(mode="json")[key]
            for key in ("height", "width", "camera_to_world", "intrinsics", "calibration_version")
        )
        dimensions = meta["height"], meta["width"]
        ids = np.frombuffer((folder / "instance_geom_ids.i32").read_bytes(), dtype="<i4").reshape(
            dimensions
        )
        names = {name: int(key) for key, name in meta["instance_labels"].items()}
        same_target = ids == names["object_geom"]
        seen_marker = sum(
            int(np.count_nonzero(ids == value))
            for name, value in names.items()
            if name.startswith("pose_marker_outboard_v3_")
        )
        panel = ids == names.get("diagnostic_front_panel", -999999)
        camera = np.asarray(meta["camera_to_world"]).reshape(4, 4)
        state = term["state"]
        projected, target_z, _ = ray_box(
            camera[:3, 3],
            rays(*dimensions, meta["intrinsics"], camera),
            np.asarray(state["object_geom_position_m"]),
            np.asarray(state["object_geom_rotation_row_major"]).reshape(3, 3),
            np.asarray(state["object_half_extent_m"]),
        )
        assert not np.any(same_target & ~projected)
        covered = panel & projected
        unexplained = projected & ~same_target & ~panel
        depth = np.frombuffer((folder / "depth.f32").read_bytes(), dtype="<f4").reshape(dimensions)
        deltas = target_z[covered] - depth[covered]
        condition = case["condition"]
        effective = (
            not unexplained.any()
            and seen_marker > 0
            and (
                (condition == "CLEAR" and not covered.any())
                or (condition == "EDGE" and covered.any() and (panel & ~projected).any())
                or (condition == "INTERIOR" and covered.any() and not (panel & ~projected).any())
            )
        )
        shapes[case["group"]].append(
            {key: value for key, value in state.items() if key != "episode_id"}
        )
        scenes.append(
            dict(
                id=token,
                layout=case["group"],
                condition=condition,
                effective=bool(effective),
                projected_object_pixels=int(projected.sum()),
                actual_object_pixels=int(same_target.sum()),
                foreground_overlap_px=int(covered.sum()),
                foreground_outside_px=int((panel & ~projected).sum()),
                nonpanel_hidden_object_px=int(unexplained.sum()),
                marker_visible_px=seen_marker,
                measured_separation_mm=(
                    dict(
                        min=1000 * float(deltas.min()),
                        median=1000 * float(np.median(deltas)),
                        max=1000 * float(deltas.max()),
                    )
                    if len(deltas)
                    else None
                ),
                legacy=archived_legacy(compare, geometry),
                continuous=row,
                source_sha256=term["frame_checksum_sha256"],
            )
        )
    assert all(
        len(values) == 3 and values[0] == values[1] == values[2] for values in shapes.values()
    )
    clear = [row for row in scenes if row["condition"] == "CLEAR" and row["effective"]]
    blocked = [row for row in scenes if row["condition"] != "CLEAR" and row["effective"]]
    save(
        result,
        dict(
            hypothesis="no qualified separation of real clear and real occluded r593 at a single frame",
            cases=scenes,
            clear_controls=len(clear),
            real_occlusion_controls=len(blocked),
            matched_state_groups=len(shapes),
            geometric_ancestor_count=1,
            legacy_clear_granted=sum(row["legacy"]["decision"] == "CLEARED" for row in clear),
            legacy_occlusion_granted=sum(row["legacy"]["decision"] == "CLEARED" for row in blocked),
            continuous_clear_granted=sum(
                row["continuous"]["verdict"] == "DEVELOPMENT_SUPPORTED" for row in clear
            ),
            continuous_occlusion_granted=sum(
                row["continuous"]["verdict"] == "DEVELOPMENT_SUPPORTED" for row in blocked
            ),
            formal_groups=0,
            commands=0,
            cloud_requests=0,
        ),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--originals", type=Path, required=True)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--blind", type=Path, required=True)
    parser.add_argument("--sealed", type=Path)
    parser.add_argument("--score", type=Path)
    args = parser.parse_args()
    if args.sealed and args.score:
        score(args.originals, args.registry, args.sealed, args.blind, args.score)
    else:
        assert args.sealed is None and args.score is None
        prepare_blind(args.originals, args.registry, args.blind)
