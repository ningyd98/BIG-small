"""Replay the five registered dense-fit-03 packets with current checkout policy."""
import gzip
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path.cwd()
OLD = HERE.parent / "round-g1-continuous-payload-observation-20261125"
sys.path.insert(0, str(OLD))
from read_dense_payload import bind_fixture, SOURCE
from cloud_edge_robot_arm.vision.observations import RGBDObservation
from scripts.graduation import g1_complete_cv_clearance as clearance
from scripts.graduation import g1_complete_cv_payload_observation as payload
from scripts.graduation.g1_complete_cv_handoff_optics import rigid_pose
from scripts.graduation.g1_visibility_vision import measure_frame
import numpy as np


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run():
    plan = json.loads((HERE / "plan.json").read_bytes())
    for name, expected in plan["input_sha256"].items():
        assert digest(ROOT / name) == expected, name
    folder = ROOT / "experiments/results/g1-continuous-payload-observation-20261125/physical-03/dense-fit-03"
    def deny_labels(event, args):
        if event == "open" and isinstance(args[0], str) and Path(args[0]).name == "offline-physics.json":
            raise PermissionError("sealed labels unavailable during prediction")
    sys.addaudithook(deny_labels)
    receipt = json.loads((folder / "sensor-receipt.json").read_bytes())
    assert digest(folder / "rgbd-index.json") == receipt["index_sha256"]
    assert digest(OLD / "continuous-diagnostic-registration.json") == receipt["registration_sha256"]
    identity, geometry = bind_fixture(folder, receipt)
    assert identity.generation_sha256 == SOURCE
    # Historical allocation is scoped to this diagnostic scene and independent reset.
    # The current evaluator and current marker use the recorded geometrical configuration.
    runtime_tree = Path(clearance.__file__).resolve().parents[2]
    red = payload.frozen_red_geometry(runtime_tree, ROOT / geometry["asset_path"])
    rows = json.loads((folder / "rgbd-index.json").read_bytes())["rows"]
    actions = receipt["actions"]
    grasp = next(a for a in actions if a["skill"] == "GRASP")
    assert grasp["success"] and grasp["return_step"] == 1520
    commands = json.loads((folder / "native-commands.json").read_bytes())
    closed = next(x for x in commands if x["command_seq"] == 236)
    assert closed["target_open"] is False and closed["accepted"] and closed["physics_step"] == 1280
    history, results = {}, []
    roles = [("GRASP","PRE",1280),("GRASP","POST",1520),("LIFT","PRE",1520),
             ("LIFT","FEEDBACK",1520),("LIFT","FEEDBACK",1528)]
    for num, (row, role) in enumerate(zip(rows[:5], roles, strict=True)):
        packet = row["robot"]
        step = packet["physics_step"]
        assert (row["skill"], row["phase"], step) == role
        path = folder / row["file"]
        assert path.name == f"{num:04d}.json.gz" and digest(path) == row["file_sha256"]
        frame = RGBDObservation.model_validate_json(gzip.decompress(path.read_bytes()))
        assert frame.frame_id not in [r["frame_id"] for r in results]
        assert packet["frame_id"] == frame.frame_id and packet["checksum_sha256"] == frame.checksum_sha256
        assert abs(packet["camera_encoder_sim_time_s"] - frame.sim_time_s) < 1e-8
        marker = measure_frame(frame, geometry)
        assert identity.matches(frame, marker, geometry, step)
        pose = rigid_pose(frame, marker, geometry, identity=identity, physics_step=step)
        trace = {}
        def record(call, event, arg):
            if event == "return" and call.f_code is payload.payload_observation.__code__:
                trace.update(call.f_locals)
            return record
        sys.settrace(record)
        try:
            obs = payload.payload_observation(frame, marker, geometry, packet, *role[:2],
                  identity=identity, physics_step=step, optical=pose, history=history, red_geometry=red)
        finally:
            sys.settrace(None)
        item = dict(step=step, skill=role[0], phase=role[1], frame_id=frame.frame_id,
                    relation=obs["relation"], method=(obs["pose"] or {}).get("method"),
                    reason=obs["evidence"].get("reason"), command_seq=packet["native_last_command_seq"],
                    previous_return=packet["previous_native_return_step"],
                    previous_skill=packet["previous_native_successful_skill"])
        for key in ["observed_grasp_return", "follows_hand", "preload"]:
            item[key] = bool(trace[key]) if key in trace else None
        if "gap" in trace:
            gap, f = trace["gap"],trace["f"]
            item["seven_geometry_checks"] = [bool(v) for v in (
                min(f)>.021,max(f)<.039,max(abs(np.array(gap)))<=max(.0025,trace["err"]+.0008),
                max(gap)<=0,max(trace["pad_gaps"])<=0,max(abs(trace["tangent"]))<.030,
                abs(trace["centre_offset"])<.0032)]
        results.append(item)
    return dict(episode=identity.episode_id, allocation=identity.allocation_sha256,
                acquisition_generation=SOURCE, red_geometry_loaded=red is not None,
                online_admission="UNVERIFIED_NO_Q_ALLOCATION", rows=results)


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, sort_keys=True, indent=2))
