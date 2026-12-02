"""Measure authentic archived supervision decoding without opening an active runtime."""

import argparse
import cProfile
import hashlib
import json
import os
import pstats
import shutil
import signal
import sqlite3
import subprocess
import sys
import time
from contextlib import closing
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAN = HERE / "plan.json"
CACHE = Path("cache/research/proposal-all-tests-sol62-20261130")
SOURCE = (
    CACHE
    / "closure-remaining-retests-01/closure-08/basetemp"
    / "test_local_new_schema_ignores_0/sqlite-1"
)
SHADOW = CACHE / "closure-supervision-codec-historical-src-01"
OUTPUT = CACHE / "closure-supervision-codec-cost-01"
DATABASE_FILES = ("runtime.db", "events.db", "events.db-wal", "events.db-shm")
APP = "cloud_edge_robot_arm"
FUNCTIONS = {
    "from_payload",
    "_history",
    "_replay_supervision",
    "_replay_bootstrap",
    "_semantic",
    "_copy",
    "decode_local_payload",
}


def read(path):
    return json.loads(path.read_bytes())


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def file_digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write(path, payload):
    with path.open("x") as stream:
        json.dump(payload, stream, sort_keys=True, indent=2)
        stream.write("\n")


def verify_tree(plan):
    for item in plan["input_pins"]:
        path = Path(item["path"])
        assert path.stat().st_size == item["bytes"] and file_digest(path) == item["sha256"], path
    source_ref = plan["historical_commit"]
    assert (
        subprocess.check_output(
            ["git", "rev-parse", f"{source_ref}^{{tree}}"],
            text=True,
        ).strip()
        == plan["historical_tree"]
    )
    objects = subprocess.check_output(
        ["git", "ls-tree", "-rz", source_ref, "--", "src", "pyproject.toml"]
    )
    manifest = {}
    for item in objects.rstrip(b"\0").split(b"\0"):
        meta, filename = item.split(b"\t", 1)
        mode, type_name, object_id = meta.split()
        assert mode in (b"100644", b"100755") and type_name == b"blob"
        relative = filename.decode()
        path = SHADOW / relative
        assert path.is_file() and not path.is_symlink() and path.stat().st_mode & 0o222 == 0
        raw = path.read_bytes()
        git_id = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
        assert git_id == object_id.decode(), path
        manifest[relative] = sha(raw)
    assert manifest.keys() == {
        str(path.relative_to(SHADOW)) for path in SHADOW.rglob("*") if path.is_file()
    }
    drift = {}
    for pin in plan["source_pins"]:
        path = Path(pin["path"])
        expected = subprocess.check_output(["git", "show", f"{source_ref}:{path}"])
        assert sha(expected) == pin["trial_sha256"]
        assert file_digest(path) == pin["comparison_sha256"]
        drift[str(path)] = pin["trial_sha256"] != pin["comparison_sha256"]
    return manifest, drift


def transaction_rows(connection, table):
    return connection.execute(
        f"SELECT operation_id, operation_sha256, phase, row_revision, event_record_hash, "
        f"event_receipt_hash, job_receipt_hash FROM {table} ORDER BY rowid"
    ).fetchall()


