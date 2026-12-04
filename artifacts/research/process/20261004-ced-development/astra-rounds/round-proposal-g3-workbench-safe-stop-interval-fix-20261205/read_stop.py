"""Cold-read the simulator stop and independently recalculate the unchanged v3 findings."""

import argparse
import json
from dataclasses import replace
from hashlib import sha256
from math import dist
from pathlib import Path

from cloud_edge_robot_arm.research.raw_episode_v3 import (
    RawEpisodeEnvelopeV3,
    RawEpisodeRecordsV3,
    validate_raw_episode_v3,
)


def read(root):
    files = root / "raw"
    report = json.loads((files / "raw-artifacts.json").read_bytes())
    hashes = report["file_hashes"]
    for name, digest in hashes.items():
        path = files / name
        assert path.is_file() and path.resolve().is_relative_to(files.resolve())
        assert sha256(path.read_bytes()).hexdigest() == digest, name
    envelope = RawEpisodeEnvelopeV3.from_json((files / "raw-envelope.json").read_text())
    records = RawEpisodeRecordsV3.from_json((files / "raw-records.json").read_text())
    view = validate_raw_episode_v3(envelope, records).to_payload()
    assert view == json.loads((files / "raw-consistency.json").read_bytes())
    assert json.loads((files / "allocation-ledger.json").read_bytes())["source_binding"] == "BOUND"
    assert view["status"] == "INVALID" and view["reasons"] == ["terminal_snapshot_mismatch"]
    [parent] = [row for row in records.intervals if row.kind == "TERMINATION"]
    by_id = {row.interval_id: row for row in records.intervals}
    assert len(records.physics) == 120 and len(records.frames) == 3 and not records.actions
    assert parent.start_step == parent.end_step == 120 and parent.disposition == "COMPLETE"
    assert [row.command_payload["type"] for row in records.commands] == [
        "hold_current_joints", "emergency_stop",
    ]
    commands = []
    for row in records.commands:
        assert row.parent_interval_id == parent.interval_id and row.owner_action_span_id is None
        assert row.command_payload["accepted"] is True and row.effective_from_step == 121
        child = by_id[row.interval_id]
        assert child.kind == "COMMAND" and child.start_step == child.end_step == 120
        assert parent.start.mono_after_ns <= child.start.mono_before_ns
        assert child.end.mono_after_ns <= parent.end.mono_before_ns
        commands.append(
            {
                "type": row.command_payload["type"],
                "sequence": row.command_seq,
                "step": child.start_step,
                "effective_from_step": row.effective_from_step,
                "interval": row.interval_id,
                "parent_interval": parent.interval_id,
            }
        )
    previous = records.physics[-1].post_state_payload
    terminal = envelope.terminal_state_payload
    differences = sorted(key for key in terminal if previous[key] != terminal[key])
    assert differences == ["estop_engaged"]
    assert previous["estop_engaged"] is False and terminal["estop_engaged"] is True

    invented = replace(records.commands[0], parent_interval_id="forged-parent")
    bad_parent = replace(records, commands=(invented, records.commands[1]))
    verdict = validate_raw_episode_v3(envelope, bad_parent)
    assert "referenced_interval_missing" in verdict.reasons
    wrong_order = replace(records, commands=tuple(reversed(records.commands)))
    verdict = validate_raw_episode_v3(envelope, wrong_order)
    assert "command_dispatch_clock_order_mismatch" in verdict.reasons

    episode = json.loads((root / "episode.json").read_bytes())
    diag = json.loads((root / "diagnostic.json").read_bytes())
    object_xy, region_xy = terminal["object_position_m"][:2], terminal["region_center_m"][:2]
    region_extents = terminal["region_half_extent_m"][:2]
    center_inside = all(abs(x - y) <= r for x, y, r in zip(object_xy, region_xy, region_extents))
    assert not center_inside and not episode["physical_success"] and not episode["model_calls"]
    return {
        "scope": diag["scope"],
        "renderer": diag["renderer"],
        "seed": diag["seed"],
        "model_calls": episode["model_calls"],
        "terminal_reason": episode["terminal_reason"],
        "terminal_object_center_inside_region": center_inside,
        "terminal_object_to_region_center_xy_m": dist(object_xy, region_xy),
        "physical_result": episode["status"],
        "physical_success": episode["physical_success"],
        "stable_placement_sim_s": episode["placed_stable_s"],
        "terminal_fields_changed_after_integration": differences,
        "validator_negative_controls": ["forged_parent_rejected", "reversed_command_order_rejected"],
        "commands": commands,
        "raw_file_hashes_verified": len(hashes),
        "view": view,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    print(json.dumps(read(cli.parse_args().root), sort_keys=True))
