"""Compare two repair windows on the same displaced target in native MuJoCo."""

from __future__ import annotations

import argparse
import base64
import hashlib
import importlib.util
import json
import math
import time
from collections import Counter
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import cv2
import numpy as np
from pydantic import ValidationError
from scripts.probe_rgbd_roles import _text_contains_credential

from cloud_edge_robot_arm.cloud.replanning.merge import ReplanMergeValidator
from cloud_edge_robot_arm.cloud.replanning.role_visual_repair import (
    VisualRepairIntent,
    _request_visual_json,
    authorized_window,
    digest,
)
from cloud_edge_robot_arm.cloud.replanning.visual_dependencies import StepDependency
from cloud_edge_robot_arm.cloud.replanning.visual_repair import VisualRepairContext
from cloud_edge_robot_arm.contracts import TaskStep
from cloud_edge_robot_arm.contracts.models import (
    ExecutionCheckpoint,
    LocalReplanningRequest,
    LocalReplanningResponse,
)
from cloud_edge_robot_arm.edge.evidence.conditions import OnlineEvidenceSnapshot
from cloud_edge_robot_arm.edge.runtime.skill_registry import SkillRegistry
from cloud_edge_robot_arm.edge.safety.safety_skill_executor import SafetySkillExecutor
from cloud_edge_robot_arm.repositories.memory import InMemoryRepository
from cloud_edge_robot_arm.research.cost_ledger import CostLedger
from cloud_edge_robot_arm.simulation.config import SimulatorConfig
from cloud_edge_robot_arm.simulation.models import PhysicalFault, PhysicalFaultType
from cloud_edge_robot_arm.simulation.mujoco.episode_evaluator import (
    CompletionCriteria,
    evaluate_evidence,
    sample_physical_observation,
)
from cloud_edge_robot_arm.simulation.mujoco.skill_robot import MuJoCoSkillRobot
from cloud_edge_robot_arm.vision.capture import MuJoCoCaptureSession, save_observation
from cloud_edge_robot_arm.vision.evaluation import write_json
from cloud_edge_robot_arm.vision.execution import research_safety_shield
from cloud_edge_robot_arm.vision.messages import (
    build_visual_messages,
    display_image_size,
    model_to_observation_pixel,
)
from cloud_edge_robot_arm.vision.model_resolver import CURRENT_SOL_MODEL
from cloud_edge_robot_arm.vision.observations import RGBDObservation
from cloud_edge_robot_arm.vision.planner import RGBDModelUnavailable
from cloud_edge_robot_arm.vision.pose_markers import PoseMarkerRegistration, detect_pose_marker

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "round-one-live-cloud-recovery-sol62-ttl10-20261130/run_recovery.py"
SPEC = importlib.util.spec_from_file_location("sealed_sol62_recovery_fixture", PREVIOUS)
assert SPEC is not None and SPEC.loader is not None
base = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(base)
ARMS = ("LOCAL", "FULL_REMAINING")
PICK = {"MOVE_ABOVE", "APPROACH", "GRASP", "LIFT"}
DROP = {"MOVE_TO_REGION", "PLACE", "RELEASE"}
NONREPEATABLE = {"GRASP", "PLACE", "RELEASE"}
RCAP = 60.0


class PairRefusal(RuntimeError):
    """A recorded development admission or action failure."""


def check(value, reason):
    if not value:
        raise PairRefusal(reason)


def require_age(captured, now, maximum, reason):
    check(0.0 <= (now - captured).total_seconds() <= maximum, reason)


@dataclass
class RequestBudget:
    consumed: set[str] = field(default_factory=set)

    def claim(self, arm):
        check(arm in ARMS and arm not in self.consumed, "REQUEST_BUDGET")
        self.consumed.add(arm)


def sha(data):
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class Geometry:
    cube_top: np.ndarray
    region_xy: tuple[float, float]
    red: np.ndarray
    green: np.ndarray
    centers: dict

    def public(self):
        return {
            "cube_top_m": self.cube_top.tolist(),
            "destination_xy_m": self.region_xy,
            "components": self.centers,
        }


