"""One development MuJoCo episode with cloud supervision and independent scoring."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import math
import os
import time
from contextlib import ExitStack, contextmanager
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np
from pydantic import ValidationError
from scripts.probe_rgbd_roles import _text_contains_credential

from cloud_edge_robot_arm.contracts import Pose, TaskContract, TaskStep
from cloud_edge_robot_arm.edge.runtime.skill_registry import SkillRegistry
from cloud_edge_robot_arm.edge.safety.providers import SceneSnapshot, TelemetrySample
from cloud_edge_robot_arm.edge.safety.safety_skill_executor import SafetySkillExecutor
from cloud_edge_robot_arm.model_control.secret_store import create_secret_store
from cloud_edge_robot_arm.model_control.service import ModelControlService
from cloud_edge_robot_arm.model_control.sqlite_repository import SQLiteModelProfileRepository
from cloud_edge_robot_arm.repositories.memory import InMemoryRepository
from cloud_edge_robot_arm.research.cost_ledger import CostLedger
from cloud_edge_robot_arm.simulation.config import SimulatorConfig
from cloud_edge_robot_arm.simulation.mujoco.episode_evaluator import (
    CompletionCriteria,
    evaluate_episode,
    sample_physical_observation,
)
from cloud_edge_robot_arm.simulation.mujoco.skill_robot import MuJoCoSkillRobot
from cloud_edge_robot_arm.vision.capture import MuJoCoCaptureSession, save_observation
from cloud_edge_robot_arm.vision.evaluation import write_json
from cloud_edge_robot_arm.vision.execution import research_safety_shield
from cloud_edge_robot_arm.vision.model_resolver import CURRENT_SOL_MODEL
from cloud_edge_robot_arm.vision.observations import RGBDObservation
from cloud_edge_robot_arm.vision.pose_markers import PoseMarkerRegistration, detect_pose_marker
from cloud_edge_robot_arm.vision.supervision import (
    SupervisionContext,
    SupervisionDecision,
    decide_supervision,
)

ASSET = Path("assets/robots/franka_panda/scene_pose_marker_outboard_v3.xml")
ASSET_SHA = "ddc34b13d8df403f3fdeeab94be75ca988541f2eac0a3e534704f68200c39a23"
INSTRUCTION = "pick the red cube and place it in the green target region"
PROFILE_ID = "profile-4f24f5330ad644ad"
STOP_SPEED = 0.02
STOP_TIME = 0.1
MAX_CLOUD_AGE = 10.0
MAX_LOCAL_FRAME_AGE = 5.0
FIXTURE_XY_TOLERANCE_M = 0.005
PICK_XY = (0.45, 0.0)
PLACE_XY = (0.20, 0.25)
SKILLS = ("MOVE_ABOVE", "APPROACH", "GRASP", "LIFT", "MOVE_TO_REGION", "PLACE", "RELEASE")


class Refusal(RuntimeError):
    pass


class SceneAndTelemetry:
    def __init__(self, capture, backend):
        self.capture = capture
        self.backend = backend
        self.drop_first_scene = True

    def latest(self):
        velocities = list(self.backend.get_joint_state().velocities)
        return TelemetrySample(datetime.now(UTC), 0, velocities)

    def snapshot(self):
        if self.drop_first_scene:
            self.drop_first_scene = False
            return None
        return SceneSnapshot(1, self.capture.capture().captured_at)


def validate_fixture_rgbd(obs: RGBDObservation, episode_id: str) -> dict:
    if (
        obs.episode_id != episode_id
        or obs.source != "mujoco_camera"
        or not 0 <= (datetime.now(UTC) - obs.captured_at).total_seconds() <= MAX_LOCAL_FRAME_AGE
    ):
        raise Refusal("LOCAL_FRAME_NOT_CURRENT")
    estimate = detect_pose_marker(obs, PoseMarkerRegistration(7, 0.045, ASSET_SHA))
    if estimate.status != "OBSERVED":
        raise Refusal(estimate.reason)
    rotation = np.asarray(estimate.rotation_marker_to_world).reshape(3, 3)
    cube_top = np.asarray(estimate.marker_center_world_m) - rotation @ np.array([0.1, 0.0, 0.0])
    image = cv2.imdecode(
        np.frombuffer(base64.b64decode(obs.rgb_png_base64), dtype=np.uint8),
        cv2.IMREAD_COLOR,
    )
    hue, sat, val = cv2.split(cv2.cvtColor(image, cv2.COLOR_BGR2HSV))
    red = ((hue <= 10) | (hue >= 170)) & (sat > 70) & (val > 70)
    green = (hue >= 45) & (hue <= 85) & (sat > 70) & (val > 70)
    geometry = {}
    for color, mask, expected, min_area in (
        ("red", red, PICK_XY, 150),
        ("green", green, PLACE_XY, 1000),
    ):
        count, labels, stats, centers = cv2.connectedComponentsWithStats(mask.astype(np.uint8))
        components = [i for i in range(1, count) if stats[i, cv2.CC_STAT_AREA] >= min_area]
        if len(components) != 1:
            raise Refusal(f"LOCAL_{color.upper()}_COMPONENT_AMBIGUOUS")
        component = components[0]
        pixel = tuple(int(round(v)) for v in centers[component])
        if labels[pixel[1], pixel[0]] != component:
            raise Refusal(f"LOCAL_{color.upper()}_CENTER_OCCLUDED")
        point = obs.world_point(pixel)
        delta = math.dist((point.x, point.y), expected)
        if delta > FIXTURE_XY_TOLERANCE_M:
            raise Refusal(f"LOCAL_{color.upper()}_OUTSIDE_FIXTURE_TOLERANCE")
        geometry[color] = {"pixel": pixel, "world_m": point.model_dump(), "fixture_error_m": delta}
    if (
        math.dist(cube_top[:2], PICK_XY) > FIXTURE_XY_TOLERANCE_M
        or abs(cube_top[2] - geometry["red"]["world_m"]["z"]) > 0.008
        or abs(geometry["red"]["world_m"]["z"] - 0.07) > 0.008
        or abs(geometry["green"]["world_m"]["z"]) > 0.008
        or abs(estimate.yaw_world_rad) > math.radians(5)
    ):
        raise Refusal("LOCAL_MARKER_OR_SUPPORT_GEOMETRY_MISMATCH")
    return {"marker": asdict(estimate), "corrected_cube_top_m": cube_top.tolist(), **geometry}


def make_step(skill: str, robot: MuJoCoSkillRobot) -> TaskStep:
    timeout_ms = 1000 if skill in ("GRASP", "RELEASE") else 10000
    pose = {
        "MOVE_ABOVE": (*PICK_XY, 0.16),
        "APPROACH": (*PICK_XY, 0.045),
        "MOVE_TO_REGION": (*PLACE_XY, 0.16),
        "PLACE": (*PLACE_XY, 0.045),
    }.get(skill)
    parameters = {}
    if skill in ("MOVE_ABOVE", "APPROACH", "GRASP"):
        parameters["object_id"] = "object"
    if skill in ("MOVE_TO_REGION", "PLACE"):
        parameters["region_id"] = "target_region"
    if skill == "LIFT":
        current = robot.get_state().tcp_pose
        pose = (current.x, current.y, current.z + 0.10)
        parameters["height_m"] = 0.10
    if pose:
        parameters.update(
            target_pose=Pose(x=pose[0], y=pose[1], z=pose[2]).model_dump(),
            tcp_velocity=0.15,
            acceleration=0.5,
        )
    return TaskStep(
        step_id=skill.lower(),
        skill=skill,
        parameters=parameters,
        expected_duration_ms=1000,
        timeout_ms=timeout_ms,
        retry_limit=0,
    )


def make_contract(episode_id: str, robot: MuJoCoSkillRobot) -> TaskContract:
    now = datetime.now(UTC)
    return TaskContract(
        task_id=episode_id,
        plan_version=1,
        command_seq=1,
        timestamp=now,
        issued_at=now,
        valid_until=now + timedelta(seconds=120),
        control_mode="EVENT_TRIGGERED_EDGE_AUTONOMY",
        scene_version=1,
        expected_scene_version=1,
        user_instruction=INSTRUCTION,
        task_target={
            "object_id": "object",
            "object_class": "cube",
            "target_region_id": "target_region",
        },
        steps=[make_step(skill, robot) for skill in SKILLS],
        safety_constraints={
            "max_joint_velocity": 1.5,
            "max_tcp_velocity": 0.15,
            "minimum_safe_height": 0.08,
            "workspace_id": "mujoco-t7",
            "collision_check_required": True,
        },
        failure_policy={
            "local_retry_limit": 0,
            "on_timeout": "pause",
            "on_safety_rejection": "stop",
            "on_network_loss": "pause",
        },
        completion_criteria=["object_inside_target_region", "gripper_released"],
    )


def context_for(obs, robot) -> SupervisionContext:
    state = robot.get_state().model_dump(mode="json")
    return SupervisionContext(
        episode_id=obs.episode_id,
        observation_id=obs.observation_id,
        captured_at=obs.captured_at,
        plan_version=1,
        state_version=2,
        next_step_id="move_above",
        next_skill="MOVE_ABOVE",
        task_instruction=(
            f"{INSTRUCTION}. The initial MOVE_ABOVE was withheld when the local scene input "
            "was missing. The arm is now in a measured position hold, and this is a new top "
            "RGB-D capture. Advise whether MOVE_ABOVE is still appropriate if the local operator "
            "independently rechecks this fixture and the safety rules before dispatch."
        ),
        proprioception={
            key: state[key]
            for key in (
                "gripper_open",
                "holding_object_id",
                "tcp_pose",
                "collision_detected",
                "estop_engaged",
            )
        },
    )


def load_planner():
    path = Path("data/model_control.db").resolve()
    service = ModelControlService(
        repository=SQLiteModelProfileRepository(path),
        secret_store=create_secret_store(path),
    )
    if service.repository.get_active_profile_id() != PROFILE_ID:
        raise Refusal("ACTIVE_PROFILE_ID_CHANGED")
    profile = service.get_profile(PROFILE_ID)
    if (
        profile.model_name != CURRENT_SOL_MODEL
        or not profile.enabled
        or not profile.secret_present
        or profile.base_url != "https://api.openai.com"
        or profile.chat_completions_path != "/v1/chat/completions"
    ):
        raise Refusal("ACTIVE_CLOUD_PROFILE_MISMATCH")
    planner = service.visual_planner()
    if not planner.allow_paid or dict(planner.model_snapshot.generation_parameters) != {
        "reasoning_effort": "low",
        "max_completion_tokens": 4096,
    }:
        raise Refusal("SINGLE_CLOUD_REQUEST_NOT_ADMITTED")
    return planner


@contextmanager
def explicit_rgbd_at_boundaries(capture, robot, counts):
    """Suppress redundant camera cache updates on this development backend instance."""
    backend = capture._backend
    original_capture = capture.capture

    def capture_rgbd():
        frame = original_capture()
        counts["explicit_rgbd_frames"] += 1
        return frame

    def suppress_cache_refresh():
        counts["skipped_cached_refreshes"] += 1

    def reject_cached_read(*_args, **_kwargs):
        raise Refusal("CACHED_SENSOR_READ_OUTSIDE_EXPLICIT_CAPTURES")

    with (
        patch.object(backend, "_update_sensor_frame", suppress_cache_refresh),
        patch.object(backend, "get_sensor_frame", reject_cached_read),
        patch.object(robot, "observe", reject_cached_read),
        patch.object(capture, "capture", capture_rgbd),
    ):
        yield


def run(output: Path, raw: Path, *, offline_case: str | None, boundary_capture: bool) -> int:
    output.mkdir(parents=True, exist_ok=False)
    raw.mkdir(parents=True, mode=0o700, exist_ok=False)
    events = []
    ledger = CostLedger()
    planner, reply, route = None, None, None
    wire = {}
    if offline_case is None:
        planner = load_planner()
        planner.cost_ledger = ledger
        planner.model_role = "SUPERVISOR"

        def observer(phase, path, body):
            if phase in wire or path != "/v1/chat/completions":
                raise Refusal("CLOUD_WIRE_DUPLICATE_OR_UNEXPECTED")
            decoded = json.loads(body)
            digest = {"sha256": hashlib.sha256(body).hexdigest(), "bytes": len(body)}
            if phase == "REQUEST":
                parts = [
                    part
                    for msg in decoded["messages"]
                    if isinstance(msg["content"], list)
                    for part in msg["content"]
                    if part.get("type") == "image_url"
                ]
                digest.update(model=decoded["model"], image_count=len(parts))
                if decoded["model"] != CURRENT_SOL_MODEL or len(parts) != 2:
                    raise Refusal("CLOUD_INPUT_IDENTITY_MISMATCH")
            else:
                digest.update(
                    model=decoded.get("model"),
                    id=decoded.get("id"),
                    usage=decoded.get("usage"),
                    error=bool(decoded.get("error")),
                )
            private_text = body.decode("utf-8", errors="replace")
            if not _text_contains_credential(private_text, planner._api_key) and not (
                "authorization" in private_text.lower() and "bearer " in private_text.lower()
            ):
                (raw / f"cloud-{phase.lower()}.body").write_bytes(body)
                digest["raw_saved_private"] = True
            else:
                digest["raw_saved_private"] = False
            wire[phase] = digest
            write_json(output / "wire.json", wire)
            if (
                phase == "RESPONSE"
                and not digest["error"]
                and (
                    not isinstance(digest["model"], str)
                    or not (
                        digest["model"] == CURRENT_SOL_MODEL
                        or digest["model"].startswith(CURRENT_SOL_MODEL + "-")
                    )
                )
            ):
                raise Refusal("CLOUD_OUTPUT_MODEL_MISMATCH")

        planner.raw_transport_observer = observer

    if hashlib.sha256(ASSET.read_bytes()).hexdigest() != ASSET_SHA:
        raise Refusal("MARKED_ASSET_CHANGED")
    criteria = CompletionCriteria(object_id="object", target_region_id="target_region")
    config = SimulatorConfig(
        model_path=str(ASSET),
        camera_width=640,
        camera_height=480,
        seed=31,
    )
    fault_verified = stopped = local_checked = local_pass = dispatched = False
    received = False
    reply_age = None
    stop_rows, physical = [], []
    refusal = None
    camera_counts = {"explicit_rgbd_frames": 0, "skipped_cached_refreshes": 0}
    with MuJoCoCaptureSession(config) as capture, ExitStack() as cleanup:
        backend = capture._backend
        robot = MuJoCoSkillRobot(backend)
        if boundary_capture:
            cleanup.enter_context(explicit_rgbd_at_boundaries(capture, robot, camera_counts))
        repo = InMemoryRepository()
        shield = research_safety_shield()
        provider = SceneAndTelemetry(capture, backend)
        executor = SafetySkillExecutor(
            robot=robot,
            registry=SkillRegistry.default(),
            shield=shield,
            context_builder=shield.context_builder,
            scene_provider=provider,
            telemetry_provider=provider,
            repository=repo,
        )
        initial = capture.capture()
        save_observation(initial, raw / "initial")
        contract = make_contract(initial.episode_id, robot)
        start_step = backend.total_physics_steps
        physical.append(
            sample_physical_observation(backend.current_physics_observation(), criteria)
        )

        def sample(snapshot):
            physical.append(sample_physical_observation(snapshot, criteria))
            if not stopped:
                stop_rows.append(
                    [snapshot.sim_time_s, max(map(abs, snapshot.joint_velocities_rad_s))]
                )

        def record(stage, **details):
            events.append(
                {
                    "stage": stage,
                    "episode_id": initial.episode_id,
                    "utc": datetime.now(UTC).isoformat(),
                    "physics_step": backend.total_physics_steps,
                    **details,
                }
            )
            write_json(output / "events.json", events)
            print(stage, flush=True)

        with backend.observe_physics_steps(sample):
            try:
                executor.start_task()
                executor.start_step()
                before = len(backend.command_records)
                fault = executor.execute_attempt(
                    contract=contract, step=contract.steps[0], attempt=1
                )
                fault_verified = (
                    not fault.success
                    and fault.action_result is None
                    and fault.error_code == "SAFETY_PAUSE_REQUESTED"
                    and fault.error.details.get("reason_code") == "SCENE_MISSING"
                    and len(backend.command_records) == before
                )
                record(
                    "INJECTED_SCENE_LOSS",
                    verified=fault_verified,
                    error=fault.error.model_dump(mode="json") if fault.error else None,
                )
                if not fault_verified:
                    raise Refusal("EXPECTED_LOCAL_SCENE_REJECTION_NOT_OBSERVED")

                backend.hold_current_joints()
                for _ in range(20):
                    backend.step(steps=24)
                    suffix = []
                    for point in reversed(stop_rows):
                        if point[1] > STOP_SPEED:
                            break
                        suffix.append(point)
                    if suffix and suffix[0][0] - suffix[-1][0] >= STOP_TIME - 1e-9:
                        stopped = True
                        break
                record(
                    "HOLD",
                    verified=stopped,
                    joint_velocity_samples=stop_rows,
                    command=backend.command_records[-1],
                )
                if not stopped:
                    raise Refusal("STOP_SPEED_NOT_OBSERVED")
                stopped_frame = capture.capture()
                save_observation(stopped_frame, raw / "stopped")
                request_context = context_for(stopped_frame, robot)
                write_json(output / "request-context.json", request_context.model_dump(mode="json"))
                if offline_case is not None:
                    if offline_case in {"extended", "expired"}:
                        seconds = 6 if offline_case == "extended" else 11
                        request_context = request_context.model_copy(
                            update={
                                "captured_at": request_context.captured_at
                                - timedelta(seconds=seconds)
                            }
                        )
                    received = offline_case != "no-receipt"
                    if offline_case in {"current", "extended", "expired"}:
                        reply = SupervisionDecision(
                            **{
                                name: getattr(request_context, name)
                                for name in (
                                    "episode_id",
                                    "observation_id",
                                    "plan_version",
                                    "state_version",
                                    "next_step_id",
                                )
                            },
                            recommendation="CONTINUE",
                            reason="software binding control",
                        )
                else:
                    record("CLOUD_HELP_REQUEST", observation=stopped_frame.evidence())
                    started = time.monotonic()
                    try:
                        reply = planner.supervise(stopped_frame, request_context)
                    except ValidationError as exc:
                        record(
                            "CLOUD_REPLY_VALIDATION_FAILED",
                            errors=[
                                {"loc": row["loc"], "type": row["type"]}
                                for row in exc.errors(include_input=False, include_url=False)
                            ],
                        )
                    except Exception as exc:
                        record("CLOUD_TRANSPORT_OR_ENVELOPE_FAILED", error_type=type(exc).__name__)
                    received = bool(
                        wire.get("RESPONSE", {}).get("id")
                        and not wire["RESPONSE"]["error"]
                        and (costs := ledger.requests())
                        and len(costs) == 1
                        and costs[0].status == "SUCCESS"
                    )
                    record(
                        "CLOUD_REPLY",
                        seconds=time.monotonic() - started,
                        received=received,
                        decision=reply.model_dump(mode="json", exclude={"reason"})
                        if reply
                        else None,
                    )

                local_frame = capture.capture()
                save_observation(local_frame, raw / "local-review")
                current = context_for(local_frame, robot)
                reply_age = (datetime.now(UTC) - request_context.captured_at).total_seconds()
                if not received:
                    route = "CLOUD_RECEIPT_UNAVAILABLE"
                elif reply is None:
                    route = "INVALID_CLOUD_REPLY"
                else:
                    route = decide_supervision(
                        reply,
                        request_context,
                        current,
                        maximum_age_s=MAX_CLOUD_AGE,
                    )
                local_checked = True
                state = robot.get_state()
                try:
                    if (
                        request_context.proprioception != current.proprioception
                        or state.estop_engaged
                        or state.collision_detected
                        or not state.gripper_open
                        or state.holding_object_id is not None
                        or local_frame.observation_id == stopped_frame.observation_id
                    ):
                        raise Refusal("LOCAL_ROBOT_OR_FRAME_STATE_CHANGED")
                    geometry = validate_fixture_rgbd(local_frame, initial.episode_id)
                except Refusal as exc:
                    record(
                        "LOCAL_REVIEW",
                        cloud_disposition=route,
                        frame=local_frame.evidence(),
                        local_check_passed=False,
                        reason=str(exc),
                        reply_age_s=reply_age,
                    )
                    raise
                local_pass = True
                record(
                    "LOCAL_REVIEW",
                    cloud_disposition=route,
                    frame=local_frame.evidence(),
                    local_check_passed=True,
                    geometry=geometry,
                    reply_age_s=reply_age,
                )
                if route != "CONTINUE":
                    raise Refusal(
                        "CLOUD_REPLY_EXPIRED"
                        if (route == "DISCARD" and reply_age > MAX_CLOUD_AGE)
                        else route
                    )
                # Verify freshness once more at dispatch admission, after local inference
                # and the writes required to preserve the evidence for that decision.
                reply_age = (datetime.now(UTC) - request_context.captured_at).total_seconds()
                route = decide_supervision(
                    reply, request_context, current, maximum_age_s=MAX_CLOUD_AGE
                )
                if route != "CONTINUE":
                    raise Refusal(
                        "CLOUD_REPLY_EXPIRED"
                        if (route == "DISCARD" and reply_age > MAX_CLOUD_AGE)
                        else route
                    )
                if offline_case is not None:
                    raise Refusal("OFFLINE_CHECK_DISPATCH_DISABLED")
                print("RECOVERY_ACTIONS_ADMITTED", flush=True)

                for skill in SKILLS:
                    step = make_step(skill, robot)
                    state = robot.get_state()
                    if (
                        skill in ("LIFT", "MOVE_TO_REGION", "PLACE", "RELEASE")
                        and state.holding_object_id != "object"
                    ) or (skill in ("MOVE_ABOVE", "APPROACH", "GRASP") and not state.gripper_open):
                        raise Refusal(f"{skill}_ROBOT_PRECONDITION_FAILED")
                    if skill == "RELEASE" and (
                        math.dist((state.tcp_pose.x, state.tcp_pose.y), PLACE_XY) > 0.010
                        or abs(state.tcp_pose.z - 0.045) > 0.010
                    ):
                        raise Refusal("RELEASE_OUTSIDE_VERIFIED_DESTINATION")
                    contract = contract.model_copy(
                        update={
                            "steps": [
                                step if s.step_id == step.step_id else s for s in contract.steps
                            ]
                        }
                    )
                    executor.start_step()
                    result = executor.execute_attempt(contract=contract, step=step, attempt=1)
                    dispatched |= result.action_result is not None
                    record(
                        "SKILL",
                        skill=skill,
                        success=result.success,
                        error=result.error.model_dump(mode="json") if result.error else None,
                        action=result.action_result.model_dump(mode="json")
                        if result.action_result
                        else None,
                        post_safety=result.post_safety_decision,
                    )
                    if not result.success:
                        raise Refusal(f"{skill}:{result.error_code}")
                    if skill == "LIFT":
                        backend.step(steps=120)
            except Refusal as exc:
                refusal = str(exc)
                record("LOCAL_REFUSAL", reason=refusal)
            except Exception as exc:
                refusal = f"UNEXPECTED_{type(exc).__name__}"
                (raw / "exception-type.txt").write_text(refusal + "\n")
            finally:
                backend.hold_current_joints()
                backend.step(steps=math.ceil(1.2 / config.physics_dt_s))

        outcome = evaluate_episode(
            backend, criteria, evidence=physical, evaluation_start_step=start_step
        )
        last = physical[-1]
        inside = all(
            abs(pos - center) + obj_half <= reg_half
            for pos, center, obj_half, reg_half in zip(
                last.object_position_m[:2],
                last.region_center_xy_m,
                last.object_half_extent_xy_m,
                last.region_half_extent_xy_m,
                strict=True,
            )
        )
        record(
            "PLACEMENT_VERIFIED",
            final=asdict(last),
            full_object_in_region=inside,
            outcome=asdict(outcome),
        )
        write_json(raw / "physics.json", [asdict(row) for row in physical])
        write_json(raw / "commands.json", backend.command_records)
        save_observation(capture.capture(), raw / "final")
        write_json(
            output / "safety.json",
            [asdict(row) for row in repo.list_audit_events(contract.task_id)],
        )
        requests = [row.model_dump(mode="json") for row in ledger.requests()]
        report = {
            "episode_id": initial.episode_id,
            "offline_check": offline_case,
            "fault_verified": fault_verified,
            "stopped": stopped,
            "cloud": requests,
            "cloud_reply": reply.recommendation if reply else None,
            "local_checked": local_checked,
            "local_check_passed": local_pass,
            "reply_age_s": reply_age,
            "cloud_reply_max_age_s": MAX_CLOUD_AGE,
            "local_frame_max_age_s": MAX_LOCAL_FRAME_AGE,
            "camera_cadence": (
                {"mode": "EXPLICIT_BOUNDARIES", "setup_cache_refreshes": 1, **camera_counts}
                if boundary_capture
                else {"mode": "DEFAULT"}
            ),
            "cloud_received": received,
            "route": route,
            "dispatched": dispatched,
            "refusal": refusal,
            "final_xyz_m": last.object_position_m,
            "target_xy_m": last.region_center_xy_m,
            "whole_object_in_region": inside,
            "physical": asdict(outcome),
            "raw_local_path": str(raw),
            "formal_accepted": False,
        }
        write_json(output / "result.json", report)
        print(json.dumps(report, ensure_ascii=False), flush=True)
        if offline_case is not None:
            expected = {
                "current": "CONTINUE",
                "extended": "CONTINUE",
                "expired": "DISCARD",
                "invalid": "INVALID_CLOUD_REPLY",
                "no-receipt": "CLOUD_RECEIPT_UNAVAILABLE",
            }[offline_case]
            assert not requests and route == expected and refusal and local_pass and not dispatched
            return 0 if fault_verified and stopped and local_checked else 1
        return (
            0
            if (
                fault_verified
                and stopped
                and received
                and local_checked
                and outcome.status != "INCOMPLETE"
                and (outcome.success or (refusal and not refusal.startswith("UNEXPECTED_")))
            )
            else 1
        )


if __name__ == "__main__":
    arguments = argparse.ArgumentParser()
    arguments.add_argument("--output", type=Path, required=True)
    arguments.add_argument("--raw", type=Path, required=True)
    arguments.add_argument(
        "--offline-case",
        choices=("current", "extended", "expired", "invalid", "no-receipt"),
    )
    arguments.add_argument("--boundary-capture", action="store_true")
    args = arguments.parse_args()
    os.umask(0o077)
    raise SystemExit(
        run(
            args.output,
            args.raw,
            offline_case=args.offline_case,
            boundary_capture=args.boundary_capture,
        )
    )
