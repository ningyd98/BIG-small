"""Instrument the registered native four-skill capture at its final LIFT callback."""
from dataclasses import asdict
import fcntl
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROUNDS = HERE.parent
sys.path[:0] = [str(ROUNDS/"round-g1-lift-natural-native-20261126"),
                str(ROUNDS/"round-g1-continuous-payload-observation-20261125")]
import collect_lift as original
import capture_native_payload as legacy
import read_dense_payload as dense
from scripts.graduation.g1_complete_cv_optical_identity import bind_allocation
from scripts.graduation.g1_complete_cv_payload_observation import payload_observation
from scripts.graduation.g1_complete_cv_handoff_optics import rigid_pose
from scripts.graduation.perception_io import read, sha, write


def identity_for(scene, episode):
    base = read(original.T02/"allocation.json")
    base["case"]["scene_id"] = scene
    data = json.dumps(base,sort_keys=True).encode()
    identity = bind_allocation(data, allocation_sha256=hashlib.sha256(data).hexdigest(),
        generation_sha256=dense.SOURCE, calibration_sha256=sha(original.CV/"calibration-gpu-01/manifest.json"),
        asset_sha256=sha(original.ROOT/base["geometry"]["asset_path"]),reset_scene_id=scene,reset_episode_id=episode)
    return identity,base["geometry"]


def observe(frame,robot,identity,geometry,measure,history):
    tick = robot["physics_step"]
    assert frame.sim_time_s==robot["camera_encoder_sim_time_s"]==robot["sim_time_s"]
    m = measure(frame,geometry)
    assert identity.matches(frame,m,geometry,tick)
    p = rigid_pose(frame,m,geometry,identity=identity,physics_step=tick)
    v = payload_observation(frame,m,geometry,robot,robot["skill"],robot["phase"],identity=identity,
                            physics_step=tick,optical=p,history=history)
    return dict(step=tick,frame_id=frame.frame_id,checksum=frame.checksum_sha256,
                relation=v["relation"],reason=v["evidence"].get("reason"))


def acquire(plan,slot,cut,model,aim,defaults,calib,token,camera,measure):
    case=slot["id"]
    key=case[-2:]
    out=original.OUT/case
    prior=Path(plan["mechanical"])/key/"hold.jsonl"
    states=[json.loads(line) for line in prior.read_bytes().splitlines()]
    append=legacy.append_frame
    cache={}
    history={}
    results=[]
    def record(row,backend,sensor,packets,labels):
        append(row,backend,sensor,packets,labels)
        frame,robot=packets[-1]
        if not cache:
            cache["identity"],cache["geometry"]=identity_for(backend._scenario.scenario_id,backend._episode_id)
        if row["skill"]=="GRASP" and row["phase"]=="PRE":
            return
        begin=time.monotonic_ns()
        verdict=observe(frame,robot,cache["identity"],cache["geometry"],measure,history)
        results.append(verdict | dict(relation_ms=(time.monotonic_ns()-begin)/1e6))
        if verdict["relation"]!="held":
            raise original.PhysicalLimit(f"{case}: {verdict}")
        if row["phase"]!="FEEDBACK" or robot["physics_step"]!=cut:
            return
        assert backend._sensor_capture_on_demand and not backend._pending_joint_targets
        seq=backend.next_command_sequence
        for offset,expected in enumerate(states):
            if offset:
                backend.step()
            actual=json.loads(json.dumps(asdict(backend.current_physics_observation())))
            assert actual.pop("episode_id")==frame.episode_id
            assert actual=={k:v for k,v in expected.items() if k!="episode_id"},offset
            assert backend.next_command_sequence==seq
            if offset and offset%8==0:
                start=time.monotonic_ns()
                shot=backend.capture_sensor_frame()
                ms=(time.monotonic_ns()-start)/1e6
                assert ms<=original.PLAN["maximum_feedback_ms"]
                record(row | dict(phase="DWELL",dwell_tick=offset,capture_ms=ms,
                                  terminal_budget_sample=False),backend,shot,packets,labels)
    cap={"04":74,"05":75,"06":75}[key]
    settings=original.PLAN | dict(max_lift_feedback_per_case=cap,unlogged_pixel_caps_per_case=54,
                                  exclusive_physics_step_limit_per_case=cut+241)
    try:
        with patch.object(original,"PLAN",settings),patch.object(legacy,"append_frame",record):
            receipt=original.acquire_case(slot,model,aim,defaults,calib,token,camera,legacy)
        assert receipt["termination"]=="registered_feedback_cutoff" and receipt["physics_steps"]==cut+240
        assert len(receipt["camera_calls"])<=cap+54 and len(results)==1+cap+30
    finally:
        if out.is_dir():
            write(out/"online-relations.json",results)


def main():
    plan=read(HERE/"plan.json")
    assert subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()==plan["baseline"]
    for name,digest in plan["inputs"].items():
        assert sha(Path(name))==digest,name
    seal=read(Path(plan["capture"])/"capture-seal.json")
    for name,digest in seal["sealed_sha256"].items():
        assert sha(Path(plan["capture"])/name)==digest,name
    for name,digest in read(original.RUNTIME/"runtime-build.json")["runtime_files_sha256"].items():
        assert sha(original.RUNTIME/name)==digest,name
    original.OUT=Path(plan["output"]).resolve()
    reg=read(Path(plan["capture"])/"registration.json")
    model=Path(plan["xml"]).resolve()
    assert sha(model)==reg["model_sha256"]
    calib=read(original.CV/"calibration-gpu-01/manifest.json")
    defaults=read(original.T02/"instance/reset-observed.json")[0]["parameters"]["requested"]
    camera=original.audit_inputs()
    measure,_=dense.native_marker(dense.SOURCE)
    legacy.cv2.setNumThreads(1)
    with original.LOCK.open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        original.OUT.mkdir(exist_ok=False)
        registration=original.OUT/"registration.json"
        write(registration,dict(plan_sha256=sha(HERE/"plan.json"),driver_sha256=sha(HERE/"run.py")))
        try:
            for slot in reg["cases"]:
                key=slot["id"][-2:]
                if key in plan["cutoffs"]:
                    acquire(plan,slot,plan["cutoffs"][key],model,reg["aim_offset_m"],defaults,
                            calib,sha(registration),camera,measure)
        finally:
            write(original.OUT/"seal.json",{str(f.relative_to(original.OUT)):sha(f)
                  for f in sorted(original.OUT.rglob("*")) if f.is_file()})


if __name__=="__main__":
    main()
