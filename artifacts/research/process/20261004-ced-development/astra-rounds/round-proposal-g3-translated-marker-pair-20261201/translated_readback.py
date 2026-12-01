"""Validate the independent noiseless view, then run one original physical reader."""

from __future__ import annotations

import argparse
import shutil
import struct
from pathlib import Path

from cross_readback import crosscheck
from noise_witness import (
    NOISE_STD_M,
    PLANE_TOLERANCE_M,
    plane_scalar,
    plane_vector,
    recompose_scalar,
    recompose_vector,
    verify_recomposition,
)
from physical_readback import state
from sealed_bytes import pinned, sha, write

READERS = {
    "vector": (recompose_vector, plane_vector, state),
    "scalar": (recompose_scalar, plane_scalar, crosscheck),
}


def checked_blob(parent, name, expected):
    path = parent / name
    if sha(path) != expected:
        raise ValueError(f"optical source hash mismatch: {name}")
    return path.read_bytes()


def verify_view(slot, reader, capture_sha, optical_sha):
    capture = pinned(slot / "capture-seal.json", capture_sha)
    optical = pinned(slot / "noise-seal.json", optical_sha)
    if optical["capture_sha256"] != capture_sha or optical["noise_witness_sha256"] is None:
        raise ValueError("no noise witness for this sealed original opportunity")
    if not capture["blind_available"]:
        raise ValueError("original guard opportunity was not recorded")
    proof = pinned(slot / "native" / "noise-witness.json", optical["noise_witness_sha256"])
    raw = pinned(slot / "truth" / "data.json", capture["truth_sha256"])
    online = pinned(slot / "blind" / "input.json", capture["blind_sha256"])
    original, reference = online["pre"]["snapshot"]["observation"], raw["reference"]
    if (
        raw["guard"] != online["guard"]
        or raw["allocation_sha256"] != capture["allocation_sha256"]
        or capture["allocation_sha256"] != online["allocation_sha256"]
        or proof["frame_id"] != original["frame_id"]
        or proof["frame_id"] != reference["source_observation_id"]
        or proof["frame_checksum_sha256"] != original["checksum_sha256"]
        or proof["frame_checksum_sha256"] != reference["checksum_sha256"]
        or proof["episode_id"] != original["episode_id"]
        or proof["episode_id"] != reference["physics"]["episode_id"]
        or proof["physics_step"] != raw["guard"]["before_step"]
        or proof["physics_step"] != reference["physics"]["physics_step"]
        or proof["calibration_version"] != original["calibration_version"]
        or proof["camera_noise_std_m"] != NOISE_STD_M
        or proof["render_pass_state_sha256"] != reference["states"]
        or len(reference["states"]) != 3
        or len(set(reference["states"])) != 1
        or proof["native_optional_observer_command_delta"] != 0
    ):
        raise ValueError("wrong native frame, physics, or optical identity")

    original_files = raw["offline_pixels_sha256"]
    if (
        original_files["depth.f32"] != proof["native_noisy_depth_sha256"]
        or original_files["valid.u8"] != proof["native_noisy_mask_sha256"]
    ):
        raise ValueError("noisy reference is not the original raw observation")
    clean_hashes = proof["noiseless_blobs_sha256"]
    if clean_hashes.keys() != {"clean-depth.f32", "clean-valid.u8"}:
        raise ValueError("the noiseless render is incomplete")
    clean = checked_blob(slot / "native", "clean-depth.f32", clean_hashes["clean-depth.f32"])
    mask = checked_blob(slot / "native", "clean-valid.u8", clean_hashes["clean-valid.u8"])
    measured = checked_blob(slot / "truth", "depth.f32", original_files["depth.f32"])
    measured_mask = checked_blob(slot / "truth", "valid.u8", original_files["valid.u8"])
    instances = checked_blob(slot / "truth", "instances.i32", original_files["instances.i32"])
    recomposition, plane, _ = READERS[reader]
    verify_recomposition(
        recomposition,
        clean,
        mask,
        proof["retained_rng_before"],
        measured,
        measured_mask,
        proof["retained_rng_after_sha256"],
    )
    center, residues = plane(reference, reference["physics"], clean)
    col, row = center
    width = reference["width"]
    for y in range(row - 1, row + 2):
        for x in range(col - 1, col + 2):
            index = width * y + x
            (label,) = struct.unpack_from("<i", instances, 4 * index)
            if mask[index] != 1 or reference["labels"].get(str(label)) != "object_geom":
                raise ValueError("top patch is occluded or contains invalid depth")
    if max(residues) > PLANE_TOLERANCE_M:
        raise ValueError("noiseless depth exceeds the preregistered top plane limit")
    return (
        capture,
        raw,
        clean,
        mask,
        {
            "projected_top_pixel": center,
            "noiseless_top_residual_m": max(residues),
            "noiseless_patch_residuals_m": residues,
            "noisy_depth_and_mask_exactly_reconstructed": True,
            "noise_witness_sha256": optical["noise_witness_sha256"],
        },
    )


def derive(slot, capture, raw, clean, mask, index):
    """Build a separate, sealed geometry-only view for the unchanged reader."""
    index.mkdir(mode=0o700)
    (index / "blind").mkdir(mode=0o700)
    (index / "truth").mkdir(mode=0o700)
    files = raw["offline_pixels_sha256"]
    for name in ("rgb.u8", "instances.i32"):
        checked_blob(slot / "truth", name, files[name])
        shutil.copyfile(slot / "truth" / name, index / "truth" / name)
    for name, content in (("depth.f32", clean), ("valid.u8", mask)):
        destination = index / "truth" / name
        with destination.open("xb") as stream:
            stream.write(content)
        files[name] = sha(destination)
    shutil.copyfile(slot / "blind" / "input.json", index / "blind" / "input.json")
    write(index / "truth" / "data.json", raw)
    seal_path = index / "capture-seal.json"
    write(seal_path, {**capture, "truth_sha256": sha(index / "truth" / "data.json")})
    return sha(seal_path)


def evaluate(slot, reader, capture_sha, optical_sha, index):
    try:
        control, raw, clean, mask, optical = verify_view(slot, reader, capture_sha, optical_sha)
        new_sha = derive(slot, control, raw, clean, mask, index)
        result = READERS[reader][2](index, new_sha)
        return {**result, "optical": optical, "derived_geometry_view_sha256": new_sha}
    except (IndexError, KeyError, ValueError, struct.error) as error:
        return {"label": "UNKNOWN", "reason": str(error)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reader", choices=tuple(READERS))
    parser.add_argument("slot", type=Path)
    parser.add_argument("capture_sha")
    parser.add_argument("optical_sha")
    parser.add_argument("derived_view", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    write(
        args.output,
        {
            "capture_seal_sha256": args.capture_sha,
            "reader_sha256": sha(Path(READERS[args.reader][2].__code__.co_filename)),
            "noise_seal_sha256": args.optical_sha,
            **evaluate(
                args.slot, args.reader, args.capture_sha, args.optical_sha, args.derived_view
            ),
        },
    )


if __name__ == "__main__":
    main()
