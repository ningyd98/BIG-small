"""Permit precisely the first owned reobservation in the original bounded worker."""
from pathlib import Path
import traceback
import hashlib
import json

here = Path(__file__).resolve().parent
plan = json.loads((here / "plan.json").read_bytes())
source = here.parent / "round-b0-native-plan-wait-clock-20261129/run_wait.py"
assert hashlib.sha256(source.read_bytes()).hexdigest() == plan["evidence_sha256"][str(source.relative_to(Path.cwd()))]
import mujoco
import numpy as np
from unittest.mock import patch
from cloud_edge_robot_arm.vision import owner_registration

def registered_file(suffix):
    filename, = [f for f in plan["evidence_sha256"] if f.endswith(suffix)]
    path = Path(filename)
    assert hashlib.sha256(path.read_bytes()).hexdigest() == plan["evidence_sha256"][filename]
    return path

helper = registered_file("/round-b0-live-hover-command-binding-20261129/probe.py").read_text()
helper = helper[helper.index("class PreviewFinished"):helper.index("driver = old.read_text()")]
helper = helper.replace('result["binding_hash"] = binding.binding_hash', 'result.update(binding_hash=binding.binding_hash, created=binding.created_at.isoformat(), expires=binding.valid_until.isoformat())')
helper = helper.replace('result.update(binding_hash=', 'receipts.append(binding)\n        result.update(binding_hash=')
exec(compile(helper, "sealed_candidate_preview", "exec"))
reference = json.loads(registered_file("/acquisition-8/source-frame.json").read_bytes())["observation"]
from dataclasses import replace
from datetime import UTC, datetime
from cloud_edge_robot_arm.vision import action_evidence
from cloud_edge_robot_arm.repositories.event_autonomy import visual_verification

from contextvars import ContextVar
transaction = ContextVar("hover_transaction", default=None)
phase_verdicts = visual_verification._phase_verdicts

def evaluate_phase(request, original, now):
    payload = request.to_payload()
    token = transaction.set((original,payload["publication"],payload["phase"],now))
    try:
        return phase_verdicts(request,original,now)
    finally:
        transaction.reset(token)

from cloud_edge_robot_arm.repositories.event_autonomy import visual_owner
from cloud_edge_robot_arm.repositories.event_autonomy import visual_supervision
supervision_transactions = []
active_request = ContextVar("measured_supervision_request", default=None)
native_derive = visual_supervision.derive_supervision
native_apply = visual_supervision._apply

def measured_derive(record, request, *args, **kwargs):
    row = {"transaction_at": kwargs["now"].isoformat()}
    token = active_request.set((request, row))
    try:
        result = native_derive(record, request, *args, **kwargs)
        row["disposition"] = result.write_disposition if result is not None else None
        return result
    finally:
        active_request.reset(token)
        supervision_transactions.append(row)

def measured_apply(state, request, now):
    scope = active_request.get()
    if scope is None or request is not scope[0]:
        return native_apply(state, request, now)
    row = scope[1]
    try:
        return native_apply(state, request, now)
    except Exception as error:
        row["error"] = str(error)
        raise
    finally:
        payload = request.to_payload()
        row.update(kind=payload["kind"], cursor=payload["cursor"], deadline=state["deadline_at"],
                   lease_expires=payload["lease"]["expires_at"])
        claim = state["claims"].get(payload["claim_id"])
        if claim and claim["observation"]:
            row["captured_at"] = claim["observation"]["captured_at"]

publication_reads = []
native_current = visual_owner.current_publication

def measured_current(record, *args, **kwargs):
    started = datetime.now(UTC)
    current = native_current(record, *args, **kwargs)
    finished = datetime.now(UTC)
    if kwargs.get("grounding_source_time") is None:
        publication_reads.append(dict(revision=record.owner_revision, current=current,
                                      started=started.isoformat(), finished=finished.isoformat()))
    return current

tracker_reads = []
from cloud_edge_robot_arm.vision.tracking import OpenCVTargetTracker
original_facts = OpenCVTargetTracker.facts

def measured_facts(tracker, observation, robot_state=None):
    result = original_facts(tracker, observation, robot_state)
    target = result.get("target_visible", {})
    tracker_reads.append(dict(frame=observation.observation_id, visible=target.get("value"),
                              reasons=target.get("reasons"), checked_at=tracker.last_binding_evaluated_at.isoformat(),
                              captured_at=observation.captured_at.isoformat()))
    return result

receipts = []
evidence_reads = []
numeric = json.loads(registered_file("/verdict.public.json").read_bytes())
expected = json.loads(registered_file("/endpoint.public.json").read_bytes())["params"]
passive = {row["step"]: (row["robot_qpos"][:7],row["ctrl"][:7],row["sim_time_s"])
           for row in map(json.loads,registered_file("/capture/physical.jsonl").read_bytes().splitlines())}
original_evidence = action_evidence.native_action_contract

