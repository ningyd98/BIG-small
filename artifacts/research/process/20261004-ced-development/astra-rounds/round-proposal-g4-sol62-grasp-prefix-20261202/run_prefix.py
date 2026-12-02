"""Single development recovery from an actual committed grasp in MuJoCo."""

import argparse
import base64
import json
import math
import os
import sys
import time
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
PAIR = HERE.parent / "round-proposal-g4-paired-development-20261201"
sys.path[:0] = [str(HERE), str(ROOT / "src"), str(ROOT), str(PAIR)]

import egl_probe  # noqa: E402
import run_pair as pair  # noqa: E402

from cloud_edge_robot_arm.cloud.replanning.merge import ReplanMergeValidator  # noqa: E402
from cloud_edge_robot_arm.cloud.replanning.role_visual_repair import (  # noqa: E402
    VisualRepairIntent,
)
from cloud_edge_robot_arm.contracts.models import (  # noqa: E402
    ExecutionCheckpoint,
    LocalReplanningRequest,
    LocalReplanningResponse,
)

assert Path(pair.__file__) == PAIR / "run_pair.py"
assert Path(egl_probe.__file__).resolve() == HERE / "egl_probe.py"
PairRefusal = pair.PairRefusal
check = pair.check
PREFIX = ("move_above", "approach", "grasp")
SUFFIX = ("lift", "move_to_region", "place", "release")
SKILLS = dict(zip(SUFFIX, ("LIFT", "MOVE_TO_REGION", "PLACE", "RELEASE"), strict=True))
PRIVATE = ROOT / "cache/research/proposal-all-tests-sol62-20261130/g4-sol62-grasp-prefix-01"
PREFLIGHT = "preflight-egl-03"
PAID = "paid-egl-02"
EGL_PLAN = HERE.parent / "round-proposal-g4-sol62-prefix-paid-egl-20261202/plan.json"


def check_age(cloud, local, now):
    pair.require_age(cloud, now, 10, "CLOUD_REPAIR_EXPIRED")
    pair.require_age(local, now, 5, "LOCAL_FRAME_NOT_CURRENT")


def authorize_suffix(completed, proposed):
    check(
        tuple(completed) == PREFIX and tuple(proposed) == SUFFIX,
        "COMMITTED_PREFIX_OR_WINDOW_CHANGED",
    )


def approved_trial_path(spelling, live, private=PRIVATE):
    expected = private / (PAID if live else PREFLIGHT) / "raw"
    check(
        spelling == str(expected)
        and expected.parent.is_dir()
        and expected == expected.resolve()
        and not any(path.is_symlink() for path in (expected, *expected.parents))
        and not expected.exists(),
        "PRIVATE_TRIAL_PATH_REQUIRED",
    )
    return expected


def approved_receipts(spellings, private=PRIVATE):
    records = tuple(private / f"{PREFLIGHT}-{name}.json" for name in ("a", "b"))
    check(
        len(spellings) == 2
        and set(spellings) == {str(record) for record in records}
        and all(
            record.is_file()
            and record == record.resolve()
            and not any(path.is_symlink() for path in (record, *record.parents))
            for record in records
        )
        and records[0].read_bytes() == records[1].read_bytes(),
        "INDEPENDENT_PREFLIGHT_NOT_PROVEN",
    )
    return records


def completed_effect_ids(completed, episode):
    check(tuple(completed) == PREFIX, "COMMITTED_PREFIX_OR_WINDOW_CHANGED")
    for name, effect in completed.items():
        row = effect["receipt"]
        check(
            effect["effect"] == f"{episode}/{name}"
            and row.get("step_id") == name
            and row.get("success") is True
            and (row.get("action") or {}).get("success") is True,
            "COMMITTED_EFFECT_OR_RECEIPT_CHANGED",
        )
    return tuple(completed)


