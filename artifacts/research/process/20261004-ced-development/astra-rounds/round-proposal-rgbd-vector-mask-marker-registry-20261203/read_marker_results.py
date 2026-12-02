"""Read the preserved registrations, raw optical pair, and regression independently."""

import argparse
import base64
import json
import shutil
import sys
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

import numpy as np
import yaml
from verify_registry import CACHE, FILES, ROOT, loop, registration


def read(path):
    return json.loads(path.read_bytes())


def reject(control, *messages):
    try:
        control()
    except ValueError as error:
        assert any(text in str(error) for text in messages), str(error)
    else:
        raise AssertionError("required rejection did not occur")


def verify_controls():
    from cloud_edge_robot_arm.vision.marker_association import load_marker_registration

    source = registration(ROOT, "marker_v3")
    file, digest = FILES["marker_v3"]
    with TemporaryDirectory(prefix="bigsmall-marker-negative-") as scratch:
        isolated = Path(scratch)
        for name in (*source.registration_source_hashes, file):
            destination = isolated / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, destination)
        selected = isolated / file
        assert registration(isolated, "marker_v3").sources_valid()
        for name in source.registration_source_hashes:
            changed = isolated / name
            original = changed.read_bytes()
            changed.write_bytes(original + b"\n")
            reject(lambda: registration(isolated, "marker_v3"), "source/asset binding")
            changed.write_bytes(original)
        yaml_bytes = selected.read_bytes()
        for prior, changed in (
            (b"marker_id: 7", b"marker_id: 8"),
            (b"marker_size_m: 0.045", b"marker_size_m: 0.046"),
            (b"-0.03", b"-0.031"),
        ):
            assert prior in yaml_bytes
            selected.write_bytes(yaml_bytes.replace(prior, changed, 1))
            reject(lambda: registration(isolated, "marker_v3"), "registry bytes")
        selected.write_bytes(yaml_bytes)
        reject(
            lambda: load_marker_registration(
                selected, expected_registry_sha256="0" * 64, root=isolated
            ),
            "registry bytes",
        )
        assert loop.sha(selected) == digest
    return {
        "independent_source_mutations_refused": len(source.registration_source_hashes),
        "fixed_policy_mutations_refused": 3,
        "wrong_registry_hash_refused": True,
    }


def optical(root):
    from cloud_edge_robot_arm.vision.observations import RGBDObservation
    from cloud_edge_robot_arm.vision.pose_markers import detect_pose_marker

    approved = registration(ROOT, "marker_v3")
    data = root / "fresh"
    pair = read(data / "capture.json")
    saved = read(root / "fresh-score.json")
    assert saved["capture_sha256"] == loop.sha(data / "capture.json")
    assert (pair["steps"], pair["commands"], pair["cloud_requests"]) == (0, 0, 0)
    evidence = []
    for slot, score in zip(pair["captures"], saved["cases"], strict=True):
        path = data / slot["slot"]
        assert score["slot"] == slot["slot"]
        assert all(
            loop.sha(path / name) == digest for name, digest in score["files_sha256"].items()
        )
        exposure = RGBDObservation.model_validate_json(
            (path / "replay-observation.json").read_bytes()
        )
        assert exposure.checksum_sha256 == slot["frame_sha256"]
        assert base64.b64decode(exposure.rgb_png_base64) == (path / "rgb.png").read_bytes()
        assert base64.b64decode(exposure.depth_float32_base64) == (path / "depth.f32").read_bytes()
        assert exposure.valid_mask_bytes() == (path / "valid_mask.u8").read_bytes()
        result = detect_pose_marker(exposure, approved.pose_marker)
        assert (
            result.status == score["detector_status"]
            and list(result.observed_marker_ids) == score["marker_ids"]
        )
        media = read(path / "observation.json")
        labels = {
            int(key)
            for key, name in media["instance_labels"].items()
            if name.startswith("pose_marker_")
        }
        ids = np.frombuffer((path / "instance_geom_ids.i32").read_bytes(), dtype="<i4").reshape(
            480, 640
        )
        pixels = np.isin(ids, list(labels))
        matched = 0
        if result.status == "OBSERVED":
            assert result.observed_marker_ids == (7,) and pixels.any()
            corners = np.asarray(result.ordered_corners_px)
            for index, point in enumerate((*corners, corners.mean(axis=0))):
                x, y = np.rint(point).astype(int)
                assert pixels[y - 2 : y + 3, x - 2 : x + 3].any(), index
                matched += 1
        else:
            assert result.status == "UNKNOWN" and not pixels.any()
        evidence.append(
            {
                "slot": slot["slot"],
                "detector_status": result.status,
                "association_status": score["association_status"],
                "marker_ids": score["marker_ids"],
                "marker_instance_pixels": int(pixels.sum()),
                "scored_trace_points": matched,
                "frame_sha256": exposure.checksum_sha256,
            }
        )
    return evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    sys.addaudithook(loop.restrict_socket)
    old, new = (read(CACHE / f"{tag}.json") for tag in ("baseline", "candidate"))
    assert len(old["replay"]) == 11
    for a, b in zip(old["replay"], new["replay"], strict=True):
        assert (a["input_sha256"], a["semantics"]) == (b["input_sha256"], b["semantics"])
        assert a["context"] != b["context"] and a["registration"] != b["registration"]
    previous = yaml.safe_load((ROOT / FILES["marker_v2"][0]).read_bytes())
    current = yaml.safe_load((ROOT / FILES["marker_v3"][0]).read_bytes())
    assert previous["registration_id"] != current["registration_id"]
    assert (
        previous
        | {
            "registration_id": current["registration_id"],
            "registration_source_hashes": previous["registration_source_hashes"]
            | {loop.OBSERVATIONS: loop.sha(ROOT / loop.OBSERVATIONS)},
        }
        == current
    )
    run = CACHE / "native-and-regression"
    all_nodes = run / "all-283"
    assert read(all_nodes / "terminal.json")["exit"] == 0
    nodes = read(all_nodes / "collected.json")["node_ids"]
    assert nodes == (loop.CACHE / "loopback-01/all/expected-nodeids.txt").read_text().splitlines()
    phase_map = defaultdict(list)
    for line in (all_nodes / "phases.jsonl").read_bytes().splitlines():
        event = json.loads(line)
        phase_map[event["nodeid"]].append((event["phase"], event["outcome"]))
    assert list(phase_map) == nodes and len(nodes) == 283
    assert all(
        rows == [("setup", "passed"), ("call", "passed"), ("teardown", "passed")]
        for rows in phase_map.values()
    )
    suite = ElementTree.parse(all_nodes / "junit.xml").getroot().find("testsuite")
    assert [int(suite.attrib[key]) for key in ("tests", "failures", "errors", "skipped")] == [
        283,
        0,
        0,
        0,
    ]
    loop.write(
        args.out,
        {
            "old_bindings": old["matrix"],
            "current_bindings": new["matrix"],
            "source_controls": verify_controls(),
            "historical_frames_with_equal_output": 11,
            "new_native_optical_pair": optical(run),
            "original_extended_tests_passed": len(nodes),
            "extended_tests_junit_sha256": loop.sha(all_nodes / "junit.xml"),
            "extended_tests_phases_sha256": loop.sha(all_nodes / "phases.jsonl"),
            "focused_tests_junit_sha256": loop.sha(CACHE / "targeted.xml"),
            "live_role_readback": read(CACHE / "role-reader.json"),
        },
    )


if __name__ == "__main__":
    main()
