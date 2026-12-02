"""Replay the exclusive time partition for the original eight-step B0 capture."""

import hashlib
import json
import runpy
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
TRIAL = (
    ROOT / "cache/research/proposal-all-tests-sol62-20261130/b0-vector-depth-worker-admission-01"
)
RAW = TRIAL / "case/raw_episode_v3"
BRIDGE = HERE.parent / "round-proposal-b0-vector-depth-worker-admission-20261202"
MONITOR = HERE.parent / "round-proposal-b0-native-monitor-floor-20261202"
GUARDS = ("source_files", "lease_owner", "other_guard")
BODY = ("physics_control", "recorder_observer", "rgbd")
MONITOR_LABEL = "_VisualEpisode.monitor_physics_state"


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def partition(spans):
    children = defaultdict(list)
    for span in spans:
        children[span["parent"]].append(span)
    [root] = children[None]
    segments = []
    for span in spans:
        cursor = span["start_wall_ns"]
        for child in sorted(children[span["index"]], key=lambda row: row["start_wall_ns"]):
            start, end = child["start_wall_ns"], child["end_wall_ns"]
            assert cursor <= start <= end <= span["end_wall_ns"]
            segments.append((cursor, start, span))
            cursor = end
        segments.append((cursor, span["end_wall_ns"], span))
    cursor = root["start_wall_ns"]
    for start, end, _ in sorted(
        (row for row in segments if row[0] < row[1]), key=lambda row: row[:2]
    ):
        assert cursor == start
        cursor = end
    assert cursor == root["end_wall_ns"]
    return root, segments


def describe(interval, start, segments):
    end = start + interval["wall_ns"]
    costs = Counter()
    monitor_ns = 0
    for left, right, span in segments:
        overlap = min(end, right) - max(start, left)
        if overlap > 0:
            costs[span["group"]] += overlap
            if span["label"] == MONITOR_LABEL:
                monitor_ns += overlap
    assert sum(costs.values()) == end - start
    assert costs == Counter(interval["wall_self_ns_by_group"])
    row = {
        "marker": interval["end_marker"],
        "physics_step": interval["physics_step"],
        "wall_ns": end - start,
        "exclusive_ns": dict(costs),
        "monitor_within_recorder_ns": monitor_ns,
        "remain_without_sources_ns": end - start - costs["source_files"],
        "remain_without_sources_and_lease_ns": end
        - start
        - costs["source_files"]
        - costs["lease_owner"],
        "remain_without_all_three_guard_groups_ns": end
        - start
        - sum(costs[group] for group in GUARDS),
        "physics_recording_rgbd_ns": sum(costs[group] for group in BODY),
    }
    return end, row


def reconstruct():
    plan = read(HERE / "plan.json")
    for path, pin in plan["input_sha256"].items():
        assert sha(ROOT / path) == pin, path
    bridge = runpy.run_path(str(BRIDGE / "read_vector_wait.py"))
    ledger = read(RAW / "allocation-ledger.json")
    ledger_helpers = runpy.run_path(str(MONITOR / "read_native_monitor.py"))
    timing_document = read(TRIAL / "native-timing.json")
    timing = timing_document["measurement"]
    all_events = ledger["backend_operation_ledger"]
    operation_pairs = ledger_helpers["wait_operations"](all_events, 120, 128)
    assert len(operation_pairs) == 17
    spans = timing["spans"]
    assert len(spans) == 218 and timing["other_threads"] == []
    assert {span["thread"] for span in spans} == {timing["owner_thread"]}
    ledger_helpers["exclusive"](spans, timing["owner_thread"])
    native = bridge["readback"]()
    root, segments = partition(spans)
    cursor = root["start_wall_ns"]
    series = []
    for interval in timing["intervals"]:
        cursor, row = describe(interval, cursor, segments)
        series.append(row)
    assert cursor == root["end_wall_ns"]
    assert len(series) == 10
    assert [row["physics_step"] for row in series] == [None, *range(121, 129), None]
    totals = Counter()
    for row in series:
        totals.update(row["exclusive_ns"])
    budget_ns = native["budget_s"] * 1e9
    total_ns = sum(totals.values())
    body_lower_bound_ns = sum(totals[group] for group in BODY)
    remaining_ns = total_ns - sum(totals[group] for group in GUARDS)
    assert totals == Counter(native["latest"]["groups"])
    assert total_ns == native["latest"]["owner_wall_ns"] == 364_620_620
    assert body_lower_bound_ns == 42_467_046 and remaining_ns == 53_291_484
    assert budget_ns < body_lower_bound_ns < remaining_ns
    calls = native["latest"]["calls"]
    assert calls["VisualWorkerRuntime._validate_role_sources"] == 18
    assert calls["VisualWorkerRuntime._read_lease"] == 18
    assert calls["SQLiteEventAutonomyRepository._visual_bootstrap_locked"] == 74
    return {
        "scene_seed": native["scene_seed"],
        "spans": len(spans),
        "intervals": series,
        "exclusive_ns": dict(totals),
        "calls": calls,
        "owner_wall_ns": total_ns,
        "budget_ns": budget_ns,
        "remaining_if_three_guard_groups_free_ns": remaining_ns,
        "physics_recording_rgbd_ns": body_lower_bound_ns,
        "monitor_within_recorder_ns": sum(row["monitor_within_recorder_ns"] for row in series),
        "capture_end_nested_ns": native["latest"]["capture_end"]["wall"],
        "wait_operation_count": len(operation_pairs),
        "source_inventory_files": native["role_sources_checked"],
        "cloud_requests": native["cloud_requests"],
        "commands": native["commands"],
        "formal_b0_added": native["formal_b0_added"],
        "input_receipts_sha256": native["raw_evidence_sha256"],
    }


if __name__ == "__main__":
    print(json.dumps(reconstruct(), ensure_ascii=False, indent=2, sort_keys=True))
