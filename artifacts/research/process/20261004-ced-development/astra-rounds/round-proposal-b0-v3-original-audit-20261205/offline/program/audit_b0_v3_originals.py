"""Cold diagnostic for an actual pilot case without a complete formal evidence graph."""

from __future__ import annotations

import argparse
import base64
from collections import Counter
from contextlib import closing
from copy import deepcopy
from dataclasses import asdict
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import sqlite3
import struct
import traceback

from cloud_edge_robot_arm.datasets.rgbd.models import content_digest
from cloud_edge_robot_arm.research import freeze_evidence as last
from cloud_edge_robot_arm.research import protocol_evidence as legacy
from cloud_edge_robot_arm.research.cost_ledger import RequestCost
from cloud_edge_robot_arm.simulation.mujoco.episode_evaluator import (
    CompletionCriteria, PhysicalSample, _inside_region, evaluate_evidence,
)
from cloud_edge_robot_arm.vision.observations import RGBDObservation


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, payload):
    with path.open("x") as output:
        json.dump(payload, output, sort_keys=True, allow_nan=False, indent=2)
        output.write("\n")


def verify_members(root, inventory, reverse=False):
    need(type(inventory) is dict and bool(inventory), "inventory shape differs")
    for name, expected in sorted(inventory.items(), reverse=reverse):
        path = last._inside(root, name)
        need(path.is_file() and not path.is_symlink() and sha(path) == expected,
             f"original member differs: {name}")
    return len(inventory)


def evidence_pin(root, name, pointer=""):
    path=last._inside(root,name)
    return {"path":name,"pointer":pointer,"sha256":sha(path) if path.is_file() else None}


def assigned(trial):
    bundle=read(trial/"worker-preflight-a.json")
    claim=read(trial/"worker.claim.json")
    need(claim["registration_sha256"] == sha(trial/"worker-preflight-a.json"), "original preflight claim differs")
    need(claim["candidate_commit"] == bundle["commit"], "candidate commit binding differs")
    a=bundle["assignment"]
    case=trial/"worker/case"
    result=read(trial/"worker/outcome.json")
    source=read(case/"pilot-worker-source.json")
    need(source["pilot_assignment_hash"] == content_digest(a), "assignment digest differs")
    need(result["assignment_id"]==a["assignment_id"] and result["scope"]=="REAL_RUNTIME",
         "original outer result identity/scope differs")
    return case,a,result,source


def failure(call):
    try:
        call()
    except (OSError, ValueError, KeyError, TypeError) as error:
        output={"type":type(error).__name__,"text":str(error)}
        if isinstance(error,OSError):
            output.update(path=Path(error.filename).name if error.filename else None, errno=error.errno)
        output["frames"]=[{"function":row.name,"line":row.lineno,"file":Path(row.filename).name}
                          for row in traceback.extract_tb(error.__traceback__)]
        return output
    raise AssertionError("an unqualified input was accepted")


def entry(trial, output):
    case,a,result,_=assigned(trial)
    probe=read(trial/"worker/role-probe/role-probe-report.json")
    phases={
        "actual_first_failure":failure(lambda:last._audit_ced_case(case,a,result,probe)),
        "independent_context_path":failure(lambda:last.read_json(last._inside(case,"context.json"))),
        "independent_v2_schema_guard":failure(
            lambda:legacy._trace(case,a["base_assignment"],{"schema_version":"rgbd.raw-episode.v3"})
        ),
    }
    need(phases["actual_first_failure"]["path"]=="assignment.json","actual initial read changed")
    need(phases["independent_context_path"]["path"]=="context.json","separate context check changed")
    need(phases["independent_v2_schema_guard"]["type"]=="IncompleteEvidence",
         "v2 schema guard did not return incomplete")
    write(output,dict(module_sha256=sha(Path(last.__file__)),trace_module_sha256=sha(Path(legacy.__file__)),
                      module_file=last.__file__,trace_module_file=legacy.__file__,**phases))


