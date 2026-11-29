"""Evaluate an extracted PRE in the session's historical software generation."""
import gzip
import json
import os
import sys
from pathlib import Path

import numpy as np
from scripts.graduation import perception_io

here = Path(__file__).resolve().parent
root = Path.cwd()
perception_io.ROOT = root  # Historical code location is private; keep its registered data root.
sys.path.insert(0, str(here.parent / "round-g1-fit03-q-retreat-live-entry-20261126"))
plan = json.loads((here / "plan.json").read_bytes())
blocked = [root / c["root"] for c in plan["cases"]]
blocked.append(root / "experiments/results/g1-release-fit03-q-dwell-handoff-20261126")


def audit(event, args):
    if event == "open" and isinstance(args[0], (str, bytes)):
        path = Path(os.fsdecode(args[0])).resolve()
        if any(path.is_relative_to(folder) for folder in blocked):
            raise PermissionError("original session outside current PRE projection")


sys.addaudithook(audit)
import entry_probe as entry
from scripts.graduation.g1_complete_cv_payload import permits_relation


def evaluate(directory, number, mode):
    data = json.loads((directory / f"pre-{number}.json").read_bytes())
    slot = data["slot"]
    cert = entry.certificate(data["reset"], data["isolation"])
    try:
        measure = entry.dwell.optics.sealed_optics()
        if mode == "preflight":
            return {"generation": str(Path(entry.clearance.__file__).resolve().parents[2].name),
                    "asset": entry.sha(entry.native.ASSET)}
        data_path = directory / f"pre-{number}.gz"
        assert entry.sha(data_path) == slot["sha256"]
        frame = entry.RGBDObservation.model_validate_json(gzip.decompress(data_path.read_bytes()))
        packet = slot["robot"]
        entry.check_slot(slot, data["event"], frame, data["witness"])
        marker = measure(frame, cert.geometry)
        assert entry.original.reader.frame_gate(frame, marker, cert.geometry, packet, cert.optical_identity)
        trace = {}
        def capture(call, event, _arg):
            if event == "return" and call.f_code.co_name == "payload_observation":
                trace.update(call.f_locals)
            return capture
        if mode == "independent":
            sys.settrace(capture)
        try:
            obs = cert.observe_payload_frame(frame, marker, packet, "RELEASE", "PRE")
        finally:
            sys.settrace(None)
        if mode == "independent":
            return {
                "frame": frame.frame_id, "closed":trace["closed"],
                "known_command":trace["known_command"], "known_return":trace["known_return"],
                "observed_grasp_return":trace["observed_grasp_return"], "follows_hand":trace["follows_hand"],
                "preload":trace["preload"], "table":trace["table"], "supported":trace["supported"],
                "separated":trace["separated"], "relation":obs["relation"],
                "table_permission":obs["allow_registered_block_table_contact"],
                "finger_gaps_m":list(trace["gap"]), "pad_gaps_m":list(trace["pad_gaps"]),
                "absolute_center_offset_m":abs(trace["centre_offset"]), "finger_positions_m":list(trace["f"]),
                "axis_error_m":trace["err"], "tangent_m":list(trace["tangent"]),
            }
        e = obs["evidence"]
        pose = obs["pose"]
        step = packet["physics_step"]
        tcp, r, _ = cert.model.forward(packet["camera_joint_positions_rad"])
        off = float((np.asarray(pose["center_m"]) - tcp) @ r[:,1])
        f = packet["camera_finger_positions_m"]
        gap, pads = e["actual_inner_face_gaps_m"], e["finger_box_gap_m"]
        rows = {}
        def record(name, value, op, threshold):
            tests = {"<": float.__lt__, ">":float.__gt__, "<=":float.__le__, ">=":float.__ge__}
            rows[name] = dict(value=float(value), op=op, threshold=float(threshold),
                              passes=tests[op](float(value), float(threshold)))
        record("min_finger_m",min(f),">",.021)
        record("max_finger_m",max(f),"<",.039)
        record("absolute_inner_gap_m",max(map(abs,gap)),"<=",max(.0025,e["finger_axis_uncertainty_m"]+.0008))
        record("max_inner_gap_m",max(gap),"<=",0)
        record("max_pad_box_gap_m",max(pads),"<=",0)
        record("max_tangent_m",max(map(abs,e["relative_tcp_wrist_axes_m"])),"<",.030)
        record("absolute_center_offset_m",abs(off),"<",.0032)
        low, high = e["cube_bottom_interval_m"]
        floor = e["support_surface_visible"] and low<=.0012 and high>=-.0015 and abs(e["nominal_cube_bottom_m"])<.0024
        face = e["red_physical_face"]
        supported = bool(floor and face and face["red_side_samples"]>=3 and face["red_side_low_m"]<.010 and
                         pose["rotation"][2][2]>.9994 and e["registered_destination_visible"])
        region = cert.model.region
        in_region = bool((abs(np.array(pose["center_m"][:2])-region.c[:2]) <= region.h[:2]).all())
        assert supported == e["observed_support_and_rim"]
        assert bool(floor and (e["compatible_with_bilateral_holding"] or supported)) == obs["allow_registered_block_table_contact"]
        return dict(episode=frame.episode_id,frame=frame.frame_id,checksum=frame.checksum_sha256,
                    operation=data["event"]["operation_id"],implicit_operation=data["implicit_operation"],
                    implicit_frame=data["implicit_id"],earlier_step=data["earlier_step"],
                    implicit_pixel_packet=None,implicit_held_receipt=None, step=step,
                    last_command_step=packet["last_accepted_gripper_command_step"],
                    closed=packet["last_accepted_gripper_open"] is False,
                    previous_skill=packet["previous_native_successful_skill"],return_step=packet["previous_native_return_step"],
                    method=pose["method"],pose_ids=pose["ids"],in_region=in_region,
                    support_surface_visible=e["support_surface_visible"],bottom_interval_m=[low,high],
                    nominal_bottom_m=e["nominal_cube_bottom_m"],table_plane_residual_m=e["support_plane_residual_m"],
                    table_quadrants=e["real_table_quadrant_samples"],region_quadrants=e["green_region_quadrant_samples"],
                    red_side_samples=face["red_side_samples"],red_side_low_m=face["red_side_low_m"],up_z=pose["rotation"][2][2],
                    registered_destination_visible=e["registered_destination_visible"],table=floor,supported=supported,
                    table_permission=obs["allow_registered_block_table_contact"],finger_gaps_m=gap,pad_gaps_m=pads,
                    preload_geometry=rows,preload=e["compatible_with_bilateral_holding"],recent_held=None,
                    relation=obs["relation"],permits_release_relation=permits_relation("RELEASE",obs["relation"]),
                    stable_count=e["stable_observation_count"])
    finally:
        cert.close()


if __name__ == "__main__":
    print(json.dumps(evaluate(Path(sys.argv[1]),int(sys.argv[2]),sys.argv[3]),default=entry.plain,indent=2))