def source_evidence(online, contract, step):
    action = original_evidence(online, contract, step)
    if not receipts:
        return action
    receipt, = receipts
    obs = online.observation
    read_at = datetime.now(UTC)
    tick = backend.total_physics_steps
    joint = backend.get_joint_state()
    scope = transaction.get()
    if scope is None:
        now = read_at
        owner_plan = runtime.original
        publication = runtime.publication.to_payload()
        phase = "CLOUD_RETURN" if step == owner_plan.requirements[step.step_id].original_step else "GROUNDED_LOCAL"
    else:
        owner_plan, publication, phase, now = scope
    if phase == "CLOUD_RETURN":
        matching_step = (step == receipt.original_requirements.original_step and contract == owner_plan.contract
                         and publication["checkpoint"]["checkpoint_hash"] == receipt.source_checkpoint_hash)
    else:
        current = getattr(episode,"_worker_grounding",None)
        if current is None:
            return action
        receipt = current
        compiled = owner_plan.contract.model_copy(update={"steps":[receipt.grounded_step if item.step_id == step.step_id else item
                                                               for item in owner_plan.contract.steps]})
        matching_step = (phase in {"GROUNDED_LOCAL","NATIVE_PRE_SAFETY","NATIVE_PRE_SKILL"}
                         and current.to_payload() == publication["grounding"] and step == current.grounded_step
                         and current.original_plan_hash == owner_plan.digest() and contract == compiled)
    valid = (matching_step and receipt.created_at <= now < receipt.valid_until and
             120 <= tick <= 1320 and not backend.command_records and
             (joint.positions,joint.efforts,joint.sim_time_s) == passive[tick] and
             joint.sim_time_s == obs.sim_time_s and
             receipt.grounded_step.parameters == expected and receipt.grounded_step.timeout_ms == 5000 and
             receipt.current_identity == owner_plan.identity and
             receipt.observation_id == obs.observation_id and receipt.observation_checksum_sha256 == obs.checksum_sha256 and
             receipt.calibration_version == obs.calibration_version and obs.episode_id == backend._episode_id and
             online.context_hash == visual_verification.native_action_context_hash(owner_plan.role_bundle_hash,contract,step.step_id))
    evidence_reads.append(dict(phase=phase,accepted=valid, durable=scope is not None, tick=tick, checked_at=read_at.isoformat(),evidence_time=now.isoformat(),created_at=receipt.created_at.isoformat(),valid_until=receipt.valid_until.isoformat(),frame=obs.observation_id))
    if not valid:
        return action
    return replace(action,evidence=replace(action.evidence,
        geometric_error_bound_m=numeric["target_geometry_m"]+numeric["max_terminal_servo_m"],
        motion_bound_m_s=numeric["motion_m_s"]))


branches = [json.loads(line) for line in registered_file("/branches.jsonl").read_bytes().splitlines()]
hover = {"started": None, "active": False, "targets": 0, "holds": 0}

def execute_hover(**kwargs):
    step = kwargs["step"]
    binding = kwargs["grounding"]
    start = backend.total_physics_steps
    assert hover["started"] is None and not backend.command_records and 120 <= start <= 1320
    assert kwargs["attempt"] == 1 and step.skill.value == "MOVE_ABOVE" and step.step_id == "step-01"
    assert step == binding.grounded_step and step.parameters == expected and step.timeout_ms == 5000
    assert binding.observation_id == episode.observation.observation_id and binding.to_payload() == runtime.publication.to_payload()["grounding"]
    assert robot._visual_servo_session is None
    mask = mujoco.mjtState.mjSTATE_INTEGRATION
    packed = np.empty(mujoco.mj_stateSize(backend._model, mask))
    mujoco.mj_getState(backend._model, backend._data, packed, mask)
    digest = hashlib.sha256(packed.tobytes()).hexdigest()
    branch = branches[start - 120]
    assert digest == branch["start_sha256"] and branch["delay"] == start - 120 and branch["skill_steps"] == 780
    admitted = datetime.now(UTC)
    assert binding.created_at <= admitted < binding.valid_until
    hover.update(active=True, started=start, admitted=admitted.isoformat(), expires=binding.valid_until.isoformat(),
                 state_sha256=digest, expected_position_error_m=branch["position_error_m"])
    try:
        result = native_attempt(**kwargs)
        hover.update(success=result.success, error_code=result.error_code,
                     returned=result.action_result.model_dump(mode="json") if result.action_result else None)
    finally:
        hover.update(active=False, end=backend.total_physics_steps)
        o.write(out/"hover.json", hover)
    raise o.ProbeBoundary("DEVELOPMENT_FIRST_HOVER_RETURNED")

def target_once(*args, **kwargs):
    assert hover["active"] and hover["targets"] < 780 and not hover["holds"]
    hover["targets"] += 1
    return native_target(*args, **kwargs)

def hold_once(*args, **kwargs):
    assert hover["active"] and not hover["holds"]
    hover["holds"] += 1
    return native_hold(*args, **kwargs)