def frames(raw, ledger, expected_episode, reverse=False):
    seen={}
    node=raw/"frames"
    names=ledger["allocated_acquisition_ids"]
    need(len(names)==len(set(names)),"duplicate acquisition allocation")
    need(set(names)=={p.name for p in node.iterdir() if p.is_dir()},"frame allocation differs")
    for frame_name in (reversed(names) if reverse else names):
        path=last._inside(raw,"frames/"+frame_name)
        meta=read(path/"source-frame.json")
        obs=RGBDObservation.model_validate(meta["observation"])
        need(obs.episode_id==expected_episode,"raw frame foreign episode")
        need((path/"rgb.png").read_bytes()==base64.b64decode(obs.rgb_png_base64,validate=True),
             "frame RGB differs")
        need((path/"depth.f32").read_bytes()==base64.b64decode(obs.depth_float32_base64,validate=True),
             "frame optical depth differs")
        need((path/"mask.u8").read_bytes()==obs.valid_mask_bytes(),"frame valid mask differs")
        blobs=(path/"instances.i32").read_bytes()
        ids=[item[0] for item in struct.iter_unpack("<i",blobs)]
        has_instances=meta["instances_available"]
        need(len(ids)==meta["instance_id_count"] and type(has_instances) is bool,
             "instance byte count/availability differs")
        if has_instances:
            labels={int(key) for key in meta["instance_labels"]}
            need(len(ids)==obs.width*obs.height and bool(labels) and set(ids)<=(labels|{-1}),
                 "raw instance arrays/labels differ")
        else:
            need(not ids and not meta["instance_labels"],"absent instance flags contradict bytes")
        passes=meta["pass_state_hashes"]
        need(len(passes)==(3 if has_instances else 2) and len(set(passes))==1,
             "non-atomic raw capture pass or inconsistent modality")
        seen[frame_name]=(obs,dict(
            capture_time_s=obs.sim_time_s, synchronized_passes=len(passes),
            instance_samples=len(ids), metadata_sha256=sha(path/"source-frame.json"),
            rgb_sha256=sha(path/"rgb.png"), depth_sha256=sha(path/"depth.f32"),
            validity_sha256=sha(path/"mask.u8"), instances_sha256=sha(path/"instances.i32"),
        ))
    return seen


def paired_operations(ledger, episode):
    rows=ledger["backend_operation_ledger"]
    begins={}
    ends={}
    for row in rows:
        operation=row["operation_id"]
        need(type(operation) is int and type(row["physics_step"]) is int,"invalid operation coordinates")
        need(row["phase"] in {"BEGIN","END"} and not row["error"] and not row["error_type"],
             "invalid recorded operation phase")
        kind=row["kind"]
        need(kind in {"RESET","PHYSICS","CONTROL","COMMAND","CAPTURE"},"unknown original operation")
        expected_episode=None if (kind,row["phase"])==("RESET","BEGIN") else episode
        need(row["episode_id"]==expected_episode,"operation foreign or unbound episode")
        if row["phase"]=="BEGIN":
            need(operation not in begins and operation not in ends,"duplicate operation begin")
            begins[operation]=row
        else:
            need(operation in begins and operation not in ends,"operation END lacks unique prior BEGIN")
            first=begins[operation]
            need(first["kind"]==kind and row["physics_step"]-first["physics_step"]==(kind=="PHYSICS"),
                 "operation phase step or kind differs")
            ends[operation]=row
    need(set(ends)==set(begins) and len(ends)==ledger["backend_operation_allocations"],
         "operation lifetime coverage differs")
    counts=Counter(row["kind"] for row in ends.values())
    steps=[row["physics_step"] for row in ends.values() if row["kind"]=="PHYSICS"]
    need(counts["RESET"]==1 and bool(steps) and steps==list(range(1,steps[-1]+1)),
         "reset or post integration coverage differs")
    return dict(by_kind=dict(counts),edges=len(rows),last_physics_step=steps[-1],
                end_rows=list(ends.values()),
                allocation_row_keys=sorted(set.intersection(*(set(row) for row in rows))))


