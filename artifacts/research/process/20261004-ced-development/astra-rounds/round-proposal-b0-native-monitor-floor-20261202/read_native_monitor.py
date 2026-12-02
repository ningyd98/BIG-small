"""Rebuild the monitored WAIT timing from its frozen spans and acquisition files."""

import base64
import hashlib
import json
import math
import struct
from collections import Counter, defaultdict
from copy import deepcopy
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
PROFILES = ("b0-native-wait-eight-step-profile-01", "b0-bootstrap-exact-row-native-01")
EMIT = "MuJoCoPhysicsBackend._emit_operation_source"
CACHE_UPDATE = "MuJoCoPhysicsBackend._update_sensor_frame"
SOURCE_GUARDS = {"bootstrap_sqlite", "lease_owner", "source_files", "other_guard"}


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def covered(start, end, intervals):
    cursor = start
    total = 0
    for first, last in sorted(intervals):
        first, last = max(first, start), min(last, end)
        if last > max(first, cursor):
            total += last - max(first, cursor)
            cursor = last
    return total


def exclusive(spans, owner):
    by_index = {span["index"]: span for span in spans}
    assert len(by_index) == len(spans)
    children = defaultdict(list)
    for span in spans:
        assert span["thread"] == owner and span["error"] is None
        if span["parent"] is not None:
            parent = by_index[span["parent"]]
            assert span["depth"] == parent["depth"] + 1
            for clock in ("wall", "cpu"):
                start, end = f"start_{clock}_ns", f"end_{clock}_ns"
                assert parent[start] <= span[start] <= span[end] <= parent[end]
        children[span["parent"]].append(span)
    own = {}
    for span in spans:
        times = {}
        for clock in ("wall", "cpu"):
            start, end = f"start_{clock}_ns", f"end_{clock}_ns"
            inside = [(child[start], child[end]) for child in children[span["index"]]]
            duration = span[end] - span[start]
            times[clock] = duration - covered(span[start], span[end], inside)
            assert span[f"inclusive_{clock}_ns"] == duration
            assert span[f"self_{clock}_ns"] == times[clock]
        own[span["index"]] = times
    return children, own


def operations_by_begin(events, count):
    assert len(events) == 2 * count and count > 0
    episode = events[-1]["episode_id"]
    assert isinstance(episode, str) and episode
    indexed = {}
    pending = []
    for event in events:
        number = event["operation_id"]
        at_reset = not indexed and event["kind"] == "RESET" and event["phase"] == "BEGIN"
        expected_episode = None if at_reset else episode
        assert event["episode_id"] == expected_episode
        assert event["error_type"] is event["error"] is None
        if event["phase"] == "BEGIN":
            assert number == len(indexed) + 1
            indexed[number] = [event]
            pending.append(number)
        else:
            assert event["phase"] == "END" and pending and number == pending.pop()
            assert event["kind"] == indexed[number][0]["kind"]
            indexed[number].append(event)
    assert not pending and len(indexed) == count
    assert [event["kind"] for event in events[:4]] == ["RESET", "CAPTURE", "CAPTURE", "RESET"]
    assert [event["operation_id"] for event in events[:4]] == [1, 2, 2, 1]
    assert [event["physics_step"] for event in events[:4]] == [0, 0, 0, 0]
    assert sum(begin["kind"] == "RESET" for begin, _ in indexed.values()) == 1
    return [(begin, end) for begin, end in indexed.values()]


def wait_operations(events, first, last):
    expected = [
        (kind, phase, step)
        for previous in range(first, last)
        for kind, phase, step in (
            ("CONTROL", "BEGIN", previous),
            ("CONTROL", "END", previous),
            ("PHYSICS", "BEGIN", previous),
            ("PHYSICS", "END", previous + 1),
        )
    ]
    expected.extend([("CAPTURE", "BEGIN", last), ("CAPTURE", "END", last)])
    signature = [(event["kind"], event["phase"], event["physics_step"]) for event in events]
    starts = [
        n
        for n in range(len(events) - len(expected) + 1)
        if signature[n : n + len(expected)] == expected
    ]
    [start] = starts
    selected = events[start : start + len(expected)]
    return list(zip(selected[::2], selected[1::2], strict=True))