drafts = []
driver = source.read_text()
for old, new in [
    ('for n in ("apply_joint_targets","apply_gripper_command","hold_current_joints","inject_fault","emergency_stop"):', """native_target = backend.apply_joint_targets
            native_hold = backend.hold_current_joints
            s.enter_context(patch.object(backend,"apply_joint_targets",target_once))
            s.enter_context(patch.object(backend,"hold_current_joints",hold_once))
            for n in ("apply_gripper_command","inject_fault"):"""),
    ('s.enter_context(patch.object(o.SkillExecutor,"execute_attempt",side_effect=o.ProbeBoundary("budget: skill")))', 'assert hover["started"] is None'),
    ("assert n>0 and backend.total_physics_steps+n<=1320", """limit = hover["started"] + 780 if hover["active"] else 1320
        assert n > 0 and backend.total_physics_steps + n <= limit"""),
    ("o.check_inputs()", """reg=o.read(here/'candidate.json')
assert o.digest(here/'plan.json') == reg['plan_sha256'] and o.digest(here/'probe.py') == reg['driver_sha256']
for field in ('source_sha256','evidence_sha256'):
    for name,digest in reg['modified'].items():
        if name in o.PLAN[field]:
            o.PLAN[field][name]=digest
o.check_inputs()"""),
    ("backend.observe_physics_steps(lambda _: episode.monitor_physics_state())",
     "backend.observe_physics_steps(lambda _: episode.monitor_physics_state(), after_step_capture=episode.poll_step_supervision)"),
    ('terminal=dict(type=type(ex).__name__,reason=str(ex),cause=str(ex.__cause__))',
     'terminal=dict(type=type(ex).__name__,reason=str(ex),cause=str(ex.__cause__),stack=[dict(file=f.filename,name=f.name,line=f.lineno) for f in traceback.extract_tb(ex.__traceback__)])'),
    ('o.PLAN["private_output"]+"-registered"', 'o.PLAN["private_output"]'),
    ("initial_capture=episode.recapture", """s.enter_context(patch.object(visual_supervision,"derive_supervision",measured_derive))
            s.enter_context(patch.object(visual_supervision,"_apply",measured_apply))
            s.enter_context(patch.object(visual_owner,"current_publication",measured_current))
            s.enter_context(patch.object(OpenCVTargetTracker,"facts",measured_facts))
            s.enter_context(patch.object(action_evidence,"native_action_contract",source_evidence))
            s.enter_context(patch.object(visual_verification,"native_action_contract",source_evidence))
            s.enter_context(patch.object(visual_verification,"_phase_verdicts",evaluate_phase))
            orig_worker=episode.run_worker_online
            def remember(draft):
                drafts.append(draft)
                return orig_worker(draft)
            s.enter_context(patch.object(episode,"run_worker_online",remember))
            initial_capture=episode.recapture"""),
    ('s.enter_context(patch.object(episode,"prepare_worker_step",side_effect=o.ProbeBoundary("DEVELOPMENT_NEXT_GROUNDING")))',
     '''native_attempt = recorder.execute_attempt
            s.enter_context(patch.object(recorder,"execute_attempt",execute_hover))'''),
    ("terminal=terminal,period_s=period",'terminal=terminal,supervision_transactions=supervision_transactions,publication_reads=publication_reads,tracker_reads=tracker_reads,evidence_reads=evidence_reads,progress=[r for r in episode.records if r["layer"] in {"WORKER_FRESH_GROUNDING","WORKER_DISPATCH_NATIVE_RECHECK","SAFETY_PRECHECK","ACTION_STARTED"}],period_s=period'),
    ("if episode.observation is not None:", "if episode.count >= 2:"),
    ("return initial_capture(*args,**kwargs)", """if episode.observation is None:
                    return initial_capture(*args,**kwargs)
                assert kwargs == {"advance_steps": 1} and not args
                before = backend.total_physics_steps
                obs = initial_capture(*args,**kwargs)
                raw_obs=obs.model_dump(mode="json")
                for key in ("source","scene_id","calibration_version","intrinsics","camera_to_world","width","height","depth_convention","rgb_png_base64","depth_float32_base64","valid_mask_base64"):
                    assert raw_obs[key] == reference[key], key
                assert obs is episode.observation and obs.episode_id == backend._episode_id == issued[0][2]
                assert obs.observation_id != issued[0][0] and obs.episode_id != reference["episode_id"]
                assert obs.captured_at > runtime.original.registered_at and not backend.command_records
                issued.append((obs.observation_id,obs.checksum_sha256,obs.episode_id))
                collect_candidate(episode,backend,out,drafts[0],runtime.original.contract.steps[0])
                o.write(out/"reobserve.json",dict(start_step=before,end_step=backend.total_physics_steps,
                    registered_at=runtime.original.registered_at.isoformat(),observation_id=obs.observation_id,
                    captured_at=obs.captured_at.isoformat(),source_binding=episode.tracker._binding_reason(obs)))
                return obs"""),
]:
    assert driver.count(old) == 1
    driver = driver.replace(old, new)
exec(compile(driver, str(source), "exec"), globals())