def frame_join(acquisitions, operations, dt):
    result={}
    identities={}
    for name in sorted(acquisitions):
        obs,row=acquisitions[name]
        step=round(obs.sim_time_s/dt)
        need(abs(obs.sim_time_s-dt*step)<1e-9,"capture simulation time not on recorded step")
        identity=(obs.observation_id,obs.checksum_sha256)
        if identity in identities:
            earlier,first_step=identities[identity]
            need(step==first_step and row==acquisitions[earlier][1],
                 "repeated observation allocation disagrees with source bytes")
            result[name]=dict(row,step=step,relation="identical_observation_allocation",
                              duplicate_of=earlier, explicit_parent_not_available=True)
        else:
            identities[identity]=(name,step)
            result[name]=dict(row,step=step,relation="reset_capture" if step==0 else "capture_operation_step")
    captures=[x["physics_step"] for x in operations["end_rows"] if x["kind"]=="CAPTURE"]
    need(sorted(captures)==sorted(step for _,step in identities.values()),
         "unique captures do not join acquisition simulation steps")
    rows=operations["end_rows"]
    need([row["kind"] for row in rows[:2]]==["CAPTURE","RESET"]
         and captures.count(0)==1,"nested zero-step RESET capture differs")
    return result


def stop_and_derived(case, record, commands, samples, derived, op, owner):
    trial_end=op["last_physics_step"]
    stops=[v["action"] for v in record["verification_records"] if v["layer"]=="SAFE_STOP"]
    need(len(stops)==1 and stops[0]["success"],"no unique actual safe-stop receipt")
    stop=stops[0]
    need(stop["details"]["physics_steps"]==0 and not stop["state_before"]["estop_engaged"]
         and stop["state_after"]["estop_engaged"],"stop states/timing contradict zero-step latch")
    need([c["type"] for c in commands]==["hold_current_joints","emergency_stop"]
         and all(c["accepted"] and c["physics_step"]==trial_end
                 and c["episode_id"]==record["episode_id"] for c in commands),
         "actual protection command sequence/step differs")
    ledger_cmd=[c for c in op["end_rows"] if c["kind"]=="COMMAND"]
    need(len(ledger_cmd)==2 and all(c["physics_step"]==trial_end for c in ledger_cmd)
         and op["end_rows"].index(ledger_cmd[-1])>max(
             i for i,c in enumerate(op["end_rows"]) if c["kind"]=="PHYSICS"),
         "no complete terminal command closure")
    need(record["executed_actions"]==0 and not record["online_reported_complete"]
         and not record["physical_success"] and not record["success"]
         and owner["adopted_plans"]==0 and owner["owner_publications"]==0,
         "claimed success, skills or adoption contradict original no-plan worker")
    need([s["physics_step"] for s in samples]==list(range(120,trial_end+1))
         and all(s["episode_id"]==record["episode_id"] for s in samples),
         "derived sample identity/continuity differs")
    typed=[]
    for item in samples:
        fields=dict(item)
        for key in ("contact_pairs","self_collision_checked_pairs"):
            fields[key]=tuple(tuple(x) for x in fields[key])
        typed.append(PhysicalSample(**fields))
    score=evaluate_evidence(typed,CompletionCriteria("object","target_region"),
                            evaluation_start_step=120)
    need(json.loads(json.dumps(asdict(score)))==derived,"saved derived evaluation differs")
    return dict(latest_step=trial_end, first_evaluation_step=120, derived_samples=len(typed),
                placed_stably_s=score.placed_stable_s, object_inside_region=_inside_region(typed[-1]),
                provider_plan_adopted=False, executed_skills=0, protective_commands=2,
                physics_after_stop=0, terminal_reason=record["terminal_reason"],
                saved_derived_result_recomputed=True, source_physics_verdict=False)


