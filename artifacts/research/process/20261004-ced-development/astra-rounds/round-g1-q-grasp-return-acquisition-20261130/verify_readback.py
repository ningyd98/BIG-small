"""Check sealed predictions against archived labels and exercise current eligibility predicates."""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "round-g1-q-release-pre-support-20261130"))
from check_boundaries_v2 import definitions, held, extra_controls


def read(path):
    return json.loads(path.read_bytes())


def preflight():
    plan = read(HERE / "plan.json")
    for name, expected in plan["input_sha256"].items():
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == expected
    code, observer_hash = definitions(plan["baseline"])
    tests = {
        "exact_grasp_return": (dict(prior="GRASP", history=False), True),
        "stale_return_empty_history": (dict(prior="GRASP", stamp=12, history=False), False),
        "empty_history_first_successor": (dict(prior="GRASP", stamp=12, history=False), False),
        "eighth_step_with_history": (dict(prior="GRASP", stamp=12, delta=8), True),
        "ninth_step": (dict(prior="GRASP", stamp=11, delta=9), False),
        "missing_command": (dict(command_step=None), False),
        "open_gripper": (dict(closed=False), False),
    }
    for args, expected in tests.values():
        assert bool(held(code, **args)) == expected
    verified = extra_controls(plan["baseline"])
    root = Path("experiments/results")
    folder = root / "g1-continuous-payload-observation-20261125/physical-03/dense-fit-03"
    primary = HERE / "primary.json"
    assert primary.read_bytes() == (HERE / "independent.json").read_bytes()
    results = read(primary)["rows"]
    index = read(folder / "rgbd-index.json")["rows"]
    truth = read(folder / "offline-physics.json")["frame_labels"]
    touches = []
    for result, source, label in zip(results, index[:5], truth[:5], strict=True):
        assert result["frame_id"] == label["frame_id"] == source["robot"]["frame_id"]
        assert source["robot"]["checksum_sha256"] == label["checksum_sha256"]
        assert result["step"] == label["physics_step"]
        pairs = {tuple(pair) for pair in label["touching"]}
        expected = {("left_finger_geom","object_geom"),("object_geom","right_finger_geom")}
        touches.append(dict(bilateral=expected <= pairs,
                            other_pairs=sorted(pairs - expected - {("object_geom","table")})))
    assert [x["bilateral"] for x in touches] == [r["relation"] == "held" for r in results]
    commands = read(folder / "native-commands.json")
    comparisons = {}
    for path in ["g1-fit03-q-retreat-live-entry-20261126","g1-live-clearance-latency-20261126/native-01"]:
        q = read(root / path / "native.json")
        matches = {}
        for cutoff in [1520,1528,2840]:
            def prefix(stream):
                return [{k:v for k,v in entry.items() if k != "episode_id"} for entry in stream
                        if entry["physics_step"] <= cutoff]
            original = prefix(commands)
            assert original == prefix(q["commands"])
            matches[cutoff] = len(original)
        slots = read(root / path / "observable.json")["slots"]
        comparisons[path] = dict(commands_matching=matches,
                                 earliest_saved_step=min(s["robot"]["physics_step"] for s in slots))
    return dict(primary_sha256=hashlib.sha256(primary.read_bytes()).hexdigest(),
                source_hashes_verified=len(plan["input_sha256"]), contacts=touches,
                current_observer_sha256=observer_hash, synthetic_preload={k:e for k,(_,e) in tests.items()},
                inherited_provenance_checks=verified, q_comparisons=comparisons)


if __name__ == "__main__":
    print(json.dumps(preflight(), indent=2, sort_keys=True))
