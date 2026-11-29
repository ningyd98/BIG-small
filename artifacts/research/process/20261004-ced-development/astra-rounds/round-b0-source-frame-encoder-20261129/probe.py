"""Use the previous bounded hover driver and observe actual publication decisions."""
import hashlib
import json
from pathlib import Path
from cloud_edge_robot_arm.repositories.event_autonomy import visual_supervision

here = Path(__file__).resolve().parent
plan = json.loads((here/"plan.json").read_bytes())
driver, = [Path(p) for p in plan["evidence_sha256"] if p.endswith("/round-b0-hover-supervision-live-clock-20261129/probe.py")]
assert hashlib.sha256(driver.read_bytes()).hexdigest() == plan["evidence_sha256"][str(driver)]
native_observer_decision = visual_supervision.current_supervision_publication
observer_refusals = []

def observed_publication(prior, original, *args, **kwargs):
    accepted = native_observer_decision(prior, original, *args, **kwargs)
    if not accepted:
        observer_refusals.append(dict(at=kwargs["now"].isoformat(), revision=prior.owner_revision,
                                      publication_end=prior.effective_deadline_at.isoformat(),
                                      original_end=original.effective_deadline_at.isoformat()))
    return accepted

import yaml
registered = yaml.safe_load(Path("configs/research/baselines.yaml").read_bytes())["b0"]
assert plan["period_s"] == 5.0 and plan["period_s"] in registered["periods_s"]
assert registered["selected_period_s"] is None
source_text = driver.read_text()
insertion = 'for old, new in ['
assert source_text.count(insertion) == 1
source_text = source_text.replace(insertion, insertion + '\n    ("period=1.0", "period=5.0"),')
limit_code = """    ('assert len(frames)<64', 'assert len(frames) < plan["limits"]["max_camera_calls"]\\n        if hover["active"]:\\n            assert len(frames) - hover.setdefault("camera_count_at_entry", len(frames)) < plan["limits"]["max_in_action_camera_calls"]\\n        else:\\n            assert len(frames) < plan["limits"]["max_pre_action_camera_calls"]'),
"""
source_text = source_text.replace(insertion, insertion + "\n" + limit_code)
needle = 's.enter_context(patch.object(visual_supervision,"derive_supervision",measured_derive))'
assert source_text.count(needle) == 1
source_text = source_text.replace(needle, 's.enter_context(patch.object(visual_supervision,"current_supervision_publication",observed_publication))\n            '+needle)
needle = 'terminal=terminal,supervision_transactions='
assert source_text.count(needle) == 1
source_text = source_text.replace(needle, 'terminal=terminal,observer_refusals=observer_refusals,supervision_transactions=')

from collections import defaultdict
from functools import wraps
from threading import get_ident
from time import monotonic_ns

active_cost = defaultdict(lambda: [0, 0])
owner_thread = get_ident()

def profile_method(stack, obj, attr, label):
    original = getattr(obj, attr)
    @wraps(original)
    def observed(*args, **kwargs):
        if get_ident() != owner_thread or not hover["active"]:
            return original(*args, **kwargs)
        start = monotonic_ns()
        try:
            return original(*args, **kwargs)
        finally:
            counts = active_cost[label]
            counts[0] += 1
            counts[1] += monotonic_ns() - start
    stack.enter_context(patch.object(obj, attr, observed))

boundary_spans = []
step_window = {}