def actual_owner(trial, source, assignment, inventory, copy_dir):
    parent=last._inside(trial,"worker/"+source["database_directory"])
    copy_dir.mkdir()
    def archived_snap(name):
        origin=parent/name
        need(not any(origin.with_name(name+suffix).exists() for suffix in ("-wal","-shm")),
             "archived SQLite has untracked sidecars")
        key=origin.relative_to(trial).as_posix()
        need(inventory[key]==sha(origin),"SQLite does not match original inventory")
        snapshot=copy_dir/name
        shutil.copyfile(origin,snapshot)
        need(sha(snapshot)==inventory[key],"SQLite private copy mismatch")
        conn=sqlite3.connect(snapshot.as_uri()+"?mode=ro&immutable=1",uri=True)
        conn.execute("PRAGMA query_only=ON")
        need(conn.execute("PRAGMA integrity_check").fetchone()==("ok",),"SQLite integrity check failed")
        return closing(conn)
    with archived_snap("jobs.sqlite") as conn:
        [(job,run,status,seed,index,manifest)]=conn.execute(
            "SELECT job_id,run_id,status,seed,attempt,manifest_json FROM simulation_jobs"
        ).fetchall()
        need((job,run,status,seed,index)==(source["job_id"],source["run_id"],source["status"],
            assignment["physics_seed"],source["attempt"]),"actual job/attempt differs")
        data=json.loads(manifest)
        need(data["pilot_assignment"]==assignment,"owner assignment differs")
        need(data["source_hashes"]==read(trial/"worker-preflight-a.json")["worker_sources"],
             "actual worker source hashes differ")
        [(worker,terminal,outcome)]=conn.execute(
            "SELECT worker_id,ended_at,result FROM simulation_job_attempts"
        ).fetchall()
        [(lease,actor,acquired,released,expires)]=conn.execute(
            "SELECT lease_id,worker_id,acquired_at,released_at,expires_at FROM simulation_job_leases"
        ).fetchall()
        need(worker==actor==source["worker_id"] and lease==source["lease_id"]
             and bool(terminal) and outcome==status and bool(released)
             and datetime.fromisoformat(acquired)<datetime.fromisoformat(released)<datetime.fromisoformat(expires),
             "owner shutdown/lease does not reproduce")
    with archived_snap("events.sqlite") as conn:
        [(raw,)]=conn.execute("SELECT payload_json FROM visual_bootstraps").fetchall()
        boot=json.loads(raw)
        phases=[entry["request"]["kind"] for entry in boot["history"]]
        need(phases==["RESERVE_INITIAL_CAPTURE","COMPLETE_CAPTURE","RESERVE_PLAN"]
             and not boot["planning_source_usable"] and boot["adopted_original_hash"] is None,
             "v3 plan adoption/ownership contradiction")
        counts={}
        for key in ("visual_original_plans","visual_owner_publications","command_acks"):
            counts[key]=conn.execute(f"SELECT count(*) FROM {key}").fetchone()[0]
        need(not any(counts.values()), "actual job has an unexpected plan/action ownership source")
    return dict(status=status, phase_history=phases, adopted_plans=counts["visual_original_plans"],
                owner_publications=counts["visual_owner_publications"], command_acks=counts["command_acks"],
                attempt_closed=True, lease_released=True)


def observed_wire(trial, case, role, episode, acquisitions):
    policy=read(case/"policy.json")
    settings=role["request_settings"]
    costs=read(case/"costs.json")
    rows=[RequestCost.model_validate(item) for item in costs["requests"]]
    recorded=read(case/"wire-index.json")
    [(entry,cost)]=last._join_b0_cost_wire(case,rows,recorded,last._model_evidence_hash(settings))
    need(cost.status=="TIMEOUT" and entry["response_present"] is False and not entry["response_path"],
         "request timeout/response contradiction")
    raw,reply=last._case_wire_payloads(case,entry)
    need(reply==b"" and not list((case/"wire").glob("*.response.raw")),
         "unexpected response original")
    matching=[]
    body=json.loads(raw)
    for name,(obs,_) in acquisitions.items():
        try:
            last._verify_b0_request_body(body,cost.model_role,obs,policy["instruction"],settings)
        except ValueError:
            continue
        matching.append(name)
    declared=[x for x in episode["verification_records"] if x["layer"]=="OBSERVATION"]
    [(registered,)]=[(last._registered_observation(p),) for p in (case/"frames").iterdir()]
    matching=[name for name in matching if acquisitions[name][0].checksum_sha256==registered.checksum_sha256]
    need(bool(matching) and len(declared)==1
         and declared[0]["checksum_sha256"]==registered.checksum_sha256,
         "original complete role body or observation link differs")
    net=(trial/"worker-network.strace").read_text()
    need(net and "socket(AF_INET" not in net and not re.search(r"\b(connect|sendto|sendmsg|sendmmsg)\(",net),
         "recorded worker network namespace proof differs")
    return dict(original_request_bytes=len(raw), original_request_sha256=sha(case/entry["request_path"]),
                local_attempts=len(rows), actual_provider_posts=0, provider_response_present=False,
                original_role_specific_request_reproduced=True, matching_observation_allocations=sorted(matching),
                timeout=cost.status, cost_ledger_cloud_attempts=costs["summary"]["cloud_model_requests"])


