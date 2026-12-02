"""Cold-read the vector-depth worker without opening a renderer or a model connection."""

import argparse
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
PRIVATE = CACHE / "b0-vector-depth-worker-admission-01"
CHECK = CACHE / "b0-vector-depth-worker-admission-check-01"
OLDER = HERE.parent / "round-proposal-b0-capture-float-native-20261202"
CANDIDATE = CACHE / "live-sol62-role-vector-depth-offline-01/candidate"
RAW = PRIVATE / "case/raw_episode_v3"
BUNDLE = "0b21eb96e48c8cfdcccc8f22722dc3ddb46e743da2a9c90a7289d656463f8941"
sys.path.insert(0, str(OLDER))

import read_float_wait as prior  # noqa: E402

sha, read = prior.sha, prior.read


def worker_record(worker, registration, sources):
    database = (PRIVATE / worker["database_directory"] / "jobs.sqlite").resolve(strict=True)
    with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as conn:
        assert conn.execute("PRAGMA quick_check").fetchone() == ("ok",)
        [(job_id, status, seed, attempt, timeout, manifest)] = conn.execute(
            "SELECT job_id, status, seed, attempt, timeout_seconds, manifest_json "
            "FROM simulation_jobs"
        )
        assert (job_id, status, attempt, timeout) == (worker["job_id"], worker["status"], 1, 120)
        assert seed == registration["scene"]["seed"]
        [(result,)] = conn.execute("SELECT result FROM simulation_job_attempts WHERE attempt=1")
        assert result == worker["attempt_result"]
        [(lease, released)] = conn.execute(
            "SELECT lease_id, released_at IS NOT NULL FROM simulation_job_leases"
        )
        assert (lease, released) == (worker["lease_id"], 1)
        events = [
            row[0]
            for row in conn.execute(
                "SELECT event_type FROM simulation_job_events ORDER BY stream_sequence"
            )
        ]
    assert events[:3] == ["job_created", "job_queued", "job_leased"]
    actual = json.loads(manifest)
    assert actual["pilot_assignment"]["role_bundle_hash"] == BUNDLE
    assert actual["source_hashes"] == sources
    assert actual["compiled_scene_sha256"] == registration["scene_xml_sha256"]
    return {"status": status, "attempt": attempt, "released_leases": 1, "events": events}


def readback():
    plan = read(HERE / "plan.json")["input_sha256"]
    assert all(sha(ROOT / path) == pinned for path, pinned in plan.items())
    assert (CHECK / "native.exit").read_text().strip() == "0"
    for stage in ("control", "verify-role", "register-reset-01"):
        assert (CHECK / f"{stage}.exit").read_text().strip() == "0"
    native_role = read(PRIVATE / "role.json")
    assert native_role == read(CHECK / "verify-role.json")
    sources = native_role["inventory"]
    assert len(sources) == 53 and all(sha(CANDIDATE / name) == pin for name, pin in sources.items())
    assert read(PRIVATE / "actual-worker-sources.json") == sources
    registration = read(PRIVATE / "registration.json")
    reference = read(PRIVATE / "reference-ledger.json")
    assert len(reference["g4_allocations"]) == len(reference["g4_reset_rows"]) == 13
    assert registration["bundle_hash"] == native_role["bundle_hash"] == BUNDLE
    assert registration["references_compared"] == reference["current_references"]
    assert (
        registration["nearest_reference"]["axis_gap_m"]
        > registration["geometry_radius_limit_m"]
        == 0.002
    )
    worker = read(PRIVATE / "worker-source.json")
    assert worker["research_acceptance"] == "NOT_ACCEPTED"
    ledger = worker_record(worker, registration, sources)
    timing = read(PRIVATE / "native-timing.json")
    assert timing["cloud_requests"] == timing["commands"] == timing["formal_credited"] == 0
    assert read(PRIVATE / "case/commands.json") == read(PRIVATE / "case/fault-events.json") == []
    assert not read(PRIVATE / "physical.json")["safety_events"]
    assert "llvmpipe" in read(PRIVATE / "egl.json")["renderer"].lower()
    with patch.object(prior, "TRIAL", PRIVATE):
        timing_parts = prior.rebuild_wait(timing, RAW)
    assert registration["maximum_batch_wall_s"] == 8 / 240
    return {
        "scene_seed": registration["scene"]["seed"],
        "bundle_hash": BUNDLE,
        "g4_allocations_excluded": len(reference["g4_allocations"]),
        "references_compared": registration["references_compared"],
        "role_sources_checked": len(sources),
        "controller": ledger,
        "latest": timing_parts,
        "budget_s": registration["maximum_batch_wall_s"],
        "native_real_time_pass": timing_parts["owner_wall_ns"] <= 1e9 * 8 / 240,
        "formal_b0_added": 0,
        "cloud_requests": 0,
        "commands": 0,
        "raw_evidence_sha256": {
            path: sha(PRIVATE / path)
            for path in (
                "native-timing.json",
                "actual-worker-sources.json",
                "reference-ledger.json",
                "case/raw_episode_v3/allocation-ledger.json",
                "case/raw_episode_v3/raw-artifacts.json",
            )
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = readback()
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")
