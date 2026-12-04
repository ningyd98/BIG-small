"""Join sealed diagnostic output to independently recorded geometry and instances."""

import argparse
import math
from pathlib import Path

import numpy as np

from marker_plane_blind import summary
from read_controls import inputs
from support_geometry import digest, load, ray_box, rays, save


def orientation_error(estimated, actual):
    def yaw(axes):
        return math.atan2(axes[1, 0], axes[0, 0])

    normal = float(np.clip(estimated[:, 2] @ actual[:, 2], -1, 1))
    delta = yaw(estimated) - yaw(actual)
    return dict(normal_deg=math.degrees(math.acos(normal)),
                yaw_deg=math.degrees(abs(math.atan2(math.sin(delta), math.cos(delta)))))


def score_case(source, row, frozen, radius, setup):
    case, folder, term, meta = source
    assert row["verdict"] == "UNKNOWN"
    expected_names = {"rgb.png": "rgb.png", "depth.f32": "depth.f32", "mask.u8": "valid_mask.u8"}
    for blind_path, original in expected_names.items():
        assert digest((folder / original).read_bytes()) == frozen["hashes"][blind_path]
    camera = np.asarray(meta["camera_to_world"]).reshape(4, 4)
    shape = meta["height"], meta["width"]
    all_rays = rays(*shape, meta["intrinsics"], camera)
    state = term["state"]
    center = np.asarray(state["object_geom_position_m"])
    axes = np.asarray(state["object_geom_rotation_row_major"]).reshape(3, 3)
    half = np.array(state["object_half_extent_m"])
    assert np.array_equal(half, setup["object_half_extent_m"])
    projected, truth_z, _ = ray_box(camera[:3, 3], all_rays, center, axes, half)
    front_distance = float((center + half[2] * axes[:, 2] - camera[:3, 3]) @ axes[:, 2])
    normal_projection = all_rays @ axes[:, 2]
    depth = np.frombuffer((folder / "depth.f32").read_bytes(), "<f4").reshape(shape)
    valid = np.frombuffer((folder / "valid_mask.u8").read_bytes(), np.uint8).reshape(shape) != 0
    raw_ids = np.frombuffer((folder / "instance_geom_ids.i32").read_bytes(), "<i4").reshape(shape)
    ids = {name: int(raw_id) for raw_id, name in meta["instance_labels"].items()}
    panel = raw_ids == ids.get("diagnostic_front_panel", -999999)
    visible_target = raw_ids == ids["object_geom"]
    overlaps = projected & panel
    assert not np.any(projected & ~visible_target & ~panel)
    expected = case["condition"]
    assert (expected == "CLEAR") == (not overlaps.any())
    assert (expected == "EDGE") == bool((panel & ~projected).any())

    result = dict(id=row["id"], condition=expected, group=case["group"], verdict=row["verdict"],
                  covered_pixels=int(overlaps.sum()), reason=row["reason"])
    if "measurements" not in row:
        return result
    m = row["measurements"]
    base_rotation = np.asarray(m["baseline_axes"])
    marker = center + axes @ np.asarray(setup["marker_in_object_m"])
    truth_depth = float((marker - camera[:3, 3]) @ camera[:3, 2])
    error = {}
    for mode, key, estimate_axes in (
        ("baseline", "baseline_center_m", base_rotation),
        ("depth_only", "depth_only_center_m", base_rotation),
        ("depth_and_normal", "full_center_m", np.asarray(m["full_axes"])),
    ):
        difference = np.asarray(m[key]) - center
        error[mode] = dict(
            xyz_mm=(1000 * difference).tolist(),
            lateral_mm=1000 * float(np.linalg.norm(difference[:2])),
            **orientation_error(estimate_axes, axes),
        )

    scales = []
    for sensitivity in row["scales"]:
        y, x = np.array(sensitivity["core_yx"], dtype=int).reshape(-1, 2).T
        observed = depth[y, x]
        actual = overlaps[y, x]
        assert not np.any(np.abs(normal_projection[y, x]) < 1e-9)
        top_z = front_distance / normal_projection[y, x]
        true_hits_top = projected[y, x] & np.isclose(truth_z[y, x], top_z, rtol=0, atol=1e-8)
        modes = {}
        for mode, detail in sensitivity["modes"].items():
            indices = np.asarray(detail["definite_foreground"], dtype=int)
            bounds = np.array(sensitivity["depth_intervals_m"][mode]).reshape(-1, 2)
            truth_outside = (top_z < bounds[:, 0]) | (top_z > bounds[:, 1])
            modes[mode] = dict(
                median_width_mm=(None if detail["median_width_m"] is None
                                 else 1000 * detail["median_width_m"]),
                maximum_width_mm=(None if detail["maximum_width_m"] is None
                                  else 1000 * detail["maximum_width_m"]),
                detected_panel=int(actual[indices].sum()),
                asserted_foreground_without_panel=int((~actual[indices]).sum()),
                definite_background=len(detail["definite_background"]),
                possible_separated=[len(v) for v in detail["separated_possible"]],
                true_top_depth_exclusions=int(np.count_nonzero(truth_outside & true_hits_top)),
            )
        oracle = summary(np.column_stack((top_z, top_z)), observed, valid[y, x], radius)
        oracle_foreground = np.asarray(oracle["definite_foreground"], dtype=int)
        scales.append(dict(
            scale=sensitivity["scale"], core_count=len(y),
            true_top_core_count=int(true_hits_top.sum()), panel_inside_core=int(actual.sum()),
            possible_boundary_pixels=sensitivity["possible_boundary_pixels"],
            modes=modes,
            oracle_detected_panel=int(actual[oracle_foreground].sum()),
            oracle_false_foreground=int((~actual[oracle_foreground]).sum()),
        ))
    return dict(result, scales=scales, pose_error=error, fit_and_holdout_counts=[m["fit_count"], m["holdout_count"]],
                marker_depth_error_mm=[
                    1000 * (m["marker_anchor_depth_baseline_m"] - truth_depth),
                    1000 * (m["marker_anchor_depth_fitted_m"] - truth_depth),
                ], median_noise_rmse_mm=1000 * m["holdout_residual_rmse_m"],
                marker_depth_truth_inside_noise_only=bool(
                    m["marker_anchor_depth_interval_m"][0] <= truth_depth <= m["marker_anchor_depth_interval_m"][1]
                ))