def ledger_controls(events, count, first, last):
    assert len(operations_by_begin(events, count)) == count
    wait = wait_operations(events, first, last)
    index = next(i for i, event in enumerate(events) if event is wait[0][0])
    for change in range(8):
        candidate = deepcopy(events)
        if change == 0:
            del candidate[index : index + 2]
        elif change == 1:
            candidate[index:index] = candidate[index - 2 : index]
        elif change == 2:
            candidate[index]["physics_step"] += 1
        elif change == 3:
            candidate[index], candidate[index + 1] = candidate[index + 1], candidate[index]
        elif change == 4:
            candidate[2], candidate[3] = candidate[3], candidate[2]
        elif change == 5:
            candidate[index]["episode_id"] = None
        elif change == 6:
            candidate[index]["operation_id"] -= 1
        else:
            del candidate[-2:]
        try:
            operations_by_begin(candidate, count)
            wait_operations(candidate, first, last)
        except (AssertionError, ValueError):
            continue
        raise AssertionError(f"malformed operation sequence was accepted in control {change}")
    return 8


def frame_receipts(raw, ledger, capture_pairs, camera, dt):
    index = read(raw / "raw-artifacts.json")
    files = {str(p.relative_to(raw)) for p in raw.rglob("*") if p.is_file()}
    assert files - {"raw-artifacts.json"} == index["file_hashes"].keys()
    assert all(sha(raw / name) == expected for name, expected in index["file_hashes"].items())
    acquisitions = ledger["allocated_acquisition_ids"]
    assert acquisitions == [f"acquisition-{number}" for number in range(1, 6)]
    assert index["allocated_acquisitions"] == len(acquisitions)
    assert len(capture_pairs) == 4  # The online acquisition also has a saved derived record.
    receipts = []
    for acquisition in acquisitions:
        directory = raw / "frames" / acquisition
        frame = read(directory / "source-frame.json")
        observation = frame["observation"]
        width, height = observation["width"], observation["height"]
        assert (width, height) == (320, 240)
        for name, field in (
            ("rgb.png", "rgb_png_base64"),
            ("depth.f32", "depth_float32_base64"),
            ("mask.u8", "valid_mask_base64"),
        ):
            assert (directory / name).read_bytes() == base64.b64decode(
                observation[field], validate=True
            )
        png = (directory / "rgb.png").read_bytes()
        assert png[:8] == b"\x89PNG\r\n\x1a\n"
        assert struct.unpack(">II", png[16:24]) == (width, height)
        assert (directory / "depth.f32").stat().st_size == width * height * 4
        assert (directory / "mask.u8").stat().st_size == width * height
        matrix = observation["camera_to_world"]
        assert [matrix[3], matrix[7], matrix[11]] == camera["position"]
        assert [matrix[2], matrix[6], matrix[10]] == [0.0, 0.0, -1.0]
        assert observation["sim_time_s"] == frame["camera_state"]["sim_time_s"]
        receipts.append((frame, observation))
    assert receipts[2][1] == receipts[3][1]  # The derived record shares the source bytes here.
    originals = [receipts[i] for i in (0, 1, 2, 4)]
    for (_, observation), (begin, end) in zip(originals, capture_pairs, strict=True):
        assert begin["episode_id"] == end["episode_id"] == observation["episode_id"]
        assert math.isclose(observation["sim_time_s"], end["physics_step"] * dt, abs_tol=2e-8)
    latest, observation = originals[-1]
    assert latest["online_geometry_source"] is latest["instances_available"] is False
    assert len(latest["pass_state_hashes"]) == 2
    assert len({receipt[1]["frame_id"] for receipt in originals}) == 4
    return {
        "latest_acquisition": acquisitions[-1],
        "latest_sim_s": observation["sim_time_s"],
        "latest_calibration": observation["calibration_version"],
        "latest_file_sha256": {
            Path(name).name: digest
            for name, digest in index["file_hashes"].items()
            if name.startswith(f"frames/{acquisitions[-1]}/")
        },
        "files_verified": len(index["file_hashes"]),
        "resolution": [observation["width"], observation["height"]],
        "camera_position": camera["position"],
        "raw_source_consistency": index["source_consistency"],
    }


