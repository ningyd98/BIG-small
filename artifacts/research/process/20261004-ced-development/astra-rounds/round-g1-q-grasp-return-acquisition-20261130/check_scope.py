"""Compare immutable session descriptors and check fail-closed logic on synthetic inputs."""
import ast
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from scripts.graduation import g1_complete_cv_handoff_optics as optics
from scripts.graduation.g1_complete_cv_optical_identity import OpticalIdentity

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent
R = ROOT / "experiments/results"
read = lambda p: json.loads(p.read_bytes())


def compare():
    case = R / "g1-continuous-payload-observation-20261125/physical-03/dense-fit-03"
    receipt = read(case / "sensor-receipt.json")
    details = {}
    for name in ["g1-fit03-q-retreat-live-entry-20261126","g1-live-clearance-latency-20261126/native-01"]:
        q = read(R / name / "native.json")
        prefix = lambda rows: [(x["skill"],x["start_step"],x["return_step"],x["success"]) for x in rows[:4]]
        assert prefix(q["actions"]) == prefix(receipt["actions"])
        assert q["isolation"]["asset_sha256"] == receipt["asset_sha256"]
        details[name] = dict(episode=q["reset"]["episode"], isolation=q["isolation"],
                             matching_actions=prefix(q["actions"]), first_saved_seed=q["slots"][0]["seed"])
    return dict(original_episode=receipt["episode_id"],asset=receipt["asset_sha256"],
                original_camera=receipt["baseline_camera"], q=details)


def controls():
    # Exercise the actual method allowlist independently of RGB or geometry.
    identity = object.__new__(OpticalIdentity)
    with patch.object(OpticalIdentity,"matches",return_value=True), patch.object(
            optics,"measured_pose",return_value={"method":"single_unqualified_board"}):
        assert optics.rigid_pose(None,{}, {},identity=identity,physics_step=10) is None
    gates = ["bound_exposure","valid_grasp_receipt","qualifying_pose","held","current",
             "shield","action_clock","admission","mechanical"]
    # Synthetic continuation contract only. Never dispatch a skill.
    admit = lambda flags: all(flags.get(k) is True for k in gates)
    baseline = dict.fromkeys(gates,True)
    assert admit(baseline)
    for k in gates:
        assert not admit(baseline | {k:False})
    assert not admit({"marker":True,"bilateral_contact":True})
    return dict(disabled_pose_refused=True, standalone_positive=True, single_vetoes=gates,
                marker_and_physical_contacts_only=False)


if __name__ == "__main__":
    print(json.dumps(dict(scope=compare(),controls=controls()),sort_keys=True,indent=2))
