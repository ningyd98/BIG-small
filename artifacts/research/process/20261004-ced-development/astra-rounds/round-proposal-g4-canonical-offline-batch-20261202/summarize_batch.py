"""Report a batch from its retained ledger, cold receipts and immutable pool."""

import json
import shutil
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from batch_gate import inventory, read, sha  # noqa: E402
from run_batch import PRIVATE, PROTOCOL  # noqa: E402


def summarize():
    started = time.monotonic_ns()
    launch = int((PRIVATE / "launcher.exit").read_text())
    header = read(PROTOCOL / "generation.json")
    ledger = Path(header["allocation_directory"])
    origin = Path(header["origin_directory"])
    prior = read(PRIVATE / "admission-before.json")
    assert all(
        sha(ledger / name) == digest for name, digest in prior["before_allocation_sha256"].items()
    )
    assert all(
        sha(Path(name)) == digest for name, digest in header["predecessor_evidence_hashes"].items()
    )
    assert all(sha(origin / name) == digest for name, digest in header["payload_hashes"].items())
    pools = read(origin / "pools.json")["recovery"]
    schedules = read(origin / "schedules.json")
    assert len(pools) == len(schedules) == 200
    new_trials = {}
    counts = Counter()
    strata = defaultdict(Counter)
    bytes_scanned = 0
    for row in pools:
        name = row["assignment_id"]
        allocation = ledger / f"{name}-attempt-1.json"
        status = "UNALLOCATED"
        if allocation.is_file():
            record = read(allocation)
            raw = Path(record["output"])
            if allocation.name in prior["before_allocation_sha256"]:
                status = read(raw / "result.json")["status"]
            else:
                trial = PRIVATE / name
                assert raw == trial / "raw"
                retained = inventory(raw) if raw.is_dir() else {}
                bytes_scanned += sum(item["bytes"] for item in retained.values())
                a, b = trial / "cold-a.json", trial / "cold-b.json"
                observed = (
                    read(raw / "result.json")["status"] if "result.json" in retained else None
                )
                status = "INCOMPLETE"
                receipt = None
                if a.is_file() and b.is_file() and a.read_bytes() == b.read_bytes():
                    receipt = read(a)
                    assert receipt["raw_inventory"] == retained
                    assert receipt["allocation_sha256"] == sha(allocation)
                    status = receipt["status"]
                new_trials[name] = {
                    "status": status,
                    "native_status": observed,
                    "native_process": read(trial / "process.json")
                    if (trial / "process.json").is_file()
                    else None,
                    "receipt_sha256": sha(a) if receipt else None,
                    "allocation_sha256": sha(allocation),
                    "wall_upper_ns": receipt["wall"]["fault_to_terminal_upper_ns"]
                    if receipt
                    else None,
                    "physical": receipt["physical"]["independent_outcome"]
                    if receipt and receipt["physical"]
                    else None,
                    "placement": receipt["placement"] if receipt else None,
                    "retained_files": retained,
                }
        counts[status] += 1
        direction = schedules[name]["fault"]["parameters"]["direction_y"]
        strata[(row["stratum_id"], direction)][status] += 1

    return {
        "launcher_exit": launch,
        "pool_counts": dict(counts),
        "by_stratum": [
            {"stratum_id": key, "direction_y": direction, "counts": dict(counts)}
            for (key, direction), counts in sorted(strata.items())
        ],
        "historical_input_files_unchanged": len(header["predecessor_evidence_hashes"]),
        "new_trials": new_trials,
        "formal_online_g4_added": 0,
        "scanned_new_raw_bytes": bytes_scanned,
        "inventory_wall_ns": time.monotonic_ns() - started,
        "free_bytes_before": prior["free_bytes"],
        "free_bytes_after": shutil.disk_usage(PRIVATE).free,
    }


if __name__ == "__main__":
    print(json.dumps(summarize(), ensure_ascii=False, indent=2, sort_keys=True))