def candidate_disposition(schema, root, *, assignment=None, outcome=None, probe=None):
    if schema=="rgbd.raw-episode.v2":
        return last._audit_ced_case(root,assignment,outcome,probe)
    if schema!="rgbd.raw-episode.v3":
        raise ValueError("foreign evidence schema for B0 comparison")
    raw=root/"raw_episode_v3"
    report=read(raw/"raw-artifacts.json")
    ledger=read(raw/"allocation-ledger.json")
    need(ledger["source_binding"]=="BOUND" and report["source_consistency"]=="COMPLETE",
         "v3 complete graph unavailable; preserve UNBOUND/INCOMPLETE")
    need((raw/"raw-records.json").is_file() and (raw/"raw-envelope.json").is_file(),
         "v3 typed phase payloads missing")
    # This evidence-gap probe cannot assert the old audit's scene, actuator, and scoring clauses
    # on a version-3 graph. This diagnostic deliberately has no version-3 acceptance path.
    raise ValueError("v3 proof-to-formal-audit equivalence unavailable")


def earlier_paid(base):
    reg=read(base/"assignment.json")
    assignment=reg["assignment"] if "assignment" in reg else reg
    cases=[p for p in (base/"cases").iterdir() if p.is_dir()]
    need(len(cases)==1,"old paid original directory shape differs")
    case=cases[0]
    row=read(case/"case-result.json")
    source=read(case/"pilot-worker-source.json")
    need(assignment["assignment_id"]==row["assignment_id"] and source["pilot_assignment_hash"]==content_digest(assignment),
         "old separate archive assignment binding differs")
    [wire]=read(case/"wire-index.json")
    raw,reply=last._case_wire_payloads(case,wire)
    need(bool(raw) and bool(reply),"old actual provider response missing")
    ledger=read(case/"raw_episode_v3/allocation-ledger.json")
    status=read(case/"raw_episode_v3/raw-artifacts.json")
    return dict(seed=assignment["physics_seed"],root_assignment=True,
                case_assignment=(case/"assignment.json").is_file(), online_case_result=True,
                provider_response=True, typed_captures_dir=True,source_binding=ledger["source_binding"],
                source_consistency=status["source_consistency"],
                cannot_supply_other_episode=True, response_sha256=sha(case/wire["response_path"]))


def workbench_control(proof):
    record=read(proof)
    graph=record["graph"]
    need(graph["status"]=="COMPLETE","registered Workbench graph differs")
    return dict(scope=record["scope"],seed=record["seed"],graph_status="COMPLETE",proof_sha256=sha(proof),
                strict_B0_schema_result=failure(
                    lambda:candidate_disposition("rgbd.raw-episode.v4",Path("/workbench"))
                ))


