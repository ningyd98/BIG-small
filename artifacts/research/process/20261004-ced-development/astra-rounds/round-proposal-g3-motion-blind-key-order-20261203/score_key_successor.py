"""Read the finished motion episode, normalizing only the outer JSON frame keys."""

import argparse
import ast
import hashlib
import os
import sys
import tempfile
import types
from copy import deepcopy
from pathlib import Path

HERE = Path(__file__).resolve().parent
RECOVERY = HERE.parent / "round-proposal-g3-target-motion-actuator-receipt-20261203"
sys.path.insert(0, str(RECOVERY))
import motion_successor as previous  # noqa: E402

data, bridge = previous.data, previous.bridge
RAW = data.CACHE / "g3-marked-family-target-motion-02"
ORIGINAL = previous.PARENT / "score_motion.py"
OLD = "bridge.canonical(blind) == bridge.canonical(bridge.read(blind_receipt))"
NEW = "verify_blind_identity(blind, bridge.read(blind_receipt), frame_records)"


def verify_blind_identity(blind, saved, frame_records):
    steps = [row["step"] for row in frame_records]
    if (
        any(type(step) is not int for step in steps)
        or steps != list(range(len(steps)))
        or any(type(step) is not int for step in blind)
        or set(blind) != set(steps)
        or not isinstance(saved, dict)
        or set(saved) != {str(step) for step in steps}
    ):
        raise ValueError("blind frame index differs from the verified capture ledger")
    for step in steps:
        if bridge.canonical(blind[step]) != bridge.canonical(saved[str(step)]):
            raise ValueError(f"blind observation payload differs at step {step}")
    return True


def actual_scorer():
    previous.source_pins()
    plan = bridge.read(HERE / "plan.json")
    for name, sha in plan["inputs_sha256"].items():
        assert bridge.sha(data.ROOT / name) == sha, name
    original = ORIGINAL.read_text()
    assert original.count(previous.MARKER_OLD) == 1
    predecessor = original.replace(previous.MARKER_OLD, previous.MARKER_NEW, 1)
    reference, predecessor_sha = previous.repaired_module(
        "score_motion.py",
        "estimate_error",
        previous.MARKER_OLD,
        previous.MARKER_NEW,
    )
    assert hashlib.sha256(predecessor.encode()).hexdigest() == predecessor_sha
    (target,) = [
        node
        for node in ast.parse(predecessor).body
        if isinstance(node, ast.FunctionDef) and node.name == "score"
    ]
    assert (
        sum(isinstance(node, ast.Compare) and ast.unparse(node) == OLD for node in ast.walk(target))
        == 1
    )
    assert predecessor.count(OLD) == 1 and NEW not in predecessor
    repaired = predecessor.replace(OLD, NEW, 1)
    assert repaired.replace(NEW, OLD, 1) == predecessor
    scorer = types.ModuleType("g3_offline_frame_keys")
    scorer.__file__ = str(ORIGINAL)
    scorer.verify_blind_identity = verify_blind_identity
    exec(compile(repaired, str(HERE / "readonly:score_motion.py"), "exec"), scorer.__dict__)
    return scorer, {
        "previous_score_code_sha256": predecessor_sha,
        "current_score_code_sha256": hashlib.sha256(repaired.encode()).hexdigest(),
        "previous_score_import": reference.__file__,
    }


def software_controls(scorer, fingerprint):
    frames = [{"step": step} for step in range(11)]
    memory = {
        step: {
            "status": "OBSERVED",
            "observed_marker_ids": (7,),
            "corner": [10.25, 7.5],
            "checksum": f"distinct-{step}",
            "captured_at": f"frame-{step}",
            "geometric_error_bound_m": None,
        }
        for step in range(11)
    }
    saved = {str(step): value for step, value in memory.items()}
    assert bridge.canonical(memory) != bridge.canonical(saved)
    assert verify_blind_identity(memory, saved, frames)
    for alias in ("01", "+1", " 1", "１"):
        different = dict(saved)
        different[alias] = different.pop("1")
        scorer.must_refuse(
            lambda different=different: verify_blind_identity(memory, different, frames)
        )
    scorer.must_refuse(lambda: verify_blind_identity(memory, saved | {"11": memory[10]}, frames))
    scorer.must_refuse(
        lambda: verify_blind_identity(memory, {k: v for k, v in saved.items() if k != "1"}, frames)
    )
    scorer.must_refuse(lambda: verify_blind_identity(memory, saved, frames[:1] + frames[2:]))
    scorer.must_refuse(
        lambda: verify_blind_identity(
            memory | {True: memory[1]} | {False: memory[0]}, saved, [{"step": False}, *frames[1:]]
        )
    )
    scorer.must_refuse(
        lambda: verify_blind_identity(memory, saved | {"2": saved["10"], "10": saved["2"]}, frames)
    )
    for field, value in (
        ("observed_marker_ids", [8]),
        ("captured_at", "altered"),
        ("checksum", "modified"),
        ("corner", [10.251, 7.5]),
        ("geometric_error_bound_m", 0.0),
    ):
        changed = deepcopy(saved)
        changed["1"][field] = value
        scorer.must_refuse(lambda changed=changed: verify_blind_identity(memory, changed, frames))
    with tempfile.TemporaryDirectory() as directory:
        duplicate = Path(directory) / "duplicate.json"
        duplicate.write_text('{"1": {}, "1": {}}')
        scorer.must_refuse(lambda: bridge.read(duplicate))
    return fingerprint | {"all_exact_index_and_payload_controls_passed": True, "source": "software"}


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("controls", "score"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    scorer, fingerprint = actual_scorer()
    if args.stage == "controls":
        bridge.write(args.out, software_controls(scorer, fingerprint))
        return
    session = RAW / "session"
    terminal = bridge.read(session / "terminal.json")
    assert terminal["status"] == "NATIVE_COMPLETE" and terminal["steps"] == data.STEPS
    result = scorer.score(session, RAW / "registration.json", RAW / "blind-open-cv.json")
    bridge.write(args.out, result | {"score_source": fingerprint})


if __name__ == "__main__":
    main()
