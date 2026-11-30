"""Read four sealed development opportunities with the current native evidence reader."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
from collections import Counter
from pathlib import Path

from cloud_edge_robot_arm.research import protocol_evidence

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
FIXED = "round-proposal-fixed-opportunities-20261124"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def frozen_inputs(plan):
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    for key in ("input_sha256", "private_input_sha256"):
        for name, expected in plan[key].items():
            check(sha((ROOT / name).read_bytes()) == expected, f"frozen file changed: {name}")
    old = plan["requested_baseline"]
    if head != old:
        result = subprocess.run(
            ["git", "diff", "--quiet", old, head, "--", *plan["input_sha256"]],
            cwd=ROOT,
            check=False,
        )
        check(result.returncode == 0, "an intervening commit changed a plan source")
    comparison = {}
    for name, expected in plan["comparison_git_blob_sha256"].items():
        data = subprocess.check_output(
            ["git", "show", f"{plan['comparison_commit']}:{name}"], cwd=ROOT
        )
        check(sha(data) == expected, f"Git comparator digest changed: {name}")
        comparison[name] = data
    return head, comparison


def comparator(blobs, basename):
    (raw,) = (
        raw for name, raw in blobs.items() if f"/{FIXED}/" in name and Path(name).name == basename
    )
    return raw


def source_case(raw_dir, identity, allocation_sha):
    directory = raw_dir / identity
    acquisition = load(directory / "acquisition-seal.json")
    seal_file = directory / "oracle-seal.json"
    envelope = load(seal_file)
    terminal_file = directory / "terminal.json"
    oracle = directory / "oracle"
    check(
        envelope["case_id"] == acquisition["case_id"] == identity
        and envelope["allocation_sha256"] == acquisition["allocation_sha256"] == allocation_sha,
        f"allocation binding mismatch: {identity}",
    )
    check(
        acquisition["oracle"] == sha(seal_file.read_bytes())
        and acquisition["terminal"] == sha(terminal_file.read_bytes()),
        f"terminal or oracle seal mismatch: {identity}",
    )
    observed = {path.name: sha(path.read_bytes()) for path in oracle.iterdir() if path.is_file()}
    check(
        len(observed) == 10 and observed == envelope["files"],
        f"oracle input inventory mismatch: {identity}",
    )
    return oracle, acquisition["oracle"], load(terminal_file)


def capture_record(oracle, case, allocation, terminal):
    assignment = allocation["source_assignment"]
    capture, context = (load(oracle / f"{part}.json") for part in ("capture", "context"))
    (action,) = load(oracle / "candidate-actions.json")
    metadata = {
        "id": case["id"],
        "episode": capture["episode_id"],
        "candidate": action["candidate_spec"],
        "action_id": action["action_id"],
        "capture_step": capture["physics_step"],
        "start_step": action["start_step"],
        "terminal_step": action["end_step"],
        "sim_age_s": capture["submitted_at_s"] - capture["captured_at_s"],
    }
    check(
        metadata["episode"] == action["episode_id"] == context["episode_id"] == terminal["episode"]
        and terminal["case"] == case
        and action["action_type"] == "MOVE_TCP"
        and metadata["candidate"] == capture["action_spec"] == allocation["candidate"]
        and metadata["capture_step"] == allocation["settle_steps"]
        and metadata["start_step"] - metadata["capture_step"] == case["waiting_steps"]
        and metadata["terminal_step"] == context["terminal_step"],
        f"frozen action identity differs: {case['id']}",
    )
    return metadata, assignment


def primary(plan, blobs, head):
    allocation_raw = comparator(blobs, "allocation.public.json")
    allocation = json.loads(allocation_raw)
    rules_path = plan["rules_path"]
    rules_raw = (ROOT / rules_path).read_bytes()
    check(
        sha(rules_raw) == allocation["source_sha256"][rules_path], "original evidence rules changed"
    )
    check(
        [case["id"] for case in allocation["cases"]] == plan["assigned_ids"],
        "allocation order changed",
    )
    check(
        Path(protocol_evidence.__file__).resolve().is_relative_to(ROOT / "src"),
        "native reader did not load the current workspace package",
    )
    raw_dir = ROOT / plan["private_raw_root"]
    rows = []
    for case in allocation["cases"]:
        oracle, seal, terminal = source_case(raw_dir, case["id"], sha(allocation_raw))
        metadata, assignment = capture_record(oracle, case, allocation, terminal)
        label, proof, candidate = protocol_evidence._label(
            oracle, assignment, json.loads(rules_raw)
        )
        check(candidate == metadata["candidate"], f"reader candidate differs: {case['id']}")
        rows.append(metadata | {"label": label, "proof": proof, "oracle_source_seal_sha256": seal})
    check(len(rows) == 4, "four original opportunities required")
    return {
        "run_head": head,
        "allocation_sha256": sha(allocation_raw),
        "rules_sha256": sha(rules_raw),
        "rows": rows,
    }


def independent(plan, blobs, result):
    allocation_raw = comparator(blobs, "allocation.public.json")
    allocation = json.loads(allocation_raw)
    oracle_record = json.loads(comparator(blobs, "oracle.public.json"))
    gate_raw = comparator(blobs, "blind-gates.public.json")
    gates = json.loads(gate_raw)
    check(
        sha(allocation_raw)
        == result["allocation_sha256"]
        == oracle_record["allocation_sha256"]
        == gates["allocation_sha256"]
        and sha(gate_raw) == oracle_record["prior_gate_seal_sha256"]
        and gates["oracle_reads"] == 0,
        "historical blind gate and oracle source commitment mismatch",
    )
    check(
        [row["id"] for row in result["rows"]]
        == [row["id"] for row in oracle_record["rows"]]
        == [row["id"] for row in gates["rows"]]
        == plan["assigned_ids"],
        "opportunity denominator changed",
    )
    raw_dir = ROOT / plan["private_raw_root"]
    joined = []
    for case, observed, old, gate in zip(
        allocation["cases"], result["rows"], oracle_record["rows"], gates["rows"], strict=True
    ):
        oracle, seal, terminal = source_case(raw_dir, case["id"], result["allocation_sha256"])
        metadata, _assignment = capture_record(oracle, case, allocation, terminal)
        check(
            all(observed[key] == value for key, value in metadata.items())
            and observed["episode"] == old["episode"] == gate["episode"]
            and all(
                observed[key] == old[key]
                for key in ("action_id", "capture_step", "start_step", "terminal_step", "proof")
            )
            and observed["oracle_source_seal_sha256"] == seal == old["oracle_source_seal_sha256"]
            and observed["label"] == old["oracle"],
            f"independent raw proof differs: {case['id']}",
        )
        age = observed["sim_age_s"]
        stepped_age = case["waiting_steps"] * allocation["config"]["physics_dt_s"]
        check(
            math.isclose(age, gate["ages"]["sim_s"], abs_tol=1e-12)
            and math.isclose(age, stepped_age, abs_tol=1e-10)
            and observed["proof"]["within_validity"] == (age <= 0.25)
            and gate["method_eligible"] is False
            and gate["B3"] is None
            and gate["JOINT"] is None,
            f"age or method applicability differs: {case['id']}",
        )
        joined.append(
            {
                "id": case["id"],
                "label": observed["label"],
                "sim_age_s": age,
                "wall_age_s": gate["ages"]["wall_s"],
                "proof_matches": True,
                "method_eligible": False,
                "B3": None,
                "JOINT": None,
            }
        )
    counts = dict(Counter(row["label"] for row in joined))
    check(counts == {"VALID": 2, "INVALID": 2}, "unexpected independently observed source labels")
    return {
        "rows": joined,
        "labels": counts,
        "existing_development_resets": 4,
        "distinct_scenes": 1,
        "method_comparable": 0,
        "B3": {"false_allow": None, "false_deny": None},
        "JOINT": {"false_allow": None, "false_deny": None},
        "formal_g3_accepted": False,
        "extra_native_runs": 0,
        "cloud_calls": 0,
        "hardware_actions": 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument(
        "--primary", type=Path, help="previously sealed primary result for independent comparison"
    )
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    plan = load(args.plan)
    head, blobs = frozen_inputs(plan)
    if args.primary:
        data = independent(plan, blobs, load(args.primary))
        data["primary_result_sha256"] = sha(args.primary.read_bytes())
        data["verification_head"] = head
    else:
        data = primary(plan, blobs, head)
    with args.output.open("x") as stream:
        json.dump(data, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