def run_negatives(trial, case, raw, assignment, episode, timeline, ops, owner):
    commands=read(case/"commands.json")
    samples=read(case/"physical-evidence.json")
    score=read(case/"physical-outcome.json")
    rows=timeline["backend_operation_ledger"]
    def mutate_operations(mutate):
        broken=deepcopy(timeline)
        mutate(broken["backend_operation_ledger"])
        return paired_operations(broken,episode["episode_id"])
    def wrong_id():
        corrupted=deepcopy(assignment)
        corrupted["group_id"]="foreign"
        need(content_digest(corrupted)==read(case/"pilot-worker-source.json")["pilot_assignment_hash"],
             "assignment digest differs")
    def foreign_role():
        changed=deepcopy(read(trial/"worker/role-probe/role-probe-report.json"))
        changed["bundle_hash"]="0"*64
        need(changed["bundle_hash"]==read(case/"policy.json")["role_binding"]["bundle_hash"],
             "actual role bundle differs")
    def false_adoption():
        changed=dict(owner,adopted_plans=1)
        stop_and_derived(case,episode,commands,samples,score,ops,changed)
    def false_stop():
        changed=dict(episode,verification_records=[r for r in episode["verification_records"] if r["layer"]!="SAFE_STOP"])
        stop_and_derived(case,changed,commands,samples,score,ops,owner)
    def after_stop():
        changed=deepcopy(ops)
        changed["end_rows"].append({"kind":"PHYSICS","physics_step":ops["last_physics_step"]+1})
        stop_and_derived(case,episode,commands,samples,score,changed,owner)
    [wire]=read(case/"wire-index.json")
    changed=dict(wire,response_present=True)
    correct=read(raw/"raw-artifacts.json")["file_hashes"]
    one_rgb=next(k for k in correct if k.endswith("rgb.png"))
    absent=one_rgb.replace("rgb.png","absent.png")
    end=next(i for i,item in enumerate(rows) if item["kind"]=="PHYSICS" and item["phase"]=="END")
    return {
        "missing_member":failure(lambda:verify_members(raw,{absent:correct[one_rgb]})),
        "wrong_member_sha":failure(lambda:verify_members(raw,{one_rgb:"0"*64})),
        "foreign_assignment":failure(wrong_id),
        "foreign_role":failure(foreign_role),
        "duplicate_operation":failure(lambda:mutate_operations(lambda data:data.insert(0,data[0]))),
        "foreign_operation_episode":failure(lambda:mutate_operations(
            lambda data:data[end].update(episode_id="foreign"))),
        "post_physics_step_shift":failure(lambda:mutate_operations(
            lambda data:data[end].update(physics_step=data[end]["physics_step"]+1))),
        "false_plan_adoption":failure(false_adoption),
        "false_response_presence":failure(lambda:last._case_wire_payloads(case,changed)),
        "missing_safe_stop":failure(false_stop),
        "physics_after_stop":failure(after_stop),
        "foreign_v4":failure(lambda:candidate_disposition("rgbd.raw-episode.v4",case)),
    }