def component(observation, mask, minimum, label):
    count, labels, stats, centroids = cv2.connectedComponentsWithStats(mask.astype(np.uint8))
    components = [i for i in range(1, count) if stats[i, cv2.CC_STAT_AREA] >= minimum]
    check(len(components) == 1, "AMBIGUOUS_" + label)
    component_id = components[0]
    pixel = tuple(int(round(value)) for value in centroids[component_id])
    check(labels[pixel[1], pixel[0]] == component_id, "OCCLUDED_" + label)
    point = observation.world_point(pixel)
    return {"pixel": pixel, "world": point.model_dump()}, labels == component_id


def locate(observation, episode):
    check(
        observation.episode_id == episode
        and observation.source == "mujoco_camera"
        and (observation.width, observation.height) == (640, 480)
        and bool(observation.calibration_version),
        "LOCAL_CAPTURE_IDENTITY",
    )
    require_age(observation.captured_at, datetime.now(UTC), 5, "LOCAL_FRAME_NOT_CURRENT")
    RGBDObservation.model_validate(observation.model_dump())
    marker = detect_pose_marker(observation, PoseMarkerRegistration(7, 0.045, base.ASSET_SHA))
    check(marker.status == "OBSERVED", "LOCAL_MARKER_UNAVAILABLE")
    rotation = np.asarray(marker.rotation_marker_to_world).reshape(3, 3)
    cube = np.asarray(marker.marker_center_world_m) - rotation @ np.array([0.1, 0.0, 0.0])
    image = cv2.imdecode(
        np.frombuffer(base64.b64decode(observation.rgb_png_base64), dtype=np.uint8),
        cv2.IMREAD_COLOR,
    )
    hue, saturation, brightness = cv2.split(cv2.cvtColor(image, cv2.COLOR_BGR2HSV))
    colorful = (saturation > 70) & (brightness > 70)
    red, red_mask = component(observation, ((hue <= 10) | (hue >= 170)) & colorful, 150, "RED")
    green, green_mask = component(observation, (hue >= 45) & (hue <= 85) & colorful, 1000, "GREEN")
    red_world, green_world = red["world"], green["world"]
    green_xy = (green_world["x"], green_world["y"])
    check(
        math.dist(cube[:2], (red_world["x"], red_world["y"])) <= 0.005
        and abs(cube[2] - red_world["z"]) <= 0.008
        and abs(red_world["z"] - 0.070) <= 0.008
        and math.dist(green_xy, base.PLACE_XY) <= 0.005
        and abs(green_world["z"]) <= 0.008
        and abs(marker.yaw_world_rad) <= math.radians(5),
        "LOCAL_MARKER_COMPONENT_OR_SUPPORT_MISMATCH",
    )
    return Geometry(cube, green_xy, red_mask, green_mask, {"red": red, "green": green})


def context_and_request(contract, robot, frame, initial, begin, geometry):
    state = robot.get_state()
    failure = "move_above"
    pending = [step.step_id for step in contract.steps]
    checkpoint = ExecutionCheckpoint(
        checkpoint_id=f"{frame.episode_id}-displaced-checkpoint",
        task_id=contract.task_id,
        plan_id=f"{contract.task_id}-plan",
        plan_version=contract.plan_version,
        command_seq=contract.command_seq,
        robot_id="mujoco-reference-arm",
        current_step_id=failure,
        failed_step_id=failure,
        pending_step_ids=pending,
        scene_version=contract.scene_version,
        scene_timestamp=frame.captured_at,
        robot_state=state.model_dump(mode="json"),
        target_state={
            "object": geometry.cube_top.tolist(),
            "invalid_source": initial.observation_id,
        },
    )
    invalid = f"{initial.observation_id}/local-red-geometry"
    dependencies = []
    for step in contract.steps:
        skill = step.skill.value
        depends_on = {"APPROACH": ("move_above",), "GRASP": ("approach",)}.get(skill, ())
        dependencies.append(
            StepDependency(
                step.step_id,
                depends_on,
                (invalid,) if skill == "MOVE_ABOVE" else (),
                f"effect:{step.step_id}" if skill in NONREPEATABLE else None,
                False,
            )
        )
    context = VisualRepairContext(
        contract,
        checkpoint,
        dependencies,
        frozenset({invalid}),
        OnlineEvidenceSnapshot(
            frame,
            state,
            geometry.public(),
            contract.plan_version,
            contract.command_seq,
            digest(checkpoint),
        ),
        {},
    )
    request = LocalReplanningRequest(
        request_id=f"{frame.episode_id}-repair-request",
        trigger_event_id=f"{frame.episode_id}-TARGET_MOTION",
        task_id=contract.task_id,
        plan_id=checkpoint.plan_id,
        robot_id=checkpoint.robot_id,
        current_plan_version=contract.plan_version,
        current_command_seq=contract.command_seq,
        failed_step_id=failure,
        current_scene_version=contract.scene_version,
        current_robot_state=checkpoint.robot_state,
        current_target_state=checkpoint.target_state,
        safe_resume_state={"mode": "measured_hold"},
        requested_at=begin,
        idempotency_key=f"{frame.episode_id}/repair-revision-2",
    )
    return context, request


