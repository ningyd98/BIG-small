"""Independent source scoring of sealed RGB-D diagnostics."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from support_geometry import digest, load, ray_box, rays, save


def verify_reset_reference(directory: Path) -> dict:
    meta = load(directory / "observation.json")
    receipt = load(directory / "r593-reset.json")
    assert receipt["frame_checksum_sha256"] == meta["checksum_sha256"]
    assert len(set(meta["pass_state_hashes"])) == 1
    raw = (directory / "instance_geom_ids.i32").read_bytes()
    assert digest(raw) == receipt["files"]["instances"]["sha256"]
    shape = meta["height"], meta["width"]
    ids = np.frombuffer(raw, dtype="<i4").reshape(shape)
    [object_id] = [
        int(key) for key, name in meta["instance_labels"].items() if name == "object_geom"
    ]
    actual = ids == object_id
    state = receipt["physics_state"]
    camera = np.asarray(meta["camera_to_world"]).reshape(4, 4)
    hit, _, _ = ray_box(
        camera[:3, 3],
        rays(*shape, meta["intrinsics"], camera),
        np.asarray(state["object_geom_position_m"]),
        np.asarray(state["object_geom_rotation_row_major"]).reshape(3, 3),
        np.asarray(state["object_half_extent_m"]),
    )
    return dict(
        projected_pixels=int(hit.sum()),
        instance_pixels=int(actual.sum()),
        projected_missing=int(np.count_nonzero(hit & ~actual)),
        instance_not_projected=int(np.count_nonzero(actual & ~hit)),
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sealed", type=Path, required=True)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    sealed = load(args.sealed)
    blob = load(args.labels)
    labels = {item["id"]: item for item in blob["cases"]}
    assert len(labels) == len(blob["cases"]) == len(sealed["rows"])
    assert set(labels) == {item["id"] for item in sealed["rows"]}
    results = []
    for row in sealed["rows"]:
        truth = labels[row["id"]]
        kind = truth["kind"]
        reference = {}
        if kind == "CLEAR_ORIGINAL":
            assert truth["projected_pixels"] == truth["independent_instance_pixels"]
            reference = dict(confirmed_complete_pixels=truth["independent_instance_pixels"])
        elif kind == "CLEAR_WITH_ORIGINAL_INSTANCE":
            reference = verify_reset_reference(args.labels.parent / row["id"])
        elif kind == "REAL_OCCLUSION_DIFFERENT_CAMERA":
            assert row["reason"] == "CAMERA_OUTSIDE_REGISTERED_DOMAIN"
            assert truth["occluder_pixels"] > 0 and truth["legacy_rejection"]
            reference = dict(
                occluder_pixels=truth["occluder_pixels"],
                preserved_legacy_rejection=truth["legacy_rejection"],
            )
        elif kind == "DERIVED_WRONG_CALIBRATION":
            assert row["reason"] == "CAMERA_OUTSIDE_REGISTERED_DOMAIN"
        elif kind == "DERIVED_STALE":
            assert row["reason"] == "OUTSIDE_FROZEN_FRAME_TIME"
        else:
            raise ValueError("unexpected scoring reference")
        results.append(dict(label=truth["label"], kind=kind, reference=reference, **row))
    assert all(item["verdict"] != "DEVELOPMENT_SUPPORTED" for item in results)
    save(
        args.out,
        dict(
            sealed_sha256=digest(args.sealed.read_bytes()),
            rows=results,
            real_same_domain_occlusion_controls=0,
            qualified_groups=0,
            decision="KEEP_EXISTING_ADMISSION_AND_COLLECT_MATCHED_DEVELOPMENT_CONTROLS",
        ),
    )


if __name__ == "__main__":
    main()