def inspect(trial, older, workbench, scratch, reverse):
    case,a,outer,source=assigned(trial)
    archive=read(trial/"archive-inventory.json")
    archive_count=verify_members(trial,archive,reverse)
    raw=case/"raw_episode_v3"
    artifacts=read(raw/"raw-artifacts.json")
    raw_count=verify_members(raw,artifacts["file_hashes"],reverse)
    ledger=read(raw/"allocation-ledger.json")
    episode=read(case/"episode.json")
    probe=read(trial/"worker/role-probe/role-probe-report.json")
    policy=read(case/"policy.json")
    need(episode["episode_id"]==outer["episode_id"] and episode["status"]==outer["status"],"episode/outer identity")
    need(policy["role_binding"]["bundle"]==probe["bundle"] and policy["supervision_period_s"]==a["period_s"]
         and policy["device_pipeline"]=="OPENCV" and policy["advance_physics_during_wait"] is True
         and policy["instruction"]=="Move the "+a["base_assignment"]["scene"]["scene_parameters"]["target"]["color_name"]
                                     +" block to the green region.",
         "policy/role/assignment mismatch")
    need(not ledger["observer_failures"] and not ledger["allocated_action_span_ids"],"raw observer/action claim differs")
    need(ledger["source_binding"]=="UNBOUND" and artifacts["source_consistency"]=="INCOMPLETE"
         and source["raw_episode_schema"]=="rgbd.raw-episode.v3",
         "expected v3 unbound original")
    need(not any((raw/name).exists() for name in ("raw-records.json","raw-envelope.json")),
         "unexpected full typed graph")
    ops=paired_operations(ledger,episode["episode_id"])
    acquired=frames(raw,ledger,episode["episode_id"],reverse)
    [clock]=[v for v in episode["verification_records"] if v["layer"]=="CLOCK_MAPPING"]
    joined=frame_join(acquired,ops,clock["physics_dt_s"])
    sql=actual_owner(trial,source,a,archive,scratch)
    derived=stop_and_derived(case,episode,read(case/"commands.json"),read(case/"physical-evidence.json"),
                            read(case/"physical-outcome.json"),ops,sql)
    wire=observed_wire(trial,case,probe,episode,acquired)
    fields={
        "assignment_origin":("VERIFIED","worker-preflight-a.json","/assignment","cross-check with stored SQLite manifest and output source digest"),
        "per_case_assignment_publication":("ABSENT","worker/case/assignment.json","","ordinary audit misses first file"),
        "stage_case_result_publication":("ABSENT","worker/case/case-result.json","","outer development outcome has a different publication path"),
        "v2_context_and_scene_reset":("ABSENT","worker/case/context.json","","ordinary v2 reset/header and initial controller fields missing"),
        "v3_physics_post_state_vectors":("ABSENT","worker/case/raw_episode_v3/raw-records.json","/physics","ledger count cannot supply engine state"),
        "v3_actuator_pre_vectors":("ABSENT","worker/case/raw_episode_v3/raw-records.json","/physics","ledger count cannot supply pre-step applied controller vectors"),
        "recorded_reset_and_steps":("PARTIAL","worker/case/raw_episode_v3/allocation-ledger.json","/backend_operation_ledger","recorded invocation bounds verified with operation identity"),
        "source_body_and_cameras":("VERIFIED","worker/case/raw_episode_v3/raw-artifacts.json","/file_hashes","rebuild six captures from declared bytes and join five distinct acquisition times to original capture step"),
        "perturbation_record":("PARTIAL","worker/case/perturbation.json","","actual assignment output but no engine reset vectors"),
        "policy_and_period":("VERIFIED","worker/case/policy.json","","role, period, instruction and WAIT match original assigned developer run"),
        "clock_wall":("PARTIAL","worker/case/episode.json","/verification_records","actual wall/sim values retained; UTC source mapping unavailable"),
        "request_body_and_local_timeout":("VERIFIED","worker/case/wire-index.json","/0","current original production wire and cost replay"),
        "provider_response_and_adoption":("VERIFIED","worker/case/pilot-worker-source.json","","verified absent via wire, job/lease and original events snapshot"),
        "protected_stop":("VERIFIED","worker/case/commands.json","","accepted hold and emergency stop at last recorded physics step"),
        "shield_verdict_for_ordinary_skill":("ABSENT","worker/case/episode.json","/verification_records","no ordinary skill was executed and no specific shield verdict is inferred"),
        "independent_physical_placement":("PARTIAL","worker/case/physical-evidence.json","","saved derived outcome replays, no independent full original reset-to-terminal vectors"),
    }
    matrix={k:dict(status=state,**evidence_pin(trial,path,ptr),method=method)
            for k,(state,path,ptr,method) in fields.items()}
    negatives=run_negatives(trial,case,raw,a,episode,ledger,ops,sql)
    ops.pop("end_rows")
    return dict(
        scope="DEVELOPMENT_SOURCE_COVERAGE_ONLY", seed=a["physics_seed"],
        archived_file_hashes=archive_count, v3_file_hashes=raw_count, operation_counts=ops,
        frames=joined, ownership=sql, terminal=derived, transport=wire,
        source_coverage=matrix, v3_state=dict(binding=ledger["source_binding"],consistency=artifacts["source_consistency"],
                                             validator_invoked=False, physical_payload_available=False),
        original_wall_s=outer["wall_duration_s"],
        v3_refusal=failure(lambda:candidate_disposition(source["raw_episode_schema"],case)),
        v2_delegation_refusal=failure(lambda:candidate_disposition("rgbd.raw-episode.v2",case,assignment=a,outcome=outer,probe=probe)),
        operations_controls=negatives, paid_archive=earlier_paid(older),
        workbench_v4=workbench_control(workbench), actual_new_requests=0, new_actions=0,
        formal_allocations=0,
    )


def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=["entry","matrix"])
    p.add_argument("--trial",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--older",type=Path)
    p.add_argument("--workbench",type=Path)
    p.add_argument("--sqlite-copy",type=Path)
    p.add_argument("--reverse",action="store_true")
    args=p.parse_args()
    if args.mode=="entry":
        entry(args.trial,args.out)
    else:
        write(args.out,inspect(args.trial,args.older,args.workbench,args.sqlite_copy,args.reverse))


if __name__=="__main__":
    main()