def binding_for(frame, context, request, window):
    bound = {
        "scope": "g4-paired-development",
        "request": request.model_dump(mode="json"),
        "checkpoint_sha256": digest(context.checkpoint),
        "active_contract_sha256": digest(context.active_contract),
        "frame": frame.evidence(),
        "window": asdict(window),
        "intent_schema_sha256": digest(VisualRepairIntent.model_json_schema()),
    }
    return bound, digest(bound)


def local_merge(
    intent, binding, request, context, window, frame, current, before, after, size, coord
):
    now = datetime.now(UTC)
    require_age(frame.captured_at, now, 10, "CLOUD_REPAIR_EXPIRED")
    require_age(current.captured_at, now, 5, "LOCAL_FRAME_NOT_CURRENT")
    check(
        context.active_contract.task_id == frame.episode_id == current.episode_id
        and current.observation_id != frame.observation_id
        and current.calibration_version == frame.calibration_version
        and current.intrinsics == frame.intrinsics
        and current.camera_to_world == frame.camera_to_world
        and current.captured_at >= frame.captured_at
        and math.dist(before.cube_top, after.cube_top) <= 0.005
        and intent.binding_hash == binding,
        "REPAIR_OR_LOCAL_REVIEW_BINDING_CHANGED",
    )
    expected = window.replace_step_ids
    by_id = {step.step_id: step for step in context.active_contract.steps}
    received = {item.step_id: item for item in intent.replacements}
    check(
        len(intent.replacements) == len(received) == len(expected)
        and received.keys() == set(expected),
        "AUTHORIZED_WINDOW_CHANGED",
    )
    replacements = {}
    for identity in expected:
        proposal = received[identity]
        original = by_id[identity]
        skill = original.skill.value
        check(proposal.skill == original.skill, "AUTHORIZED_SKILL_CHANGED")
        color = "red" if skill in PICK else "green"
        mask = after.red if color == "red" else after.green
        pixel = proposal.target_pixel if color == "red" else proposal.destination_pixel
        spare = proposal.destination_pixel if color == "red" else proposal.target_pixel
        check(pixel is not None and spare is None, "REPAIR_PIXEL_MISSING_OR_UNEXPECTED")
        try:
            u, v = model_to_observation_pixel(
                pixel, frame, image_size=size, coordinate_system=coord
            )
            before_pixel, actual = frame.world_point((u, v)), current.world_point((u, v))
        except ValueError as error:
            raise PairRefusal("REPAIR_PIXEL_UNUSABLE") from error
        source_mask = before.red if color == "red" else before.green
        check(
            bool(mask[v, u])
            and bool(source_mask[v, u])
            and math.dist(
                (before_pixel.x, before_pixel.y, before_pixel.z), (actual.x, actual.y, actual.z)
            )
            <= 0.005,
            f"REPAIR_PIXEL_NOT_IN_LOCAL_{color.upper()}",
        )
        parameters = dict(original.parameters)
        if skill in {"MOVE_ABOVE", "APPROACH"}:
            pose = parameters["target_pose"].copy()
            pose.update(x=float(after.cube_top[0]), y=float(after.cube_top[1]))
            parameters["target_pose"] = pose
        replacements[identity] = TaskStep.model_validate(
            original.model_dump() | {"parameters": parameters}
        )
    completed = set(context.checkpoint.completed_step_ids)
    check(not completed.intersection(replacements), "REPEATED_COMPLETED_STEP")
    pending = [
        replacements.get(step.step_id, step)
        for step in context.active_contract.steps
        if step.step_id not in completed
    ]
    response = LocalReplanningResponse(
        request_id=request.request_id,
        new_steps=pending,
        created_at=now,
        new_plan_version=request.current_plan_version + 1,
        new_command_seq=request.current_command_seq + 1,
        planner_name=CURRENT_SOL_MODEL,
        prompt_version="g4-paired-development-v1",
    )
    validator = ReplanMergeValidator()
    valid, errors = validator.validate_candidate(
        request=request,
        response=response,
        active_contract=context.active_contract,
        checkpoint=context.checkpoint,
    )
    check(valid, "MERGE_REJECTED:" + ", ".join(errors))
    merged = validator.merge_steps(
        scope=request.requested_replan_scope,
        active_steps=context.active_contract.steps,
        replacement_steps=pending,
        failed_step_id=request.failed_step_id,
        completed_step_ids=list(context.checkpoint.completed_step_ids),
    )
    check([step.step_id for step in merged] == list(by_id), "MERGED_STEP_ORDER_CHANGED")
    return context.active_contract.model_copy(
        update={
            "steps": merged,
            "plan_version": response.new_plan_version,
            "command_seq": response.new_command_seq,
            "issued_at": now,
        }
    )