def parse_proposals(intent, binding):
    check(intent.binding_hash == binding, "REPAIR_BINDING_CHANGED")
    proposals = {p.step_id: p for p in intent.replacements}
    authorize_suffix(PREFIX, [p.step_id for p in intent.replacements])
    for name, proposal in proposals.items():
        check(proposal.skill.value == SKILLS[name], "AUTHORIZED_SKILL_CHANGED")
        check(
            proposal.target_pixel is None
            and (proposal.destination_pixel is None) == (name == "lift"),
            "REPAIR_PIXEL_MISSING_OR_UNEXPECTED",
        )
    return proposals


def locate_region(frame, initial):
    check(
        frame.episode_id == initial.episode_id
        and frame.source == "mujoco_camera"
        and (frame.width, frame.height) == (640, 480)
        and frame.calibration_version == initial.calibration_version
        and frame.intrinsics == initial.intrinsics
        and frame.camera_to_world == initial.camera_to_world,
        "LOCAL_CAPTURE_IDENTITY",
    )
    pair.require_age(frame.captured_at, datetime.now(UTC), 5, "LOCAL_FRAME_NOT_CURRENT")
    pair.RGBDObservation.model_validate(frame.model_dump())
    rgb = cv2.imdecode(
        np.frombuffer(base64.b64decode(frame.rgb_png_base64), dtype=np.uint8), cv2.IMREAD_COLOR
    )
    hue, saturation, brightness = cv2.split(cv2.cvtColor(rgb, cv2.COLOR_BGR2HSV))
    component, mask = pair.component(
        frame,
        (hue >= 45) & (hue <= 85) & (saturation > 70) & (brightness > 70),
        1000,
        "GREEN",
    )
    target = component["world"]
    check(
        math.dist((target["x"], target["y"]), pair.base.PLACE_XY) <= 0.005
        and abs(target["z"]) <= 0.008,
        "LOCAL_REGION_MISMATCH",
    )
    marker = pair.detect_pose_marker(
        frame, pair.PoseMarkerRegistration(7, 0.045, pair.base.ASSET_SHA)
    )
    return component | {"marker_status": marker.status, "marker_reason": marker.reason}, mask


def build_context(contract, completed, robot, frame, fault, region):
    completed_ids = completed_effect_ids(completed, frame.episode_id)
    pending = tuple(step.step_id for step in contract.steps if step.step_id not in completed_ids)
    authorize_suffix(completed_ids, pending)
    state = robot.get_state()
    robot_state = state.model_dump(mode="json")
    target = {"held_object_id": state.holding_object_id, "verified_destination": region["world"]}
    checkpoints = ExecutionCheckpoint(
        checkpoint_id=f"{frame.episode_id}-held",
        task_id=contract.task_id,
        plan_id=f"{contract.task_id}-plan",
        plan_version=contract.plan_version,
        command_seq=contract.command_seq,
        robot_id="mujoco-reference-arm",
        current_step_id="lift",
        current_step_index=3,
        failed_step_id="lift",
        last_successful_step_id="grasp",
        completed_step_ids=list(completed_ids),
        pending_step_ids=list(pending),
        scene_version=contract.scene_version,
        scene_timestamp=frame.captured_at,
        robot_state=robot_state,
        target_state=target,
        safety_state={
            "original_refusal_sha256": pair.digest(fault),
            "committed_receipts_sha256": pair.digest(completed),
        },
    )
    invalid = f"{frame.episode_id}/missing-scene-before-lift"
    dependencies = [
        pair.StepDependency(
            step.step_id,
            (),
            (invalid,) if step.step_id == "lift" else (),
            f"effect:{step.step_id}" if step.skill.value in pair.NONREPEATABLE else None,
            step.step_id in completed_ids,
        )
        for step in contract.steps
    ]
    context = pair.VisualRepairContext(
        contract,
        checkpoints,
        dependencies,
        frozenset({invalid}),
        pair.OnlineEvidenceSnapshot(
            frame,
            state,
            target,
            contract.plan_version,
            contract.command_seq,
            pair.digest(checkpoints),
        ),
        {},
    )
    request = LocalReplanningRequest(
        request_id=f"{frame.episode_id}-held-repair",
        trigger_event_id=invalid,
        task_id=contract.task_id,
        plan_id=checkpoints.plan_id,
        robot_id=checkpoints.robot_id,
        current_plan_version=contract.plan_version,
        current_command_seq=contract.command_seq,
        completed_step_ids=list(completed_ids),
        last_successful_step_id="grasp",
        failed_step_id="lift",
        current_scene_version=contract.scene_version,
        current_robot_state=robot_state,
        current_target_state=target,
        safe_resume_state={"mode": "MEASURED_DUAL_CONTACT_HOLD"},
        idempotency_key=f"{frame.episode_id}/held-repair-2",
    )
    return context, request