def extract_inputs():
    evidence, scratch = OUTPUT / "evidence", OUTPUT / "scratch"
    evidence.mkdir()
    scratch.mkdir()
    originals = {}
    for name in DATABASE_FILES:
        source = SOURCE / name
        assert source.is_file() and not source.is_symlink()
        originals[name] = file_digest(source)
        shutil.copy2(source, evidence / name)
        shutil.copy2(evidence / name, scratch / name)
        assert file_digest(scratch / name) == originals[name]
    assert all(file_digest(SOURCE / name) == original for name, original in originals.items())
    with (
        closing(
            sqlite3.connect((scratch / "runtime.db").resolve().as_uri() + "?mode=ro", uri=True)
        ) as jobs,
        closing(
            sqlite3.connect((scratch / "events.db").resolve().as_uri() + "?mode=ro", uri=True)
        ) as events,
    ):
        for connection in (jobs, events):
            connection.execute("PRAGMA query_only=ON")
        job_rows = transaction_rows(jobs, "simulation_local_publications_v1")
        event_rows = transaction_rows(events, "visual_local_publications_v1")
        assert len(job_rows) == 13 and job_rows == event_rows
        (latest,) = events.execute(
            "SELECT CAST(value_json AS BLOB) FROM visual_local_tasks_v1 "
            "WHERE category='supervision'"
        ).fetchall()
        (latest_raw,) = latest
        latest = json.loads(latest_raw)
        originals["supervision_raw"] = sha(latest_raw)
        revisions = {}
        for row in job_rows[-5:]:
            operation_id, _, phase, *_ = row
            assert phase == "COMPLETE"
            (saved,) = jobs.execute(
                "SELECT CAST(payload_json AS BLOB) FROM simulation_local_publications_v1 "
                "WHERE operation_id=?",
                (operation_id,),
            ).fetchone()
            update = json.loads(saved)["complete_updates"].get("supervision")
            if update is not None:
                value = update["value"]
                assert value["schema_version"] == "visual.supervision.record.local.v1"
                assert value["original_time"] == latest["original_time"]
                revision = value["payload"]["revision"]
                assert revision not in revisions
                revisions[revision] = (value, sha(saved))
        assert revisions[3][0] == latest
        assert len(latest["payload"]["history"]) == latest["payload"]["revision"] == 3
        last = latest["payload"]["history"][-1]
        assert last["request"]["payload"]["kind"] == "RESERVE_PLAN"
    for number in (0, 3):
        payload, parent = revisions[number]
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        (OUTPUT / f"supervision-{number}.json").write_text(canonical)
        originals[f"S{number}_parent_publication"] = parent
    (OUTPUT / "supervision-3.original.json").write_bytes(latest_raw)
    originals["S3_original_bytes"] = len(latest_raw)
    originals["S0_serialized_bytes"] = (OUTPUT / "supervision-0.json").stat().st_size
    originals["S3_serialized_bytes"] = (OUTPUT / "supervision-3.json").stat().st_size
    write(OUTPUT / "extraction.json", originals)
    return originals


def prohibit_network(event, _args):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
        raise PermissionError("the archived codec comparison is offline")


def package_provenance(root, manifest):
    imported = {}
    for name, module in list(sys.modules.items()):
        if name != APP and not name.startswith(APP + "."):
            continue
        location = Path(module.__file__).resolve()
        relative = str(location.relative_to(root))
        assert relative.startswith("src/") and file_digest(location) == manifest[relative]
        imported[relative] = manifest[relative]
    return imported


def codec_child(mode, root, workspace):
    sys.addaudithook(prohibit_network)
    manifest = read(workspace / "historical-manifest.json")
    source = workspace / {
        "parse": "supervision-3.original.json",
        "early": "supervision-0.json",
    }.get(mode, "supervision-3.json")
    raw = source.read_bytes()
    if mode == "parse":
        started, cpu = time.perf_counter_ns(), time.process_time_ns()
        payload = json.loads(raw)
        elapsed, used = time.perf_counter_ns() - started, time.process_time_ns() - cpu
        assert payload["schema_version"] == "visual.supervision.record.local.v1"
        assert payload["payload"]["revision"] == 3 and json.loads(json.dumps(payload)) == payload
        write(
            workspace / "parse.result.json", {"bytes": len(raw), "wall_ns": elapsed, "cpu_ns": used}
        )
        return
    from cloud_edge_robot_arm.repositories.event_autonomy.visual_supervision import (
        LocalVisualSupervisionRecord,
        VisualSupervisionRecord,
    )

    payload = json.loads(raw)
    profile = cProfile.Profile() if mode == "profile" else None
    negative = mode == "tamper"
    if negative:
        last = payload["payload"]["history"][-1]
        field = last["request"]["payload"]["expected_record_hash"]
        assert len(field) == 64
        last["request"]["payload"]["expected_record_hash"] = (
            format(int(field[0], 16) ^ 1, "x") + field[1:]
        )
    write(
        workspace / f"{mode}.entered.json",
        {
            "bytes": len(raw),
            "input_sha256": sha(raw),
            "imports": package_provenance(root, manifest),
        },
    )
    started, cpu = time.perf_counter_ns(), time.process_time_ns()
    rejected = None
    if profile:
        profile.enable()
    try:
        record = VisualSupervisionRecord.from_payload(payload)
    except ValueError as error:
        if not negative or "prestate" not in str(error):
            raise
        rejected = str(error)
    finally:
        if profile:
            profile.disable()
    elapsed, used = time.perf_counter_ns() - started, time.process_time_ns() - cpu
    if negative:
        assert rejected is not None
    else:
        assert (
            type(record) is LocalVisualSupervisionRecord and json.loads(record.to_json()) == payload
        )
        assert record.revision == (0 if mode == "early" else 3)
    result = {
        "wall_ns": elapsed,
        "cpu_ns": used,
        "input_sha256": sha(raw),
        "imports": package_provenance(root, manifest),
        "controlled_rejection": rejected,
    }
    if profile:
        stats = []
        for (path, line, name), (primitive, total, self_s, inclusive_s, _callers) in pstats.Stats(
            profile
        ).stats.items():
            if path.endswith("/vision/local_temporal.py") and name in FUNCTIONS:
                stats.append(
                    {
                        "function": name,
                        "line": line,
                        "primitive_calls": primitive,
                        "total_calls": total,
                        "self_s": self_s,
                        "inclusive_s": inclusive_s,
                    }
                )
        result["measured_functions"] = sorted(stats, key=lambda row: row["function"])
    write(workspace / f"{mode}.result.json", result)


