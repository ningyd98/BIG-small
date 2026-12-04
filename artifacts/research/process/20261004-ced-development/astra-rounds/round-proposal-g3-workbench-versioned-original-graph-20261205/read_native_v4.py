"""Independent cold read of a newly registered raw MuJoCo graph."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

from cloud_edge_robot_arm.research.raw_episode_v3 import (
    RawEpisodeEnvelopeV3, RawEpisodeRecordsV3, validate_raw_episode_v3,
)
from cloud_edge_robot_arm.research.raw_episode_v4 import (
    RawV4Manifest, RawV4Registration, verify_raw_episode_v4,
)


def read(run, historical, expected_registration_sha256):
    registration_path = run / "graph-registration.json"
    registered_bytes = registration_path.read_bytes()
    assert sha256(registered_bytes).hexdigest() == expected_registration_sha256
    registration = RawV4Registration.from_json(registered_bytes.decode())
    raw = run / "raw"
    manifest_path = run / "raw_episode_v4" / "manifest.json"
    manifest = RawV4Manifest.from_json(manifest_path.read_text())
    report = verify_raw_episode_v4(
        raw, source_root=run / "sources", expected_registration=registration,
    )
    assert report["status"] == "COMPLETE", report
    assert report["terminal_variant"] == "SAFE_STOP_LATCH"
    assert report["counts"]["physics_expected"] == report["counts"]["physics_recorded"] == 120
    assert report["counts"]["recorded_actions"] == 0
    assert report["counts"]["commands_recorded"] == 2
    assert report["utc_mapping"] == "UNAVAILABLE"
    assert report["continuous_motion"] == "NOT_CERTIFIED"
    original_envelope = RawEpisodeEnvelopeV3.from_json((raw / "raw-envelope.json").read_text())
    records = RawEpisodeRecordsV3.from_json((raw / "raw-records.json").read_text())
    old = validate_raw_episode_v3(original_envelope, records).to_payload()
    assert old == json.loads((raw / "raw-consistency.json").read_bytes())
    assert old["status"] == "INVALID" and old["reasons"] == ["terminal_snapshot_mismatch"]
    assert verify_raw_episode_v4(
        historical, source_root=run / "sources", expected_registration=registration,
    )["status"] == "MISSING"
    assert manifest.hold_end is not None and manifest.emergency_end is not None
    assert manifest.hold_end.physics["estop_engaged"] is False
    assert manifest.emergency_end.physics["estop_engaged"] is True
    assert manifest.hold_end.physics_sha256 == manifest.integration_sha256
    assert manifest.emergency_end.physics_sha256 == manifest.terminal.physics_sha256
    changed = sorted(
        name for name in manifest.hold_end.physics
        if manifest.hold_end.physics[name] != manifest.emergency_end.physics[name]
    )
    assert changed == ["estop_engaged"]
    episode = json.loads((run / "episode.json").read_bytes())
    assert episode["physical_success"] is False and episode["model_calls"] == 0
    assert episode["executed_actions"] == 0
    owner_exit = json.loads((run / "owner-exit.json").read_bytes())
    assert owner_exit == {"lifecycle_entries": 7, "attempted_faults": 0, "provenance_violations": 0}
    assert manifest.source_lifecycle == ("INITIALIZE", "WARMUP_RESET", "ATTACH", "RESET", "SEAL")
    diagnostic = json.loads((run / "diagnostic.json").read_bytes())
    assert diagnostic["existing_stop_physics_observation_steps"] == [120, 120]
    return {
        "v4": report,
        "source_lifecycle": list(manifest.source_lifecycle),
        "owner_exit": owner_exit,
        "seed": manifest.reset_source["scenario"]["seed"],
        "independent_old_v3_status": old["status"],
        "independent_old_v3_reasons": old["reasons"],
        "historical_v4_status": "MISSING",
        "physical_success": episode["physical_success"],
        "placed_stable_s": episode["placed_stable_s"],
        "cloud_calls": episode["model_calls"],
        "stop_read_count": len(diagnostic["existing_stop_physics_observation_steps"]),
        "changed_physics_fields": changed,
        "command_end_operation_ids": [manifest.hold_end.operation_id, manifest.emergency_end.operation_id],
        "v4_manifest_sha256": sha256(manifest_path.read_bytes()).hexdigest(),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("historical", type=Path)
    parser.add_argument("registration_sha256")
    args = parser.parse_args()
    print(json.dumps(read(args.run, args.historical, args.registration_sha256), indent=2, sort_keys=True))