def fixture_intent(frame, binding, region):
    return VisualRepairIntent.model_validate(
        {
            "schema_version": "role.visual-repair-intent.v1",
            "binding_hash": binding,
            "replacements": [
                {
                    "step_id": name,
                    "skill": skill,
                    "target_pixel": None,
                    "destination_pixel": None if name == "lift" else tuple(region["pixel"]),
                }
                for name, skill in SKILLS.items()
            ],
        }
    )


def cloud_request(planner, ledger, frame, binding, directory):
    # The single slot is persistent across terminal failure and a process restart.
    fd = os.open(
        PRIVATE / "paid.claim", os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600
    )
    with os.fdopen(fd, "w") as claim:
        json.dump({"episode_id": frame.episode_id, "binding_hash": binding}, claim)
        claim.flush()
        os.fsync(claim.fileno())
    planner.cost_ledger = ledger
    planner.model_role = "REPLANNER"
    snapshot = planner.model_snapshot
    check(snapshot is not None, "MODEL_PROFILE_SNAPSHOT_MISSING")
    size, coord = snapshot.image_size, snapshot.coordinate_system
    wire = {}

    def observe(phase, path, body):
        check(phase not in wire and path == "/v1/chat/completions", "WIRE_DUPLICATE_OR_FOREIGN")
        text = body.decode("utf-8", errors="strict")
        check(
            not pair._text_contains_credential(text, planner._api_key)
            and not ("authorization" in text.lower() and "bearer " in text.lower()),
            "WIRE_NOT_SAFE_TO_SAVE",
        )
        data = json.loads(body)
        if phase == "REQUEST":
            images = [
                part
                for message in data["messages"]
                if isinstance(message["content"], list)
                for part in message["content"]
                if part["type"] == "image_url"
            ]
            check(
                len(images) == 2 and data["model"] == pair.CURRENT_SOL_MODEL, "WIRE_INPUT_MISMATCH"
            )
        else:
            model = str(data.get("model"))
            check(
                bool(data.get("error"))
                or model == pair.CURRENT_SOL_MODEL
                or model.startswith(pair.CURRENT_SOL_MODEL + "-"),
                "WIRE_OUTPUT_MODEL_MISMATCH",
            )
        wire[phase] = {
            "sha256": pair.sha(body),
            "bytes": len(body),
            "model": data.get("model"),
            "usage": data.get("usage"),
        }
        with (directory / f"cloud-{phase.lower()}.body").open("xb") as file:
            file.write(body)
        pair.write_json(directory / "wire.json", wire)

    schema = VisualRepairIntent.model_json_schema()
    task = {
        "binding_hash": binding,
        "source_frame_sha256": frame.checksum_sha256,
        "authorized_steps": SKILLS,
        "failure": "The local scene snapshot was missing before LIFT. GRASP was already completed.",
    }
    messages = pair.build_visual_messages(
        json.dumps(task, sort_keys=True),
        frame,
        image_size=size,
        coordinate_system=coord,
        decision_schema=schema,
    )
    coordinate = (
        "integer pixels in the transmitted image"
        if coord == "pixel"
        else "integer coordinates normalized from 0 to 1000"
    )
    messages[0]["content"] = (
        "Copy binding_hash exactly. In this order return lift LIFT, move_to_region MOVE_TO_REGION, "
        "place PLACE, release RELEASE. All target_pixel values must be null. For lift both pixels "
        "must be null. For the other three set destination_pixel to an interior point in the flat "
        "green placement square. The image origin is top left; use [u,v] "
        + coordinate
        + ". Do not propose another grasp. Return only JSON. Schema: "
        + json.dumps(schema, sort_keys=True)
    )
    planner.raw_transport_observer = observe
    try:
        response = pair._request_visual_json(planner, messages, schema)
    except (pair.RGBDModelUnavailable, OSError) as error:
        raise PairRefusal(f"CLOUD_REPAIR_TRANSPORT:{type(error).__name__}") from error
    check(
        len(ledger.requests()) == 1 and set(wire) == {"REQUEST", "RESPONSE"},
        "WIRE_RECEIPT_INCOMPLETE",
    )
    return pair.parse_intent(response), size, coord