def main():
    parser = argparse.ArgumentParser()
    for arg in ("originals", "registry", "manifest", "bounds", "sealed", "out"):
        parser.add_argument("--" + arg, required=True, type=Path)
    parser.add_argument("--reverse-read-order", action="store_true")
    args = parser.parse_args()
    seal = load(args.sealed)
    bounds = load(args.bounds)
    manifest = {row["id"]: row for row in load(args.manifest)["cases"]}
    assert digest(args.manifest.read_bytes()) == seal["manifest_sha256"]
    assert digest(args.bounds.read_bytes()) == seal["bounds_sha256"]
    assert seal["missing_systematic_error_bound"] and len(seal["rows"]) == 9
    rows = {row["id"]: row for row in seal["rows"]}
    assert len(rows) == len(manifest) == 9 and set(rows) == set(manifest)
    records = inputs(args.originals, args.registry)
    if args.reverse_read_order:
        records.reverse()
    scores = [
        score_case(record, rows[record[0]["id"]], manifest[record[0]["id"]],
                   seal["depth_random_noise_radius_m"], bounds["setup"])
        for record in records
    ]
    save(args.out, dict(
        scope="RETROSPECTIVE_FIXED_CORE_CONDITIONAL_COMPARISON",
        sealed_sha256=digest(args.sealed.read_bytes()), n=len(scores),
        depth_noise_only_radius_mm=1000 * seal["depth_random_noise_radius_m"],
        formal_groups=0, authorized_actions=0,
        cases=sorted(scores, key=lambda row: row["id"]),
    ))


if __name__ == "__main__":
    main()
