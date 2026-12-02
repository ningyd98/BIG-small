"""Independently check sealed-file, lease, queue and native timing observations."""

import errno
import hashlib
import json
import statistics
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
PRIVATE = CACHE / "b0-enforced-generation-feasibility-01"
RUN = CACHE / "b0-capture-float-native-01/native"
ARCHIVED = ("b0-native-wait-eight-step-profile-01", "b0-bootstrap-exact-row-native-01")


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_receiver(receipt):
    epoch = receipt["receiver_epoch"]
    current, active, expected = "A", True, 1
    acceptance, last = [], -1
    for row in receipt["receiver_events"]:
        assert row["time_ns"] >= last
        last = row["time_ns"]
        if row["op"] == "REVOKE_ACK":
            assert row["generation"] == current and active
            active = False
        elif row["op"] == "PUBLISH":
            assert row["generation"] == "B" and not active
            current, active, expected = "B", True, 1
        else:
            assert row["op"] == "COMMIT"
            good = (
                row["epoch"] == epoch
                and row["time_ns"] < row["expires_ns"]
                and active
                and row["sequence"] == expected
                and row["generation"] == current
                and row["connected"]
            )
            assert row["accepted"] == good
            if good:
                expected += 1
                acceptance.append((row["generation"], row["sequence"]))
    assert acceptance == [("A", 1), ("B", 1)]
    return {
        "accepted": len(acceptance),
        "rejected": len(
            [row for row in receipt["receiver_events"] if row.get("accepted") is False]
        ),
        "recorded_events": len(receipt["receiver_events"]),
    }


def source_controls(mode, earlier_epoch):
    directory = PRIVATE / mode
    result = read(directory / "result.json")
    assert len({result["publisher_pid"], result["worker_pid"], result["revoker_pid"]}) == 3
    assert result["old_receiver_epoch"] == earlier_epoch
    assert result["receiver_epoch"] != earlier_epoch
    sealed = result["generations"]
    assert all(record["seals"] == 15 for group in sealed.values() for record in group.values())
    assert sealed["A"]["module"]["sha256"] != sealed["B"]["module"]["sha256"]
    phases = result["write_controls"]
    for key in ("write", "pwrite", "shrink", "grow", "map_shared_write"):
        assert phases[key] == errno.EPERM
    assert phases["pid"] == result["revoker_pid"] and phases["private_copy_writable"]
    assert (
        result["writable_mapping_errno"] == errno.EBUSY
        and result["future_only_writable_mapping_changed_bytes"]
    )
    loader = result["ordinary_loader_counterexample"]
    ordinary = Path(loader["ordinary"]["origin"])
    assert ordinary.parent == directory and sha(ordinary) == loader["ordinary"]["sha256"]
    assert loader["pid"] == result["worker_pid"] and loader["sealed"] == sealed["A"]["module"]
    assert loader["ordinary"]["value"] == "ordinary-b" and loader["sealed_value"] == "ordinary-a"
    assert result["path_change_rejected_by_original_checker"]
    lease = result["sqlite_revoke"]
    assert lease["pid"] == result["revoker_pid"] and lease["release"]
    assert lease["cached_permission_after_release"] and lease["ordinary_recheck_rejected"]
    assert (directory / lease["sqlite_path"]).is_file()
    return {
        "sealed_writes_refused": 5,
        "ordinary_loader_mismatch": True,
        "future_write_not_sufficient": True,
        "lease_read_wall_ns": lease["normal_check_wall_ns"],
        "lease_fresh_reject_wall_ns": lease["fresh_reject_wall_ns"],
        "receiver": verify_receiver(result),
        "input_receipt_sha256": sha(directory / "result.json"),
    }, result["receiver_epoch"]


