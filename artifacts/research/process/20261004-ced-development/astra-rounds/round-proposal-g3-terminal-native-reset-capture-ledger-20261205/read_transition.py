"""Cold-read the new terminal sidecar and the untouched v3 view independently."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

from cloud_edge_robot_arm.research.raw_episode_v3 import (
    RawEpisodeEnvelopeV3, RawEpisodeRecordsV3, _digest, validate_raw_episode_v3,
)
from cloud_edge_robot_arm.research.terminal_transition_v1 import (
    TerminalTransitionV1, manifest_path, verify_terminal_transition_v1,
)

def read(root: Path, historical: Path) -> dict:
    receipt = json.loads((root / "reset-registration.json").read_bytes())
    reset_sha = _digest(receipt["reset_source"])
    assert receipt["sha256"] == reset_sha
    raw = root / "raw"
    path = manifest_path(raw)
    transition = TerminalTransitionV1.from_json(path.read_text())
    assert dict(transition.identity.source_hashes) == receipt["source_hashes"]
    for name, digest in receipt["source_hashes"].items():
        assert sha256((root / "sources" / name).read_bytes()).hexdigest() == digest
    model_path = Path(receipt["reset_source"]["config"]["model_path"])
    assert sha256(model_path.read_bytes()).hexdigest() == receipt["reset_source"]["asset_hash"]
    original_report = json.loads((raw / "raw-artifacts.json").read_bytes())
    for name, digest in original_report["file_hashes"].items():
        assert sha256((raw / name).read_bytes()).hexdigest() == digest
    envelope = RawEpisodeEnvelopeV3.from_json((raw / "raw-envelope.json").read_text())
    records = RawEpisodeRecordsV3.from_json((raw / "raw-records.json").read_text())
    original_view = validate_raw_episode_v3(envelope, records).to_payload()
    assert original_view == json.loads((raw / "raw-consistency.json").read_bytes())
    assert original_view["status"] == "INVALID"
    assert original_view["reasons"] == ["terminal_snapshot_mismatch"]
    episode = json.loads((root / "episode.json").read_bytes())
    terminal = envelope.terminal_state_payload
    object_xy = terminal["object_position_m"][:2]
    region_xy = terminal["region_center_m"][:2]
    region_extents = terminal["region_half_extent_m"][:2]
    center_inside = all(abs(x-y) <= r for x, y, r in zip(object_xy, region_xy, region_extents, strict=True))
    assert not center_inside and not episode["physical_success"]
    assert episode["executed_actions"] == 0 and episode["model_calls"] == 0
    original = {
        "object_center_in_target": center_inside,
        "placement_verified": episode["physical_success"],
        "placed_stable_s": episode["placed_stable_s"],
        "model_calls": episode["model_calls"],
        "executed_actions": episode["executed_actions"],
        "retained_frames": len(records.frames),
        "retained_physics_steps": len(records.physics),
        "terminal_reason": episode["terminal_reason"],
        "v3_status": original_view["status"],
        "v3_reasons": original_view["reasons"],
    }
    assert verify_terminal_transition_v1(historical)["status"] == "MISSING"
    evidence = verify_terminal_transition_v1(raw, expected_reset_source_sha256=reset_sha)
    assert evidence["status"] == "COMPLETE", evidence
    assert evidence["physics_step"] == 120 and evidence["command_sequences"] == [1, 2]
    assert evidence["pre_sample_ns"] <= 5_000_000 and evidence["post_sample_ns"] <= 5_000_000
    assert evidence["termination_interval_ns"] <= 250_000_000
    assert not original["placement_verified"] and not original["model_calls"]
    return {
        "native_placement_and_original_graph": original,
        "independent_terminal_transition": evidence,
        "historical_sidecar": "MISSING",
        "native_sidecar_sha256": sha256(path.read_bytes()).hexdigest(),
        "reset_registration_sha256": reset_sha,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("historical", type=Path)
    args = parser.parse_args()
    print(json.dumps(read(args.root, args.historical), sort_keys=True, indent=2))
