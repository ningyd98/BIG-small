"""Check negative RESET bridge cases against an in-memory copy of the native ledger."""

import argparse
import json
from copy import deepcopy
from dataclasses import replace
from pathlib import Path

from cloud_edge_robot_arm.research.raw_episode_v3 import RawEpisodeEnvelopeV3, RawEpisodeRecordsV3
from cloud_edge_robot_arm.research.terminal_transition_v1 import _verify_ledger


def verify_cases(raw):
    records = RawEpisodeRecordsV3.from_json((raw / "raw-records.json").read_text())
    envelope = RawEpisodeEnvelopeV3.from_json((raw / "raw-envelope.json").read_text())
    ledger = json.loads((raw / "allocation-ledger.json").read_bytes())
    files = json.loads((raw / "raw-artifacts.json").read_bytes())["file_hashes"]
    cursor = ledger["backend_operation_allocations"]
    _verify_ledger(records, envelope, ledger, cursor, files)

    def set_event(events, index, **update):
        events[index].update(update)

    event_cases = (
        ("wrong_capture_end", lambda e: set_event(e, 2, phase="BEGIN"), "backend_reset_ledger"),
        ("wrong_capture_step", lambda e: set_event(e, 2, physics_step=1), "backend_reset_ledger"),
        ("foreign_capture", lambda e: set_event(e, 2, episode_id="other-episode"), "backend_operation_ledger"),
        ("control_in_reset", lambda e: set_event(e, 1, kind="CONTROL"), "backend_reset_ledger"),
        ("extra_nested_capture", lambda e: e.__setitem__(slice(3, 3), e[1:3]), "backend_reset_ledger"),
        ("missing_boundary", lambda e: e.pop(2), "backend_reset_ledger"),
        ("moved_capture_begin", lambda e: e.__setitem__(slice(1, 3), [e[2], e[1]]), "backend_reset_ledger"),
        ("second_reset", lambda e: e.__setitem__(slice(4, 4), [e[0], e[3]]), "backend_operation_ledger"),
        ("missing_nonreset_pair", lambda e: e.__delitem__(slice(4, 6)), "backend_operation_ledger"),
    )
    results = {}
    for name, mutate, wanted in event_cases:
        changed = deepcopy(ledger)
        mutate(changed["backend_operation_ledger"])
        results[name] = verify_rejected(records, envelope, changed, cursor, files, wanted)

    frame = records.frames[0]
    for name, mutation in {
        "wrong_frame_interval": replace(frame, interval_id="operation-4"),
        "wrong_frame_role": replace(frame, input_role="ONLINE"),
        "false_frame_name": replace(frame, acquisition_id="extra-acquisition"),
    }.items():
        changed = replace(records, frames=(mutation, *records.frames[1:]))
        results[name] = verify_rejected(changed, envelope, ledger, cursor, files, "reset_capture_source")
    reordered = replace(
        records,
        intervals=tuple(replace(row, start=records.intervals[0].start)
                        if row.kind == "SETTLE" else row for row in records.intervals),
    )
    results["early_settle"] = verify_rejected(
        reordered, envelope, ledger, cursor, files, "reset_capture_source"
    )
    dropped_media = {name: digest for name, digest in files.items()
                     if name != "frames/acquisition-1/rgb.png"}
    results["missing_media_seal"] = verify_rejected(
        records, envelope, ledger, cursor, dropped_media, "reset_capture_source"
    )
    original_capture = records.intervals[0]
    for alias in ("operation-02", "2", "operation-٢", "operation-2 ", "operation-+2"):
        try:
            duplicate = replace(original_capture, interval_id=alias)
        except ValueError as error:
            assert str(error) == "explicit nonplaceholder identity required"
            results[f"alias_{alias}"] = "typed_identifier_rejected"
            continue
        for where in ("first", "last"):
            changed_intervals = ((duplicate, *records.intervals) if where == "first"
                                 else (*records.intervals, duplicate))
            changed = replace(records, intervals=changed_intervals)
            results[f"alias_{alias}_{where}"] = verify_rejected(
                changed, envelope, ledger, cursor, files, "backend_operation_identity"
            )
    repeated = replace(records, intervals=(*records.intervals, original_capture))
    results["duplicate_capture_id"] = verify_rejected(
        repeated, envelope, ledger, cursor, files, "backend_operation_identity"
    )
    return results


def verify_rejected(records, envelope, ledger, cursor, files, expected):
    try:
        _verify_ledger(records, envelope, ledger, cursor, files)
    except ValueError as error:
        assert str(error) == expected, error
        return str(error)
    raise AssertionError(f"expected rejection {expected}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    print(json.dumps(verify_cases(parser.parse_args().raw), indent=2, sort_keys=True))