def merge(context, request, proposals, frame, local, masks, size, coord):
    check_age(frame.captured_at, local.captured_at, datetime.now(UTC))
    check(
        local.observation_id != frame.observation_id and local.captured_at >= frame.captured_at,
        "LOCAL_REVIEW_NOT_FRESH",
    )
    originals = {step.step_id: step for step in context.active_contract.steps}
    for proposal in proposals.values():
        if proposal.destination_pixel is None:
            continue
        u, v = pair.model_to_observation_pixel(
            proposal.destination_pixel, frame, image_size=size, coordinate_system=coord
        )
        first = frame.world_point((u, v))
        second = local.world_point((u, v))
        check(
            bool(masks[0][v, u])
            and bool(masks[1][v, u])
            and math.dist((first.x, first.y, first.z), (second.x, second.y, second.z)) <= 0.005,
            "CLOUD_PIXEL_NOT_IN_VERIFIED_GREEN_REGION",
        )
    response = LocalReplanningResponse(
        request_id=request.request_id,
        new_steps=[originals[name] for name in proposals],
        new_plan_version=request.current_plan_version + 1,
        new_command_seq=request.current_command_seq + 1,
        planner_name=pair.CURRENT_SOL_MODEL,
        prompt_version="g4-held-prefix-v1",
    )
    validator = ReplanMergeValidator()
    valid, errors = validator.validate_candidate(
        request=request,
        response=response,
        active_contract=context.active_contract,
        checkpoint=context.checkpoint,
    )
    check(valid, "MERGE_REJECTED:" + ", ".join(errors))
    steps = validator.merge_steps(
        scope=request.requested_replan_scope,
        active_steps=context.active_contract.steps,
        replacement_steps=response.new_steps,
        failed_step_id="lift",
        completed_step_ids=list(PREFIX),
    )
    check(
        [step.step_id for step in steps] == list((*PREFIX, *SUFFIX))
        and [step.model_dump_json() for step in steps[:3]]
        == [originals[name].model_dump_json() for name in PREFIX],
        "COMMITTED_PREFIX_MODIFIED",
    )
    return context.active_contract.model_copy(
        update={
            "steps": steps,
            "plan_version": response.new_plan_version,
            "command_seq": response.new_command_seq,
            "issued_at": datetime.now(UTC),
        }
    )


def held(physical):
    return (
        physical.left_finger_contact and physical.right_finger_contact and not physical.gripper_open
    )


def mechanical_hold(backend, robot, physical, speeds, event, name):
    backend.hold_current_joints()
    for _ in range(20):
        backend.step(steps=24)
        recent = physical[-25:]
        if (
            len(recent) == 25
            and recent[-1].sim_time_s - recent[0].sim_time_s >= 0.1 - 1e-8
            and all(held(row) for row in recent)
            and max(speeds[-25:]) <= 0.02
        ):
            state = robot.get_state()
            check(
                state.holding_object_id == "object"
                and not state.estop_engaged
                and not state.collision_detected,
                "SAFE_GRASP_HOLD_MISSING",
            )
            event(name, first_step=recent[0].physics_step, last_step=recent[-1].physics_step)
            return
    raise PairRefusal("SAFE_GRASP_HOLD_MISSING")