def install_boundary_timers(stack, episode):
    shield = episode.shield
    pre, post = shield.pre_check, shield.post_check
    def before(ctx):
        step_window["start_ns"] = round(ctx.step_started_at * 1e9)
        return pre(ctx)
    def after(ctx):
        step_window["end_ns"] = round(ctx.monotonic_now * 1e9)
        return post(ctx)
    stack.enter_context(patch.object(shield, "pre_check", before))
    stack.enter_context(patch.object(shield, "post_check", after))
    def trace(name):
        original = getattr(episode, name)
        @wraps(original)
        def wrapped(*args, **kwargs):
            if get_ident() != owner_thread or "start_ns" not in step_window or "end_ns" in step_window or hover["active"]:
                return original(*args, **kwargs)
            start = monotonic_ns()
            side = "pre" if hover["started"] is None else "post"
            try:
                return original(*args, **kwargs)
            finally:
                boundary_spans.append([side, name, start, monotonic_ns()])
        stack.enter_context(patch.object(episode,name,wrapped))
    for name in ("check_active","validate_role_boundary","require_native_action_evidence",
                 "refresh_worker_grounding","worker_dispatch_guard","recapture","apply_supervision"):
        trace(name)

from cloud_edge_robot_arm.vision.supervision import SupervisionContext, SupervisionDecision

transport_receipts = []
post_frame = {}
def supervise_locally(messages, schema):
    assert schema == SupervisionDecision.model_json_schema()
    assert len(transport_receipts) < plan["limits"]["max_supervisor_responses"]
    system, user = messages
    assert system["role"] == "system" and system["content"].startswith("You supervise a running robot")
    assert user["role"] == "user" and len(user["images"]) == 2 and all(user["images"])
    prefix = "Inspect the current task and robot state. "
    assert user["content"].startswith(prefix)
    context = SupervisionContext.model_validate_json(user["content"][len(prefix):].splitlines()[0])
    assert context.episode_id == issued[0][2] and context.task_instruction == owner.instruction
    assert context.observation_id not in {item["observation_id"] for item in transport_receipts}
    state = context.proprioception
    safe = (context.next_step_id == "step-01" and context.next_skill == "MOVE_ABOVE"
            and state.get("estop_engaged") is False and state.get("collision_detected") is False
            and state.get("gripper_open") is True and state.get("holding_object_id") is None)
    reply = SupervisionDecision(**context.model_dump(include={"episode_id","observation_id","state_version",
                                                               "next_step_id","plan_version"}),
                                recommendation="CONTINUE" if safe else "STOP",
                                reason="Registered local static-hover fixture checks observable robot state.")
    time.sleep(.125)
    transport_receipts.append(dict(**reply.model_dump(), image_sha256=[
        hashlib.sha256(image.encode("ascii")).hexdigest() for image in user["images"]]))
    return {"choices":[{"message":{"content":reply.model_dump_json()}}]}

def replace_once(program, before, after):
    assert program.count(before) == 1, before
    return program.replace(before, after)