def queue_summary(mode):
    directory = PRIVATE / f"queue-{mode}"
    report = read(directory / "result.json")
    assert len(report["submitted"]) == len(report["received"]) == 24
    assert report["phase_ns"] == round(8 / 240 * 1e9)
    assert report["maximum_observed_backlog"] <= report["queue_capacity"] == 2
    assert report["delayed_consumer_backpressure_ns"] >= 35_000_000
    assert report["delayed_consumer_ack_sequence"] == [0, 1, 2]
    assert report["consumer_failed_after_write_before_ack"] == 17
    assert (
        report["restart_rejected_reusing_unacknowledged_files"]
        and report["truncated_frame_rejected"]
    )
    assert not (directory / "no-ack/0000/ack.json").exists()
    timings = []
    for index, (sent, receipt) in enumerate(
        zip(report["submitted"], report["received"], strict=True)
    ):
        assert index == sent["sequence"] == receipt["seq"]
        assert sent["scheduled_ns"] == report["first_production_ns"] + index * report["phase_ns"]
        assert (
            receipt["enqueue_start_ns"]
            == sent["enqueue_start_ns"]
            <= receipt["decode_start_ns"]
            <= receipt["files_durable_ns"]
            <= receipt["ack_sent_ns"]
        )
        output = directory / "normal" / f"{index:04d}"
        saved = read(output / "ack.json")
        assert {k: v for k, v in receipt.items() if k != "ack_sent_ns"} == saved
        original = CACHE / ARCHIVED[index % 2] / "case/raw_episode_v3/frames/acquisition-5"
        assert all(
            sha(original / name) == sha(output / name) == expected
            for name, expected in receipt["source_sha256"].items()
        )
        timings.append(receipt["ack_sent_ns"] - sent["scheduled_ns"])
    return {
        "acknowledged": len(timings),
        "ack_wall_median_ns": statistics.median(timings),
        "ack_wall_peak_ns": max(timings),
        "acks_later_than_8_step_budget": sum(t > report["phase_ns"] for t in timings),
        "capacity": report["queue_capacity"],
        "peak_observed_backlog": report["maximum_observed_backlog"],
        "backpressure_ns": report["delayed_consumer_backpressure_ns"],
        "lost_ack_rejected": True,
        "receipt_sha256": sha(directory / "result.json"),
    }


def main():
    manifest = read(HERE / "plan.json")["input_sha256"]
    assert all(sha(ROOT / name) == value for name, value in manifest.items())
    checks, earlier = {}, "no-prior-epoch"
    queues = {}
    for group in ("A", "B"):
        assert all((PRIVATE / f"{tag}{group}.exit").read_text() == "0\n" for tag in ("", "queue-"))
        checks[group], earlier = source_controls(group, earlier)
        queues[group] = queue_summary(group)
    actual_source = read(RUN / "actual-worker-sources.json")
    loaded = read(RUN / "imported-project.json")
    assert len(actual_source) == 53
    assert all(actual_source[name] == loaded[name] for name in set(actual_source) & set(loaded))
    timing = read(RUN / "native-timing.json")["measurement"]
    groups = timing["owner_self_wall_ns_by_group"]
    assert sum(groups.values()) == timing["owner_wall_ns"]
    guards = sum(groups[key] for key in ("source_files", "lease_owner", "other_guard"))
    recording = sum(groups[key] for key in ("physics_control", "recorder_observer", "rgbd"))
    target = 8 / 240 * 1e9
    raw = {
        "whole_wall_ns": timing["owner_wall_ns"],
        "excluding_three_guard_groups_ns": timing["owner_wall_ns"] - guards,
        "physical_recording_rgbd_wall_ns": recording,
        "budget_wall_ns": target,
        "eligible": timing["owner_wall_ns"] <= target,
        "observed_groups": groups,
    }
    print(
        json.dumps(
            {
                "three_process_controls": checks,
                "durable_frame_queue": queues,
                "native": raw,
                "bound_source_files": len(actual_source),
                "observed_loaded_files": len(loaded),
                "loaded_but_not_in_worker_source_inventory": dict(
                    Counter(Path(name).parts[0] for name in set(loaded) - set(actual_source))
                ),
                "sealed_objects_proven": True,
                "ordinary_import_bound_to_sealed_generation": False,
                "private_serial_receiver_verified": True,
                "real_sqlite_lease_and_receiver_in_same_commit_domain": False,
                "new_physical_runs": 0,
                "cloud_requests": 0,
                "formal_b0_added": 0,
            },
            sort_keys=True,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