def run_case(mode, deadline):
    env = {
        **os.environ,
        "PYTHONPATH": str((SHADOW / "src").resolve()),
        "PYTHONNOUSERSITE": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "BIGSMALL_VLM_ALLOW_PAID_CALL": "false",
        "REAL_MOTION_DISPATCH_ENABLED": "false",
    }
    argv = [
        str(Path(sys.executable).absolute()),
        str(Path(__file__).resolve()),
        "--child",
        mode,
        "--shadow",
        str(SHADOW.resolve()),
        "--output",
        str(OUTPUT.resolve()),
    ]
    with (OUTPUT / f"{mode}.stdout").open("x") as log:
        remaining = min(15, deadline - time.monotonic() - 2)
        assert remaining > 0
        write(OUTPUT / f"{mode}.launch.json", {"argv": argv, "wall_limit_s": remaining})
        start = time.monotonic()
        process = subprocess.Popen(
            argv,
            cwd=OUTPUT.resolve(),
            env=env,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        timed_out = False
        try:
            process.wait(timeout=remaining)
        except subprocess.TimeoutExpired:
            timed_out = True
        finally:
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait()
    row = {
        "case": mode,
        "exit_code": process.returncode,
        "external_timeout": timed_out,
        "elapsed_s": time.monotonic() - start,
        "entered_codec": (OUTPUT / f"{mode}.entered.json").is_file(),
        "result_present": (OUTPUT / f"{mode}.result.json").is_file(),
    }
    write(OUTPUT / f"{mode}.exit.json", row)
    return row


def run():
    start = time.monotonic()
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    plan = read(PLAN)
    manifest, drift = verify_tree(plan)
    OUTPUT.mkdir(mode=0o700)
    write(OUTPUT / "historical-manifest.json", manifest)
    files = extract_inputs()
    deadline = start + plan["experimental_budget"]["wall_total_s"]
    cases = [run_case(mode, deadline) for mode in ("parse", "early", "late")]
    early, late = cases[1:]
    if early["exit_code"] == 0 and late["entered_codec"]:
        cases.append(run_case("profile", deadline))
    if late["exit_code"] == 0:
        cases.append(run_case("tamper", deadline))
    write(
        OUTPUT / "terminal.json",
        {
            "elapsed_s": time.monotonic() - start,
            "cases": cases,
            "input_receipts": files,
            "historic_git_tree": plan["historical_tree"],
            "source_drift": drift,
            "source_pins_verified": len(plan["source_pins"]),
            "exact_archived_source_files": len(manifest),
            "pytest_node_launches": 0,
            "actual_cloud_calls": 0,
        },
    )
    print(json.dumps(cases))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--child", choices=("parse", "early", "late", "profile", "tamper"))
    parser.add_argument("--shadow", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.child:
        codec_child(args.child, args.shadow, args.output)
    else:
        run()
