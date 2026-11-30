"""Actual V2 on a recording backend, including the real meter and eight-step stop."""
import json,hashlib,sys,tempfile
from pathlib import Path
from types import SimpleNamespace as N
from unittest.mock import patch
from datetime import datetime,UTC
from math import dist
r=Path(__file__).resolve().parent;repo=Path.cwd();build=json.loads((r/"build.json").read_bytes())
batch=json.loads((r/"preparation-batch.json").read_bytes())["batch_sha256"]
tree=(repo/"experiments/results/g1-training-execution-contract-preflight-20261130/builds"/build["generation"]/"runtime-source").resolve()
a=Path("artifacts/research/process/20261004-ced-development/astra-rounds")
v=a/"round-g1-training-visual-reference-update-20261130";old=a/"round-g1-training-approach-dispatch-20261130"
sys.path[:0]=[str(tree),str(tree/"src"),str(tree/v),str(tree/old),str(repo/v),str(repo/old),str(tree/"training/site")]
from scripts.graduation.g1_training_execution_contract import request_for_slot
from scripts.graduation.g1_training_live_session import window_observation
from scripts.graduation.g1_training_external_prepare import encode
from cloud_edge_robot_arm.simulation.mujoco.training_slot_meter import TrainingSlotMeter
from cloud_edge_robot_arm.simulation.mujoco.training_slot_journal import read_slot_evidence
from cloud_edge_robot_arm.simulation.mujoco.visual_servo import VisualServoSession
from verify_update import RecordingBackend
import entry_v2,mujoco
assert Path(entry_v2.__file__).resolve().is_relative_to(tree)
def run(slot,stale,shared_core=False):
    x,p,c,_=request_for_slot(tree,build["derivation"],batch,slot)
    b=RecordingBackend(slot,'ok');start=b.start
    trace=entry_v2.TrainingTrace();exposure={}
    with tempfile.TemporaryDirectory() as tmp:
        settings=dict(registered_training_slot=slot,registered_training_derivation=build['derivation'])
        job=N(job_id="SYNTHETIC",run_id=p["fixed"]["run_id"],manifest_id=c.protocol_sha256,reproducibility_hash=c.allocation_sha256,
              max_attempts=1,lease_id="SYNTHETIC")
        # Override ONLY storage and use a fake lease, worker and robot. No production claim.
        m=TrainingSlotMeter.for_job({**p,"training_resource_ledger_directory":tmp},c,settings,job,N(worker_id="rec"),
            (job.job_id,job.run_id,"rec",job.lease_id,1,datetime(2026,11,30,tzinfo=UTC)),tree/json.loads(x.handoff.allocation_bytes)["geometry"]["asset_path"],
            lambda:None,enforce_stages=True)
        def count(kind):
            token=m.take(kind);m.returned(kind,token)
        count("reset");m.enter_stage("settle")
        for _ in range(120):count("physics")
        m.enter_stage("bootstrap");m.enter_skill("MOVE_ABOVE")
        m.bind_measurement_action({"skill":"MOVE_ABOVE","physics_limit":960,"outer_ms":8000})
        for _ in range(start-120):count("physics")
        m.enter_skill("APPROACH");m.bind_measurement_action({"skill":"APPROACH","physics_limit":1920,"outer_ms":8000})
        orig=b.step
        def step(n):
            token=m.take("physics");orig(n);m.returned("physics",token)
        b.step=step
        orig_command=b.apply_joint_targets
        def command(value):m.before_command();return orig_command(value)
        b.apply_joint_targets=command
        def sample(target):
            tick=b.total_physics_steps
            m.before_command();count("capture")
            for _ in range(3):count("render")
            exposure.update(episode_id=b._episode_id,physics_step=tick-int(stale and b.tick==8),sim_time_s=b.get_sim_time(),
                            frame_id="SYNTHETIC-"+str(tick),checksum_sha256=hashlib.sha256(str(tick).encode()).hexdigest())
            tcp=b.get_tcp_pose();endpoint=entry_v2.REGISTRATIONS[slot][1]
            m.feedback(tick,dist((tcp.x,tcp.y,tcp.z),endpoint))
            return target
        sess=VisualServoSession(sample)
        try:
            if shared_core:
                # Branch-level recording fixture: no native owner or release is asserted.
                robot=entry_v2.MuJoCoSkillRobot(b)
                trace.bind(b,"train",slot,b._episode_id)
                try:
                    with robot.visual_servo(sess):
                        res=entry_v2._registered(b,"train",slot,b._episode_id,sess,trace,lambda:dict(exposure),robot)
                finally:trace.finish(b,sess)
            else:
                res=entry_v2.run_registered_approach(b,role='train',case=slot,episode_id=b._episode_id,session=sess,
                                                     trace=trace,read_exposure=lambda:dict(exposure))
            result=res.error_code if not res.success else "controller returned"
        except (RuntimeError,ValueError) as exc:result=str(exc)
        finally:m.stop(m.stop_reason or "controller returned or refused")
        data=window_observation(m,trace,b._episode_id);j=next(Path(tmp).glob("*.jsonl"))
        evidence=read_slot_evidence(j);identity=json.loads(j.read_bytes().splitlines()[0])["identity"]
        assert identity["parent_generation"]==p["parent_runtime_build_sha256"]
        if stale:assert b.tick==8 and not data["rows"],(b.tick,data)
        else:assert data["status"]=="NINE_ROWS_RECORDED" and m.stop_reason=="first training window complete",(m.stop_reason,b.tick,data,result)
        return dict(slot=slot,stale=stale,shared_core=shared_core,result=result,stop=m.stop_reason,window=data,absolute_end=b.total_physics_steps,start=start,
                    command_count=len(b.commands),hold_ticks=b.holds,synthetic_meter=m.receipt(),journal_parent=identity["parent_generation"],
                    expected_parent=p["parent_runtime_build_sha256"],observed_terminal=evidence.get("terminal"))
out=[]
with patch.object(mujoco,"mj_step",side_effect=AssertionError("no native integration")),patch.object(mujoco,"mj_resetData",side_effect=AssertionError("no reset")),patch.object(mujoco,"Renderer",side_effect=AssertionError("no renderer")):
    for slot in ("fit-a","fit-b"):
        for stale in (False,True):out.append(run(slot,stale))
        out.append(run(slot,False,shared_core=True))
print(json.dumps(out,indent=2,sort_keys=True))