def profile(case):
    timing = read(case / "native-timing.json")
    registration = read(case / "registration.json")
    worker = read(case / "worker-source.json")
    raw = case / "case/raw_episode_v3"
    ledger = read(raw / "allocation-ledger.json")
    assert worker["status"] == worker["attempt_result"] == read(case / "physical.json")["status"]
    assert worker["research_acceptance"] == "NOT_ACCEPTED" and worker["status"] == "FAILED"
    assert worker["compiled_scene_sha256"] == registration["scene_xml_sha256"]
    assert read(case / "case/policy.json")["device_pipeline"] == "OPENCV"
    assert read(case / "case/commands.json") == read(case / "case/fault-events.json") == []
    assert (case / "native.exit").read_text().strip() == "0"
    assert timing["commands"] == timing["cloud_requests"] == timing["formal_credited"] == 0
    assert ledger["actual_observed_reset"] and ledger["observer_failures"] == []
    first, last = timing["setup"]["physics_step"], timing["physical_step_at_return"]
    assert (first, last) == (120, 128) and timing["observer_steps"] == list(
        range(first + 1, last + 1)
    )
    batch_s = registration["maximum_batch_wall_s"]
    assert registration["batch_steps"] == last - first and batch_s == 8 / 240

    events = ledger["backend_operation_ledger"]
    operations = ledger["backend_operation_allocations"]
    pairs = operations_by_begin(events, operations)
    captures = [pair for pair in pairs if pair[0]["kind"] == "CAPTURE"]
    raw_steps = wait_operations(events, first, last)
    assert [pair[0]["operation_id"] for pair in raw_steps] == list(range(245, 262))
    assert [pair[0]["operation_id"] for pair in captures] == [2, 243, 244, 261]
    assert all(type(pair) is tuple and pair in pairs for pair in raw_steps)
    begin, end = raw_steps[-1]
    assert (begin, end | {"physics_step": end["physics_step"] + 1}) not in pairs
    checked_controls = ledger_controls(events, operations, first, last)

    measurement = timing["measurement"]
    spans = measurement["spans"]
    assert measurement["other_threads"] == []
    children, own = exclusive(spans, measurement["owner_thread"])
    [root] = children[None]
    assert root["label"] == "original _advance_wait_steps"
    assert root["inclusive_wall_ns"] == measurement["owner_wall_ns"]
    assert root["inclusive_cpu_ns"] == measurement["owner_cpu_ns"]
    [step] = [
        span for span in children[root["index"]] if span["label"] == "MuJoCoPhysicsBackend.step"
    ]
    step_children = sorted(children[step["index"]], key=lambda span: span["start_wall_ns"])
    [update] = [span for span in step_children if span["label"] == CACHE_UPDATE]
    checkpoints = [
        span for span in step_children if span["label"].endswith("._capture_completed_physics_step")
    ]
    monitors = [
        span for span in step_children if span["label"] == "_VisualEpisode.monitor_physics_state"
    ]
    assert len(checkpoints) == len(monitors) == 8
    step_notices = [span for span in step_children if span["label"] == EMIT]
    cache_notices = sorted(
        (span for span in children[update["index"]] if span["label"] == EMIT),
        key=lambda span: span["start_wall_ns"],
    )
    assert len(step_notices) == 32 and len(cache_notices) == 2
    assert all(
        step_notices[4 * offset + 3]["end_wall_ns"]
        <= monitor["start_wall_ns"]
        <= monitor["end_wall_ns"]
        <= checkpoint["start_wall_ns"]
        for offset, (monitor, checkpoint) in enumerate(zip(monitors, checkpoints, strict=True))
    )
    assert checkpoints[-1]["end_wall_ns"] <= update["start_wall_ns"]
    assert len([span for span in spans if span["label"] == EMIT]) == 2 * len(raw_steps)
    assert len([span for span in spans if span["label"] == "sample_physical_observation"]) == 8
    capture = cache_notices[-1]
    assert capture["depth"] == update["depth"] + 1 and not children[capture["index"]]
    assert not any(
        span["group"] in SOURCE_GUARDS
        and update["start_wall_ns"] <= span["start_wall_ns"] < update["end_wall_ns"]
        for span in spans
    )
    capture_wall = own[capture["index"]]["wall"]
    capture_cpu = own[capture["index"]]["cpu"]
    assert min(capture_wall, capture_cpu) > batch_s * 1e9

    groups = Counter()
    for span in spans:
        groups[span["group"]] += own[span["index"]]["wall"]
    assert dict(groups) == measurement["owner_self_wall_ns_by_group"]
    assert sum(groups.values()) == measurement["owner_wall_ns"]
    assert sum(part["wall_ns"] for part in measurement["intervals"]) == measurement["owner_wall_ns"]
    assert [part["physics_step"] for part in measurement["intervals"]] == [
        None,
        *timing["observer_steps"],
        None,
    ]
    return {
        "seed": registration["scene"]["seed"],
        "budget_wall_s": batch_s,
        "wait_scope_operations": {"all": operations, "notices_in_wait": 2 * len(raw_steps)},
        "ledger_negative_controls": checked_controls,
        "backend_steps": timing["observer_steps"],
        "hard_monitors": len(monitors),
        "batch_wall_ns": measurement["owner_wall_ns"],
        "batch_cpu_ns": measurement["owner_cpu_ns"],
        "exclusive_wall_ns": dict(groups),
        "budget_overshoot_from_capture_end_ns": capture_wall - batch_s * 1e9,
        "operation_notifications_wall_ns": sum(
            own[span["index"]]["wall"] for span in step_notices + cache_notices
        ),
        "sample_probe_wall_ns": sum(
            own[span["index"]]["wall"]
            for span in spans
            if span["label"] == "sample_physical_observation"
        ),
        "batch_installation_delta_wall_ns": timing["claim_window_wall_ns_with_installation"]
        - measurement["owner_wall_ns"],
        "cache_capture": {
            "operation_id": raw_steps[-1][1]["operation_id"],
            "end_physics_step": last,
            "end_notice_wall_ns": capture_wall,
            "end_notice_cpu_ns": capture_cpu,
            "whole_update_wall_ns": update["inclusive_wall_ns"],
        },
        "frame": frame_receipts(
            raw, ledger, captures, registration["scene"]["scene_parameters"]["camera"], 1 / 240
        ),
    }


if __name__ == "__main__":
    assert covered(2, 9, [(0, 4), (3, 7), (8, 19), (20, 30)]) == 6
    assert covered(2, 9, []) == 0
    manifest = read(HERE / "plan.json")["input_sha256"]
    assert all(sha(ROOT / name) == digest for name, digest in manifest.items())
    results = [profile(CACHE / name) for name in PROFILES]
    assert len({result["seed"] for result in results}) == 2
    assert all(sha(ROOT / name) == digest for name, digest in manifest.items())
    print(
        json.dumps(
            {
                "verified_inputs": len(manifest),
                "profiles": results,
                "interval_union_controls": 2,
                "formal_b0_added": 0,
                "new_cloud_requests": 0,
                "new_simulation_runs": 0,
            },
            indent=2,
            sort_keys=True,
        )
    )