def messages_for(frame, bound, binding, contract, window, size, coord):
    schema = VisualRepairIntent.model_json_schema()
    steps = {step.step_id: step.skill.value for step in contract.steps}
    prompt_data = {
        "binding_hash": binding,
        "source_frame_sha256": bound["frame"]["checksum_sha256"],
        "authorized_steps": [
            {"step_id": key, "skill": steps[key]} for key in window.replace_step_ids
        ],
        "failure": "TARGET_MOTION made the previous geometry of the red cube invalid",
        "object": "red cube",
        "destination": "flat green square",
    }
    messages = build_visual_messages(
        "Return repair intents only.\n" + json.dumps(prompt_data, sort_keys=True),
        frame,
        image_size=size,
        coordinate_system=coord,
        decision_schema=schema,
    )
    coordinate_prose = (
        "Use [u,v] integer pixels in the transmitted image, with origin at its top left."
        if coord == "pixel"
        else "Use [u,v] integers normalized from 0 to 1000, top left origin."
    )
    messages[0]["content"] = (
        "Use the aligned RGB and depth images. Copy binding_hash exactly. Return one result per "
        "authorized_steps entry in the schema and keep step_id and skill. "
        "For MOVE_ABOVE, APPROACH, GRASP, LIFT choose a pixel near the top center of the visible "
        "red cube and set destination_pixel to null. For MOVE_TO_REGION, PLACE, RELEASE choose an "
        "interior pixel of the flat green destination square. Set target_pixel to null. Avoid the "
        "fiducial or background. If unavailable use a null pixel. Return only JSON. "
        + coordinate_prose
        + " Schema: "
        + json.dumps(schema, sort_keys=True)
    )
    return messages


def parse_intent(response):
    try:
        return VisualRepairIntent.model_validate_json(
            response["choices"][0]["message"]["content"], strict=True
        )
    except (KeyError, IndexError, TypeError, ValidationError) as error:
        raise PairRefusal("INVALID_REPAIR_INTENT") from error


