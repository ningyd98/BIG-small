"""Audit archived precommit inputs without assigning an exact timestamp to an interval."""

import argparse
import hashlib
import json
import runpy
import sys
from dataclasses import asdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
ARCHIVE = CACHE / "g3-translated-method-development-01"
COLLECTION = HERE.parent / "round-proposal-g3-common-method-development-20261201"


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def verify_runtime(assigned):
    runtime_src = Path(read(assigned / "P/truth/data.json")["sys_path"][1])
    runtime = runtime_src.parent
    assert runtime_src == runtime / "src" and runtime == runtime.resolve()
    manifest = read(CACHE / "g3-common-method-development-01/runtime-tree-manifest.json")
    assert all(sha(runtime / path) == digest for path, digest in manifest.items())
    for slot in ("P", "N"):
        files = read(assigned / slot / "truth/data.json")["actual_imports"]
        assert all(manifest[row["file"]] == row["sha256"] for row in files.values())
    sys.path[:0] = [str(runtime_src), str(runtime), str(COLLECTION)]
    tools = runpy.run_path(str(COLLECTION / "blind_gate.py"))
    for name in ("native_action_contract", "validate_b3", "validate_evidence"):
        actual = Path(tools[name].__code__.co_filename)
        assert sha(actual) == manifest[actual.relative_to(runtime).as_posix()]
    return tools, len(manifest)


def audit_one(assigned, slot, tools):
    folder = assigned / slot
    seal_file = folder / "capture-seal.json"
    seal = read(seal_file)
    packet_file = folder / "blind/input.json"
    truth_file = folder / "truth/data.json"
    assert sha(packet_file) == seal["blind_sha256"] and sha(truth_file) == seal["truth_sha256"]
    packet = read(packet_file)
    assert folder.name == packet["slot"] == seal["slot"]
    frame, snapshot, contract, action_binding, _, clock = tools["reconstruct"](packet)
    endpoints = (packet["guard"]["before_utc"], packet["guard"]["after_utc"])
    check = {}
    for method, function in (("B3", "validate_b3"), ("JOINT", "validate_evidence")):
        verdicts = [
            asdict(tools[function](
                contract,
                tools["utc"](timestamp),
                snapshot.context_hash,
                frame.calibration_version,
                online_evidence=snapshot,
            ))
            for timestamp in endpoints
        ]
        def plain(value):
            return json.loads(json.dumps(value, sort_keys=True))
        originals = read(ARCHIVE / "records-cold" / f"{slot}.methods.json")
        assert sha(ARCHIVE / "records" / f"{slot}.methods.json") == (
            sha(ARCHIVE / "records-cold" / f"{slot}.methods.json")
        )
        assert plain(verdicts[0]) == plain(verdicts[1]) == originals["decisions"][method]
        check[method] = plain(verdicts[0])
    native_seal = folder / "native/acquisition-seal.json"
    assert sha(native_seal) == seal["native_seal_sha256"]
    physical_original = ARCHIVE / "records" / f"{slot}.physical.json"
    physical_cold = ARCHIVE / "records-cold" / f"{slot}.physical.json"
    assert sha(physical_original) == sha(physical_cold)
    physical = read(physical_cold)
    assert physical["binding_sha256"] == action_binding.digest()
    assert physical["capture_seal_sha256"] == sha(seal_file)
    assert physical["episode_id"] == frame.episode_id
    assert physical["checksum_sha256"] == frame.checksum_sha256
    assert packet["pre"]["step"]["skill"] == "MOVE_ABOVE"
    assert contract.evidence.geometric_error_bound_m is None
    assert contract.evidence.motion_bound_m_s is None
    guard = packet["guard"]
    timing = {
        "utc_width_s": (tools["utc"](endpoints[1]) - tools["utc"](endpoints[0])).total_seconds(),
        "monotonic_width_ns": guard["after_monotonic_ns"] - guard["before_monotonic_ns"],
        "native_commit_timestamp": None,
    }
    return {
        "slot": slot,
        "source_kind": "ARCHIVED_MUJOCO_DEVELOPMENT_MOVE_ABOVE",
        "candidate_sha256": tools["digest"](packet["pre"]["step"]),
        "blind_sha256": sha(packet_file),
        "physical_report_sha256": sha(physical_cold),
        "observation_sha256": frame.checksum_sha256,
        "reconstructed_evidence": {
            "ordinary_ttl_s": contract.ordinary_ttl_s,
            "allowed_error_m": contract.allowed_error_m,
            "expected_duration_s": contract.expected_duration_s,
            "geometric_error_bound_m": contract.evidence.geometric_error_bound_m,
            "motion_bound_m_s": contract.evidence.motion_bound_m_s,
        },
        "bounded_clock": clock | timing,
        "endpoint_verdicts_match": check,
        "independent_development_label": physical["label"],
        "formal_source_accepted": False,
    }


def audit(source, output):
    pins = read(HERE / "plan.json")["inputs_sha256"]
    assert all(sha(ROOT / file) == digest for file, digest in pins.items())
    assert source == ARCHIVE / "assigned"
    tools, sources = verify_runtime(source)
    slots = [audit_one(source, slot, tools) for slot in ("P", "N")]
    assert [row["independent_development_label"] for row in slots] == ["VALID", "INVALID"]
    output.mkdir(mode=0o700)
    with (output / "history.json").open("x") as stream:
        json.dump(
            {"runtime_files_verified": sources, "slots": slots,
             "new_native_opportunities": 0, "formal_opportunities_added": 0, "cloud_calls": 0},
            stream, indent=2, sort_keys=True, allow_nan=False,
        )
        stream.write("\n")


if __name__ == "__main__":
    assert sys.flags.isolated and sys.dont_write_bytecode
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["audit-history"])
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    audit(args.source.resolve(), args.out.resolve())