def attempt(executor, robot, backend, contract, name, event, freshness=None):
    step = next(item for item in contract.steps if item.step_id == name)
    if name == "lift":
        step = pair.base.make_step("LIFT", robot)
        contract = contract.model_copy(
            update={
                "steps": [step if item.step_id == name else item for item in contract.steps],
            }
        )
    if name == "release":
        state = robot.get_state()
        check(
            state.holding_object_id == "object"
            and math.dist((state.tcp_pose.x, state.tcp_pose.y), pair.base.PLACE_XY) <= 0.010
            and abs(state.tcp_pose.z - 0.045) <= 0.010,
            "RELEASE_OUTSIDE_VERIFIED_DESTINATION",
        )
    executor.start_step()
    before = len(backend.command_records)
    boundary = datetime.now(UTC)
    if freshness is not None:
        check_age(*freshness, boundary)
    result = executor.execute_attempt(contract=contract, step=step, attempt=1)
    row = {
        "step_id": step.step_id,
        "skill": step.skill.value,
        "plan_version": contract.plan_version,
        "command_seq": contract.command_seq,
        "command_index_before": before,
        "command_index_after": len(backend.command_records),
        "success": result.success,
        "dispatch_boundary_utc": boundary.isoformat(),
        "action": result.action_result.model_dump(mode="json") if result.action_result else None,
        "error_code": result.error_code,
        "error": result.error.model_dump(mode="json") if result.error else None,
        "post_safety": result.post_safety_decision,
    }
    event("ATTEMPT", **row)
    return row


