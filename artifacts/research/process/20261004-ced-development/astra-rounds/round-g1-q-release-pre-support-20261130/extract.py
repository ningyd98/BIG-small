"""Bind the sealed PRE packets. No scores or physical trajectories leave this step."""
import hashlib
import json
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
plan = json.loads((here / "plan.json").read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def extract(destination):
    pins = plan["input_sha256"]
    for name, expected in pins.items():
        assert sha(Path(name)) == expected, name
    previous = here.parent / "round-g1-fit03-q-retreat-live-entry-20261126/plan.json"
    prev = json.loads(previous.read_bytes())
    w = Path(prev["source_q"]) / "exposure-witness.json"
    assert sha(w) == prev["input_sha256"][str(w)]
    witness = json.loads(w.read_bytes())["route"]["shots"][0]
    assert witness["role"] == "PRE" and witness["tick"] == 5085
    for index, case in enumerate(plan["cases"]):
        root = Path(case["root"])
        seal = json.loads((root / "capture-seal.json").read_bytes())
        members = seal["members"]
        for name in ["observable.json", "native.json", "reset-observed.json", "camera-setup.json",
                     "assembly-reset.json", "00.json.gz"]:
            assert members[name] == pins[str(root / name)]
        observed, native = (json.loads((root / n).read_bytes()) for n in ("observable.json","native.json"))
        slot = observed["slots"][0]
        assert slot == native["slots"][0] and slot["role"] == "PRE" and slot["path"] == "00.json.gz"
        assert slot["sha256"] == members["00.json.gz"] and slot["robot"]["frame_id"] == case["pre"]
        events = observed["events"]
        idx, = [j for j,e in enumerate(events) if e.get("frame_id") == case["pre"]]
        prior = [e for e in events[:idx] if e["kind"] == "CAPTURE" and e["phase"] == "END"]
        a,b = prior[-2:]
        assert a["physics_step"] == 3920 and b["physics_step"] == 5085 and b["frame_id"] == case["implicit_at_5085"]
        assert all(e["explicit_role"] is None for e in (a,b))
        assert [e["phase"] for e in events[idx-3:idx+1]] == ["BEGIN","END","BEGIN","END"]
        assert b["operation_id"] < events[idx]["operation_id"]
        assert b["frame_id"] not in {r["robot"]["frame_id"] for r in observed["slots"]}
        assert all(e["episode_id"] == case["episode"] for e in (a,b,events[idx]))
        cmds = [c for c in native["commands"] if c["physics_step"] <= 5085 and c["accepted"]]
        assert [(c["type"],c["command_seq"]) for c in cmds[-3:]] == [
            ("joint_target",903),("hold_current_joints",904),("gripper",905)]
        closes = [c for c in cmds if c.get("target_open") is False]
        assert closes[-1]["physics_step"] == 1280 and cmds[-1]["target_open"] is True
        assert (slot["robot"]["previous_native_successful_skill"],slot["robot"]["previous_native_return_step"],
                slot["robot"]["last_accepted_gripper_open"],slot["robot"]["last_accepted_gripper_command_step"]) == ("PLACE",5085,False,1280)
        place, = [a for a in native["actions"] if a["skill"] == "PLACE"]
        assert place["success"] and place["return_step"] == 5085
        reset = observed["reset"]
        assert reset["episode"] == case["episode"]
        clean = []
        for row in reset["resets"]:
            clean.append({**{k:row[k] for k in ("episode_id","kind","phase","operation_id","physics_step",
                                                 "sim_time_s","error","error_type","result")},
                          "parameters":{"requested":{"scenario_id":row["parameters"]["requested"]["scenario_id"]}}})
        eligible = {"slot":slot,"event":events[idx],"isolation":observed["isolation"],
                    "reset":{"episode":reset["episode"],"resets":clean},"witness":witness,
                    "earlier_step":a["physics_step"],"implicit_id":b["frame_id"],
                    "implicit_operation":b["operation_id"],"implicit_pixel_packet":None,
                    "implicit_held_receipt":None}
        (destination / f"pre-{index}.json").write_text(json.dumps(eligible))
        (destination / f"pre-{index}.gz").write_bytes((root/"00.json.gz").read_bytes())


if __name__ == "__main__":
    extract(Path(sys.argv[1]))