def post_return_driver(program):
    program = replace_once(program, '        assert not calls', '''        if schema == SupervisionDecision.model_json_schema():
            return supervise_locally(messages, schema)
        assert not calls''')
    program = replace_once(program,'        else:\n            assert len(frames) < plan["limits"]["max_pre_action_camera_calls"]',
        '''        elif hover["started"] is None:
            assert len(frames) < plan["limits"]["max_pre_action_camera_calls"]
        else:
            assert hover.get("success") and backend.total_physics_steps == hover["end"]
            assert len(frames) - hover["camera_count_at_exit"] < 2''')
    program = replace_once(program,'                if episode.count >= 2:', '''                if kwargs.get("completion") is not None:
                    completion = kwargs["completion"]
                    assert not args and set(kwargs) == {"completion"} and not post_frame
                    assert completion is episode._worker_completion and hover.get("success")
                    assert completion.to_payload()["step_id"] == "step-01" and backend.total_physics_steps == hover["end"]
                    post_frame["completion_sha256"] = completion.digest()
                    observation = initial_capture(**kwargs)
                    post_frame.update(observation_id=observation.observation_id, checksum=observation.checksum_sha256,
                                      episode_id=observation.episode_id, tick=backend.total_physics_steps)
                    return observation
                if episode.count >= 2:''')
    program = replace_once(program,'            initial_capture=episode.recapture','''            from cloud_edge_robot_arm.vision import worker_runtime as runtime_module
            for obj, attr, label in [
                (episode, "check_active", "episode.check_active"),
                (owner, "_read_lease", "pilot.read_lease"),
                (episode, "validate_role_boundary", "episode.validate_role"),
                (runtime, "_check_optional_sources", "runtime.optional_sources"),
                (runtime.source.event_repository, "get_visual_supervision", "repository.supervision_read"),
                (runtime.source.event_repository, "transition_visual_supervision_if_current", "repository.supervision_write"),
                (visual_supervision, "derive_supervision", "supervision.derive"),
                (visual_supervision, "_apply", "supervision.apply"),
                (runtime, "_new_supervision_handle", "supervision.build_handle"),
                (runtime, "reserve_supervision_capture", "supervision.reserve_capture"),
                (runtime, "complete_supervision_capture", "supervision.complete_capture"),
                (runtime, "reserve_supervision_plan", "supervision.reserve_plan"),
                (runtime, "check_active_state", "runtime.check_active_state"),
                (runtime, "_read_lease", "runtime.read_lease"),
                (runtime, "_validate_role_sources", "runtime.role_sources"),
                (runtime_module, "pin_worker_source_inventory", "runtime.full_inventory"),
                (runtime, "_supervision_source_publication", "runtime.observer"),
                (runtime.source.event_repository, "get_visual_bootstrap", "repository.bootstrap"),
                (episode, "poll_step_supervision", "episode.poll_supervision"),
                (episode, "monitor_physics_state", "episode.monitor"),
            ]:
                profile_method(s, obj, attr, label)
            install_boundary_timers(s, episode)
            native_route = episode.worker_route
            def once_route(phase, *args, **kwargs):
                decision = native_route(phase, *args, **kwargs)
                if phase == "AFTER_EFFECT":
                    post_frame["decision"] = decision.value
                    raise o.ProbeBoundary("DEVELOPMENT_FIRST_EFFECT_ROUTE_RETURNED")
                return decision
            s.enter_context(patch.object(episode,"worker_route",once_route))
            initial_capture=episode.recapture''')
    return replace_once(program,'terminal=terminal,observer_refusals=', '''terminal=terminal,step_window=step_window,boundary_spans=boundary_spans,post_frame=post_frame,active_cost=active_cost,transport_receipts=transport_receipts,
                post_checks=[r for r in episode.records if r["layer"]=="SAFETY_POSTCHECK"],
                observer_refusals=''')

source_text = replace_once(source_text, 'hover.update(active=False, end=backend.total_physics_steps)',
                           'hover.update(active=False, end=backend.total_physics_steps, camera_count_at_exit=len(frames))')
source_text = replace_once(source_text, '    raise o.ProbeBoundary("DEVELOPMENT_FIRST_HOVER_RETURNED")','    return result')
source_text = replace_once(source_text,'exec(compile(driver, str(source), "exec"), globals())',
                           'exec(compile(post_return_driver(driver), str(source), "exec"), globals())')
from cloud_edge_robot_arm.research.native_action_timing import ActionTiming, use_action_timing
native_timing = ActionTiming()
source_text = replace_once(source_text, "        result = native_attempt(**kwargs)",
    "        with use_action_timing(native_timing):\n            result = native_attempt(**kwargs)")
source_text = replace_once(source_text, '        o.write(out/"hover.json", hover)',
    '        o.write(out/"native-timing.json", native_timing.payload())\n        o.write(out/"hover.json", hover)')
from cloud_edge_robot_arm.vision.raw_recorder_v3 import VisualRawRecorderV3
from unittest.mock import patch as patch_encoder
encode_frame = VisualRawRecorderV3._encode_frame
source_cost = []
def measure_source(self, payload):
    start = monotonic_ns()
    try:
        return encode_frame(self, payload)
    finally:
        if get_ident() != owner_thread:
            source_cost.append(monotonic_ns()-start)
with patch_encoder.object(VisualRawRecorderV3, "_encode_frame", measure_source):
    exec(compile(source_text, str(driver), "exec"), globals())
(Path(plan["private_output"])/"source-encode.json").write_text(json.dumps(source_cost))