def request_real(planner, frame, bound, binding, contract, window, directory, arm, budget, ledger):
    budget.claim(arm)
    planner.cost_ledger = ledger
    planner.model_role = "REPLANNER"
    snapshot = planner.model_snapshot
    check(snapshot is not None, "MODEL_PROFILE_SNAPSHOT_MISSING")
    size, coord = snapshot.image_size, snapshot.coordinate_system
    wire = {}

    def observe(phase, path, body):
        check(phase not in wire and path == "/v1/chat/completions", "WIRE_DUPLICATE_OR_FOREIGN")
        data = json.loads(body)
        text = body.decode("utf-8", errors="strict")
        check(
            not _text_contains_credential(text, planner._api_key)
            and not ("authorization" in text.lower() and "bearer " in text.lower()),
            "WIRE_NOT_SAFE_TO_SAVE",
        )
        if phase == "REQUEST":
            parts = [
                part
                for message in data["messages"]
                if isinstance(message["content"], list)
                for part in message["content"]
                if part["type"] == "image_url"
            ]
            check(len(parts) == 2 and data["model"] == CURRENT_SOL_MODEL, "WIRE_INPUT_MISMATCH")
        else:
            identified = data.get("model") == CURRENT_SOL_MODEL or str(
                data.get("model")
            ).startswith(CURRENT_SOL_MODEL + "-")
            check(bool(data.get("error")) or identified, "WIRE_OUTPUT_MODEL_MISMATCH")
        wire[phase] = {
            "sha256": sha(body),
            "bytes": len(body),
            "model": data.get("model"),
            "usage": data.get("usage"),
        }
        (directory / f"cloud-{phase.lower()}.body").write_bytes(body)
        write_json(directory / "wire.json", wire)

    planner.raw_transport_observer = observe
    messages = messages_for(frame, bound, binding, contract, window, size, coord)
    try:
        response = _request_visual_json(planner, messages, VisualRepairIntent.model_json_schema())
    except (RGBDModelUnavailable, OSError) as error:
        raise PairRefusal(f"CLOUD_REPAIR_TRANSPORT:{type(error).__name__}") from error
    check(
        len(ledger.requests()) == 1 and set(wire) == {"REQUEST", "RESPONSE"},
        "WIRE_RECEIPT_INCOMPLETE",
    )
    return parse_intent(response), size, coord