def run(directory, planner, egl_identity):
    directory.mkdir(mode=0o700)
    live = planner is not None
    samples, clocks, speeds, events = [], [], [], []
    counts = {"explicit_rgbd_frames": 0, "skipped_cached_refreshes": 0}
    ledger = pair.CostLedger()
    criteria = pair.CompletionCriteria(object_id="object", target_region_id="target_region")
    config = pair.SimulatorConfig(
        model_path=str(pair.base.ASSET), camera_width=640, camera_height=480, seed=31
    )
    start_time = start_step = None
    enforce_deadline = False
    refusal = None
    with pair.MuJoCoCaptureSession(config) as capture:
        backend = capture._backend
        backend._camera._renderer._gl_context.make_current()
        actual_renderer = egl_probe.current_fingerprint()
        check(actual_renderer == egl_identity, "CAPTURE_EGL_IDENTITY_CHANGED")
        pair.write_json(directory / "egl-context.json", actual_renderer)
        robot = pair.MuJoCoSkillRobot(backend)
        repository = pair.InMemoryRepository()
        provider = pair.base.SceneAndTelemetry(capture, backend)
        provider.drop_first_scene = False
        shield = pair.research_safety_shield()
        executor = pair.SafetySkillExecutor(
            robot=robot,
            registry=pair.SkillRegistry.default(),
            shield=shield,
            context_builder=shield.context_builder,
            scene_provider=provider,
            telemetry_provider=provider,
            repository=repository,
        )

        def elapsed():
            return None if start_time is None else time.monotonic() - start_time

        def event(stage, **details):
            events.append(
                {
                    "stage": stage,
                    "step": backend.total_physics_steps,
                    "sim_time_s": backend.get_sim_time(),
                    "wall_since_fault_s": elapsed(),
                    "utc": datetime.now(UTC).isoformat(),
                    **details,
                }
            )
            pair.write_json(directory / "events.json", events)

        def sample(raw):
            samples.append(pair.sample_physical_observation(raw, criteria))
            clocks.append(elapsed())
            speeds.append(max(map(abs, raw.joint_velocities_rad_s)))
            if enforce_deadline:
                check(clocks[-1] < pair.RCAP, "RECOVERY_DEADLINE_60S")

        with (
            pair.base.explicit_rgbd_at_boundaries(capture, robot, counts),
            backend.observe_physics_steps(sample),
        ):
            sample(backend.current_physics_observation())
            try:
                backend.step(steps=120)
                initial = capture.capture()
                pair.save_observation(initial, directory / "initial")
                pair.locate(initial, initial.episode_id)
                contract = pair.base.make_contract(initial.episode_id, robot)
                executor.start_task()
                completed = {}
                for name in PREFIX:
                    action = attempt(executor, robot, backend, contract, name, event)
                    check(
                        action["success"] and action["action"] is not None,
                        f"{name}:{action['error_code']}",
                    )
                    completed[name] = {"receipt": action, "effect": f"{initial.episode_id}/{name}"}
                mechanical_hold(backend, robot, samples, speeds, event, "HELD_BEFORE_FAULT")
                start_step, start_time = backend.total_physics_steps, time.monotonic()
                enforce_deadline = True
                event(
                    "FAULT",
                    injected_input="ONE_SCENE_SNAPSHOT_MISSING",
                    after="grasp",
                    before="lift",
                )
                provider.drop_first_scene = True
                fault = attempt(executor, robot, backend, contract, "lift", event)
                check(
                    not provider.drop_first_scene
                    and not fault["success"]
                    and fault["action"] is None
                    and fault["error_code"] == "SAFETY_PAUSE_REQUESTED"
                    and (fault["error"] or {}).get("details", {}).get("reason_code")
                    == "SCENE_MISSING"
                    and fault["command_index_before"] == fault["command_index_after"],
                    "EXPECTED_LOCAL_SCENE_REJECTION_NOT_OBSERVED",
                )
                mechanical_hold(backend, robot, samples, speeds, event, "HELD_AFTER_FAULT")
                frame = capture.capture()
                pair.save_observation(frame, directory / "request")
                region, region_mask = locate_region(frame, initial)
                context, request = build_context(contract, completed, robot, frame, fault, region)
                window = pair.authorized_window(context, True)
                authorize_suffix(window.preserved_step_ids, window.replace_step_ids)
                check(
                    window.first_affected_step_id == "lift"
                    and window.expected_plan_version == contract.plan_version
                    and window.expected_command_seq == contract.command_seq
                    and tuple((*window.preserved_step_ids, *window.replace_step_ids))
                    == tuple(step.step_id for step in contract.steps),
                    "REPAIR_WINDOW_VERSION_OR_FIRST_STEP_CHANGED",
                )
                pair.write_json(
                    directory / "contract-before.json", contract.model_dump(mode="json")
                )
                pair.write_json(
                    directory / "checkpoint.json", context.checkpoint.model_dump(mode="json")
                )
                bound, _ = pair.binding_for(frame, context, request, window)
                bound.update(
                    scope="g4-sol62-held-prefix-development", committed=completed, fault=fault
                )
                binding = pair.digest(bound)
                pair.write_json(directory / "binding.json", {"bound": bound, "digest": binding})
                event(
                    "RECOVERY_BOUND", source=frame.evidence(), window=asdict(window), region=region
                )
                if live:
                    intent, size, coord = cloud_request(planner, ledger, frame, binding, directory)
                else:
                    intent, size, coord = (
                        fixture_intent(frame, binding, region),
                        (640, 480),
                        "pixel",
                    )
                pair.write_json(directory / "intent.json", intent.model_dump(mode="json"))
                current = capture.capture()
                pair.save_observation(current, directory / "local-review")
                state = robot.get_state()
                check(
                    state.holding_object_id == "object"
                    and held(samples[-1])
                    and not state.estop_engaged
                    and not state.collision_detected
                    and speeds[-1] <= 0.02,
                    "GRASP_HOLD_CHANGED_BEFORE_REVIEW",
                )
                reviewed, review_mask = locate_region(current, initial)
                proposals = parse_proposals(intent, binding)
                merged = merge(
                    context,
                    request,
                    proposals,
                    frame,
                    current,
                    (region_mask, review_mask),
                    size,
                    coord,
                )
                pair.write_json(directory / "merged.json", merged.model_dump(mode="json"))
                event(
                    "LOCAL_REVIEW",
                    region=reviewed,
                    display_size=size,
                    coordinate_system=coord,
                    source=frame.evidence(),
                    current=current.evidence(),
                )
                check_age(frame.captured_at, current.captured_at, datetime.now(UTC))
                for name in SUFFIX:
                    check(
                        elapsed() < pair.RCAP and name not in completed and held(samples[-1]),
                        "RECOVERY_DEADLINE_OR_COMMITTED_EFFECT_OR_HOLD",
                    )
                    freshness = (frame.captured_at, current.captured_at) if name == "lift" else None
                    result = attempt(executor, robot, backend, merged, name, event, freshness)
                    check(
                        result["success"] and result["action"] is not None,
                        f"{name}:{result['error_code']}",
                    )
                    completed[name] = result
                    if name == "lift":
                        backend.step(steps=120)
            except (PairRefusal, pair.base.Refusal, ValueError) as exc:
                refusal = str(exc)
                event("REFUSED", reason=refusal)
            finally:
                enforce_deadline = False
                backend.hold_current_joints()
                backend.step(steps=math.ceil(1.2 / config.physics_dt_s))
                pair.save_observation(capture.capture(), directory / "final")
                pair.write_json(directory / "physics.json", [asdict(row) for row in samples])
                pair.write_json(
                    directory / "clocks.json", {"wall_s": clocks, "peak_joint_speed_rad_s": speeds}
                )
                pair.write_json(directory / "commands.json", backend.command_records)
                pair.write_json(
                    directory / "shield.json",
                    [asdict(row) for row in repository.list_audit_events(samples[0].episode_id)],
                )
            outcome = pair.evaluate_evidence(samples, criteria, evaluation_start_step=start_step)
            result = {
                "live": live,
                "formal_g4": False,
                "episode_id": samples[0].episode_id,
                "seed": 31,
                "fault_start_step": start_step,
                "physical": asdict(outcome),
                "final_center_xyz_m": samples[-1].object_position_m,
                "refusal": refusal,
                "requests": [item.model_dump(mode="json") for item in ledger.requests()],
                "camera_counts": counts,
            }
            pair.write_json(directory / "result.json", result)
            return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", required=True)
    parser.add_argument("--approved-preflight", nargs=2)
    args = parser.parse_args()
    plan = HERE / "plan.json"
    record = json.loads(plan.read_bytes())
    raw = approved_trial_path(args.raw, bool(args.approved_preflight))
    for name, digest in record["input_sha256"].items():
        check(pair.sha((ROOT / name).read_bytes()) == digest, f"PINNED_INPUT_CHANGED:{name}")
    egl_receipt = PRIVATE / "egl-diagnostic/escalated-context.json"
    egl_identity = json.loads(egl_receipt.read_bytes())
    device, _ = egl_probe.selected_software()
    check(device == egl_identity["device"], "EGL_DEVICE_DIFFERS_FROM_QUALIFICATION")
    planner = None
    if args.approved_preflight:
        a, _ = approved_receipts(args.approved_preflight)
        proof = json.loads(a.read_bytes())
        check(
            not os.path.lexists(PRIVATE / "paid.claim")
            and proof["egl_fingerprint"] == egl_identity
            and proof["egl_probe_sha256"] == pair.sha((HERE / "egl_probe.py").read_bytes())
            and proof["egl_plan_sha256"] == pair.sha(EGL_PLAN.read_bytes())
            and proof["preflight_pass"]
            and not proof["live"]
            and proof["requests"] == 0
            and proof["runner_sha256"] == pair.sha(Path(__file__).read_bytes())
            and proof["plan_sha256"] == pair.sha(plan.read_bytes()),
            "PAID_PREFLIGHT_NOT_PROVEN",
        )
        frozen = PRIVATE / PREFLIGHT / "raw"
        check(bool(proof["raw_sha256"]), "PREFLIGHT_ORIGINAL_MISSING")
        for name, digest in proof["raw_sha256"].items():
            path = frozen / name
            check(
                not Path(name).is_absolute()
                and path.relative_to(frozen).as_posix() == name
                and path == path.resolve()
                and not any(p.is_symlink() for p in (path, *path.parents))
                and path.is_file()
                and pair.sha(path.read_bytes()) == digest,
                "PREFLIGHT_ORIGINAL_CHANGED",
            )
        planner = pair.base.load_planner()
    summary = run(raw, planner, egl_identity)
    print(json.dumps({key: summary[key] for key in ("episode_id", "refusal", "live", "physical")}))
    raise SystemExit(0 if not summary["refusal"] and summary["physical"]["success"] else 1)