def fixture_intent(window, contract, binding, frame, geometry, size):
    width, height = display_image_size(frame, image_size=size)
    steps = {step.step_id: step.skill.value for step in contract.steps}
    replacement = []
    for identity in window.replace_step_ids:
        skill = steps[identity]
        color = "red" if skill in PICK else "green"
        u, v = geometry.centers[color]["pixel"]
        pixel = [u * width // frame.width, v * height // frame.height]
        replacement.append(
            {
                "step_id": identity,
                "skill": skill,
                "target_pixel": pixel if color == "red" else None,
                "destination_pixel": pixel if color == "green" else None,
            }
        )
    return VisualRepairIntent.model_validate_json(
        json.dumps(
            {
                "schema_version": "role.visual-repair-intent.v1",
                "binding_hash": binding,
                "replacements": replacement,
            }
        ),
        strict=True,
    )


def record_actions(executor, contract, robot, backend, events, clock_check):
    completed = set()
    for planned in contract.steps:
        clock_check()
        skill = planned.skill.value
        state = robot.get_state()
        if skill in {"LIFT", "MOVE_TO_REGION", "PLACE", "RELEASE"}:
            check(state.holding_object_id == "object", skill + "_HOLD_MISSING")
        else:
            check(state.gripper_open, skill + "_GRIPPER_NOT_OPEN")
        if skill == "RELEASE":
            check(
                math.dist((state.tcp_pose.x, state.tcp_pose.y), base.PLACE_XY) <= 0.010
                and abs(state.tcp_pose.z - 0.045) <= 0.010,
                "RELEASE_OUTSIDE_VERIFIED_DESTINATION",
            )
        check(planned.step_id not in completed, "DUPLICATE_DISPATCH")
        step = base.make_step(skill, robot) if skill == "LIFT" else planned
        command_contract = contract.model_copy(
            update={
                "steps": [step if row.step_id == step.step_id else row for row in contract.steps]
            }
        )
        executor.start_step()
        result = executor.execute_attempt(contract=command_contract, step=step, attempt=1)
        events(
            "SKILL",
            step_id=step.step_id,
            skill=skill,
            success=result.success,
            action=result.action_result.model_dump(mode="json") if result.action_result else None,
            error=result.error_code,
            post_safety=result.post_safety_decision,
        )
        check(result.success, f"{skill}:{result.error_code}")
        completed.add(step.step_id)
        if skill == "LIFT":
            backend.step(steps=120)


def arm_run(arm, directory, *, live, budget, planner=None):
    directory.mkdir(mode=0o700)
    ledger = CostLedger()
    criteria = CompletionCriteria(object_id="object", target_region_id="target_region")
    config = SimulatorConfig(
        model_path=str(base.ASSET), camera_width=640, camera_height=480, seed=31
    )
    camera_counts = {"explicit_rgbd_frames": 0, "skipped_cached_refreshes": 0}
    physical, wall, move_speeds, events = [], [], [], []
    evaluation_start = start_clock = None
    enforce_deadline = False
    refusal, initial, window = None, None, None
    preflight_gate_checks = {}
    with MuJoCoCaptureSession(config) as capture:
        backend = capture._backend
        robot = MuJoCoSkillRobot(backend)
        repository = InMemoryRepository()
        provider = base.SceneAndTelemetry(capture, backend)
        provider.drop_first_scene = False
        shield = research_safety_shield()
        executor = SafetySkillExecutor(
            robot=robot,
            registry=SkillRegistry.default(),
            shield=shield,
            context_builder=shield.context_builder,
            scene_provider=provider,
            telemetry_provider=provider,
            repository=repository,
        )

        def require_budget():
            check(
                start_clock is None or time.monotonic() - start_clock < RCAP,
                "RECOVERY_DEADLINE_60S",
            )

        def event(stage, **details):
            events.append(
                {
                    "stage": stage,
                    "step": backend.total_physics_steps,
                    "time_s": backend.get_sim_time(),
                    "wall_since_fault_s": None
                    if start_clock is None
                    else time.monotonic() - start_clock,
                    **details,
                }
            )
            write_json(directory / "events.json", events)

        def track(sample):
            physical.append(sample_physical_observation(sample, criteria))
            wall.append(None if start_clock is None else time.monotonic() - start_clock)
            move_speeds.append(max(map(abs, sample.joint_velocities_rad_s)))
            if enforce_deadline:
                require_budget()

        with (
            base.explicit_rgbd_at_boundaries(capture, robot, camera_counts),
            backend.observe_physics_steps(track),
        ):
            track(backend.current_physics_observation())
            try:
                backend.step(steps=120)
                initial = capture.capture()
                save_observation(initial, directory / "initial")
                original = locate(initial, initial.episode_id)
                check(
                    math.dist(original.cube_top[:2], base.PICK_XY) <= 0.005,
                    "ORIGINAL_LOCATION_MISMATCH",
                )
                contract = base.make_contract(initial.episode_id, robot)
                executor.start_task()
                backend.hold_current_joints()
                t0 = datetime.now(UTC)
                start_clock = time.monotonic()
                enforce_deadline = True
                evaluation_start = backend.total_physics_steps
                backend.inject_fault(
                    PhysicalFault(
                        PhysicalFaultType.TARGET_MOTION,
                        {"speed_m_s": 0.02, "duration_s": 1.0, "direction_y": 1.0},
                    )
                )
                event("FAULT_STARTED")
                for _ in range(30):
                    backend.step(steps=12)
                    done = [
                        item
                        for item in backend.fault_records
                        if item["event"] == "TARGET_MOTION_FINISHED"
                    ]
                    if done and all(speed <= 0.02 for speed in move_speeds[-25:]):
                        break
                else:
                    raise PairRefusal("FAULT_OR_VERIFIED_HOLD_INCOMPLETE")
                event("FAULT_FINISHED_AND_HELD", fault_records=backend.fault_records)
                frame = capture.capture()
                save_observation(frame, directory / "request")
                displaced = locate(frame, initial.episode_id)
                check(
                    displaced.cube_top[1] - original.cube_top[1] >= 0.005,
                    "VISUAL_DISPLACEMENT_BELOW_5MM",
                )
                context, request = context_and_request(
                    contract, robot, frame, initial, t0, displaced
                )
                window = authorized_window(context, arm == "FULL_REMAINING")
                expected = tuple(step.step_id for step in contract.steps)
                local_ids = ("move_above", "approach", "grasp")
                check(
                    window.replace_step_ids == (expected if arm == "FULL_REMAINING" else local_ids),
                    "PAIR_WINDOWS_DID_NOT_DIFFER",
                )
                bound, binding = binding_for(frame, context, request, window)
                write_json(directory / "binding.json", {"bound": bound, "digest": binding})
                event("REPAIR_WINDOW", window=asdict(window), geometry=displaced.public())
                if live:
                    intent, size, coord = request_real(
                        planner,
                        frame,
                        bound,
                        binding,
                        contract,
                        window,
                        directory,
                        arm,
                        budget,
                        ledger,
                    )
                else:
                    size, coord = (320, 240), "pixel"
                    intent = fixture_intent(window, contract, binding, frame, displaced, size)
                require_budget()
                state = robot.get_state()
                check(
                    not state.estop_engaged
                    and not state.collision_detected
                    and state.gripper_open
                    and state.holding_object_id is None,
                    "ROBOT_HOLD_CHANGED_BEFORE_REVIEW",
                )
                current = capture.capture()
                save_observation(current, directory / "local-review")
                independent = locate(current, frame.episode_id)
                merged = local_merge(
                    intent,
                    binding,
                    request,
                    context,
                    window,
                    frame,
                    current,
                    displaced,
                    independent,
                    size,
                    coord,
                )
                if not live:
                    controls = {
                        "wrong_binding": intent.model_copy(update={"binding_hash": "a" * 64})
                    }
                    wrong = intent.replacements[0].model_copy(update={"target_pixel": (0, 0)})
                    controls["wrong_pixel"] = intent.model_copy(
                        update={"replacements": [wrong, *intent.replacements[1:]]}
                    )
                    for name, value in controls.items():
                        try:
                            local_merge(
                                value,
                                binding,
                                request,
                                context,
                                window,
                                frame,
                                current,
                                displaced,
                                independent,
                                size,
                                coord,
                            )
                        except PairRefusal as failure:
                            preflight_gate_checks[name] = str(failure)
                        else:
                            raise PairRefusal("UNEXPECTED_PREFLIGHT_ACCEPTANCE")
                    completed_grasp = context.checkpoint.model_copy(
                        update={"completed_step_ids": ["grasp"]}
                    )
                    replay_request = request.model_copy(update={"completed_step_ids": ["grasp"]})
                    grasp = next(step for step in contract.steps if step.step_id == "grasp")
                    replay = LocalReplanningResponse(
                        request_id=request.request_id,
                        new_steps=[grasp],
                        new_plan_version=2,
                        new_command_seq=2,
                    )
                    valid, errors = ReplanMergeValidator().validate_candidate(
                        request=replay_request,
                        response=replay,
                        active_contract=contract,
                        checkpoint=completed_grasp,
                    )
                    check(
                        not valid
                        and "completed step grasp cannot appear in replacement steps" in errors,
                        "MERGE_ALLOWED_COMPLETED_GRASP",
                    )
                    preflight_gate_checks["repeated_grasp"] = "COMPLETED_GRASP_REJECTED"
                write_json(
                    directory / "candidate.json",
                    {
                        "intent": intent.model_dump(mode="json"),
                        "contract": merged.model_dump(mode="json"),
                        "view_size": size,
                        "coordinate_system": coord,
                        "local_geometry": independent.public(),
                    },
                )
                event(
                    "LOCAL_REVIEW",
                    reply_age_s=(datetime.now(UTC) - frame.captured_at).total_seconds(),
                    local_age_s=(datetime.now(UTC) - current.captured_at).total_seconds(),
                )
                if live:
                    require_age(frame.captured_at, datetime.now(UTC), 10, "CLOUD_REPAIR_EXPIRED")
                    require_age(
                        current.captured_at, datetime.now(UTC), 5, "LOCAL_FRAME_NOT_CURRENT"
                    )
                    record_actions(executor, merged, robot, backend, event, require_budget)
            except PairRefusal as failure:
                refusal = str(failure)
                event("REFUSED", reason=refusal)
            finally:
                enforce_deadline = False
                backend.hold_current_joints()
                backend.step(steps=math.ceil(1.2 / config.physics_dt_s))
            terminal = capture.capture()
            save_observation(terminal, directory / "final")
        write_json(directory / "physics.json", [asdict(row) for row in physical])
        write_json(
            directory / "clocks.json", {"wall_s": wall, "peak_joint_speed_rad_s": move_speeds}
        )
        write_json(directory / "commands.json", backend.command_records)
        write_json(directory / "faults.json", backend.fault_records)
        if initial is not None:
            write_json(
                directory / "shield.json",
                [asdict(row) for row in repository.list_audit_events(initial.episode_id)],
            )
        outcome = evaluate_evidence(physical, criteria, evaluation_start_step=evaluation_start)
        requests = [item.model_dump(mode="json") for item in ledger.requests()]
        action_counts = Counter(
            row["skill"] for row in events if row["stage"] == "SKILL" and row["action"] is not None
        )
        summary = {
            "arm": arm,
            "episode_id": physical[0].episode_id,
            "seed": config.seed,
            "physical": asdict(outcome),
            "final_center_xyz_m": physical[-1].object_position_m,
            "refused": refusal,
            "window": None if window is None else asdict(window),
            "camera_counts": camera_counts,
            "requests": requests,
            "actual_skill_counts": dict(action_counts),
            "fault_start_step": evaluation_start,
            "preflight_gate_checks": preflight_gate_checks,
            "live": live,
            "formal_g4": False,
        }
        write_json(directory / "result.json", summary)
        return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--raw", required=True, type=Path)
    parser.add_argument("--approved-preflight", type=Path)
    args = parser.parse_args()
    plan = json.loads(args.plan.read_bytes())
    for pin in plan["inputs"]:
        name = pin["path"]
        check(sha(Path(name).read_bytes()) == pin["sha256"], f"PINNED_INPUT_CHANGED:{name}")
    live = args.approved_preflight is not None
    if live:
        proof = json.loads(args.approved_preflight.read_bytes())
        check(
            proof["passed"]
            and not proof["live"]
            and proof["plan_sha256"] == sha(args.plan.read_bytes())
            and proof["runner_sha256"] == sha(Path(__file__).read_bytes()),
            "PAYMENT_PREFLIGHT_NOT_PROVED",
        )
    args.raw.mkdir(mode=0o700)
    planner, budget = (base.load_planner() if live else None), RequestBudget()
    arms = {}
    for arm in ARMS:
        result = arm_run(arm, args.raw / arm, live=live, budget=budget, planner=planner)
        arms[arm] = {
            "episode_id": result["episode_id"],
            "local_refusal": result["refused"],
            "window": result["window"],
            "cloud_requests": len(result["requests"]),
            "physical_status": result["physical"]["status"],
            "preflight_gate_checks": result["preflight_gate_checks"],
        }
        print(arm, arms[arm], flush=True)
    passed = all(
        row["physical_status"] != "INCOMPLETE"
        and row["window"] is not None
        and row["cloud_requests"] == int(live)
        and (live or (row["local_refusal"] is None and len(row["preflight_gate_checks"]) == 3))
        for row in arms.values()
    )
    write_json(
        args.raw / "pair.json",
        {
            "passed": passed,
            "live": live,
            "plan_sha256": sha(args.plan.read_bytes()),
            "runner_sha256": sha(Path(__file__).read_bytes()),
            "arms": arms,
            "formal_count": 0,
        },
    )
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
