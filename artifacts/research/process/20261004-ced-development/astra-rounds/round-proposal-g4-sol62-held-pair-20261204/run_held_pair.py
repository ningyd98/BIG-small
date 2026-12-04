"""Run fresh held-object LOCAL and B4 development arms with a persistent pair budget."""

import argparse
import ast
import base64
import copy
import fcntl
import importlib.metadata
import json
import math
import os
import sys
import time
from contextlib import ExitStack
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHED = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
RETIRED_ROOT = CACHED / "g4-sol62-held-pair-01"
PRIVATE = CACHED / "g4-sol62-held-pair-02"
LEGACY = HERE.parent / "round-proposal-g4-sol62-grasp-prefix-20261202"
SUPPLEMENT = HERE.parent / "round-proposal-g4-sol62-held-pair-source-drift-20261204/plan.json"
sys.path[:0] = [str(LEGACY), str(ROOT / "src"), str(ROOT)]

import run_prefix as held_run  # noqa: E402
from cloud_edge_robot_arm.cloud.replanning.merge import ReplanMergeValidator  # noqa: E402
from cloud_edge_robot_arm.contracts.models import LocalReplanningResponse, ReplanScope  # noqa: E402

from cloud_edge_robot_arm.edge.safety.models import HardSafetyLimits  # noqa: E402
from cloud_edge_robot_arm.edge.safety.policy import (  # noqa: E402
    MergedSafetyConstraints, OperationalSafetyPolicy, merge_constraints,
)
from cloud_edge_robot_arm.edge.safety.shield import _policy_hash  # noqa: E402
from cloud_edge_robot_arm.vision.planner import compatible_messages  # noqa: E402
from pydantic import TypeAdapter  # noqa: E402

assert Path(held_run.__file__).resolve() == LEGACY / "run_prefix.py"
pair = held_run.pair
check = held_run.check
PairRefusal = held_run.PairRefusal
PREFIX, SUFFIX, SKILLS = held_run.PREFIX, held_run.SUFFIX, held_run.SKILLS
ARMS = ("LOCAL", "B4")
ARM_STEPS = {"LOCAL": ("lift",), "B4": SUFFIX}
SCOPES = {"LOCAL": ReplanScope.CURRENT_STEP, "B4": ReplanScope.FAILED_STEP_AND_REMAINING}
VisualRepairIntent = held_run.VisualRepairIntent
EGL_PLAN = HERE.parent / "round-proposal-g4-sol62-held-pair-egl-enumeration-20261204/plan.json"
POLICY_PLAN = HERE.parent / "round-proposal-g4-sol62-held-pair-policy-fingerprint-20261204/plan.json"
EGL_SOURCE = CACHED / "g4-sol62-held-pair-egl-qualification-01/renderer-qualification.json"
EGL_SOURCE_SHA256 = "32579228051bf624e11544794ea2dd83a81337b9169a925dca4452a5f7639eeb"
IMAGE_PLAN = HERE.parent / "round-proposal-g4-sol62-held-pair-wire-image-readback-20261204/plan.json"
PNG_DATA_PREFIX = "data:image/png;base64,"
EXPECTED_EXCEPTION_SKILLS = ["APPROACH", "GRASP", "PLACE", "RELEASE"]
IGNORED_IDENTITY = {
    "episode_id", "obs_id", "observation_id", "frame_id", "action_id", "task_id",
    "captured_at", "timestamp", "scene_timestamp", "started_at", "finished_at",
    "duration_ms", "dispatch_boundary_utc", "session_id",
}


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return pair.sha(path.read_bytes())


def check_pins(mapping):
    for name, digest in mapping.items():
        source = ROOT / name
        check(source.is_file() and not source.is_symlink() and sha(source) == digest,
              f"PINNED_INPUT_CHANGED:{name}")


def verify_egl_qualification():
    check(EGL_SOURCE.resolve() == EGL_SOURCE
          and not any(path.is_symlink() for path in (EGL_SOURCE, *EGL_SOURCE.parents))
          and sha(EGL_SOURCE) == EGL_SOURCE_SHA256, "PAIR_EGL_QUALIFICATION_CHANGED")
    recorded = read(EGL_SOURCE)
    check(recorded["plan_sha256"] == sha(EGL_PLAN)
          and recorded["probe_sha256"] == sha(LEGACY / "egl_probe.py")
          and recorded["interpreter_sha256"] == sha(Path(sys.executable))
          and recorded["ordinal"] == 2
          and recorded["model_requests"] == recorded["physical_integrations"] == 0,
          "PAIR_EGL_QUALIFICATION_SCOPE_CHANGED")
    for name, expected in recorded["raw_sha256"].items():
        path = EGL_SOURCE.parent / name
        check(path.parent == EGL_SOURCE.parent and not path.is_symlink() and sha(path) == expected,
              "PAIR_EGL_RAW_CHANGED")
    for name, expected in recorded["library_sha256"].items():
        check(sha(Path(name)) == expected, "PAIR_EGL_LIBRARY_CHANGED")
    return recorded["fingerprint"]


def verify_live_egl(fingerprint):
    devices, _ = held_run.egl_probe.devices()
    device, _ = held_run.egl_probe.selected_software()
    check([row["ordinal"] for row in devices if row["software"]] == [2]
          and device == fingerprint["device"] and "llvmpipe" in fingerprint["renderer"].lower()
          and held_run.egl_probe.minimal_context() == fingerprint, "PAIR_EGL_DEVICE_NOT_QUALIFIED")


def qualify_sources():
    plan = read(HERE / "plan.json")
    supplement = read(SUPPLEMENT)
    check_pins(plan["inputs_sha256"])
    check_pins(supplement["current_and_plan_inputs_sha256"])
    check_pins(supplement["current_project_sha256"])
    required = [
        pair.research_safety_shield,
        pair.SafetySkillExecutor.execute_attempt,
        pair.authorized_window,
        ReplanMergeValidator.merge_steps,
    ]
    inventory = supplement["current_project_sha256"]
    import_hashes = {}
    for function in required:
        code = Path(function.__code__.co_filename)
        check(code.is_absolute() and code.resolve() == code and code.is_relative_to(ROOT / "src"),
              "PROJECT_IMPORT_SOURCE_MISMATCH")
        rel = code.relative_to(ROOT).as_posix()
        check(sha(code) == inventory[rel], "PROJECT_IMPORT_HASH_MISMATCH")
        import_hashes[rel] = inventory[rel]
    check(not any(name.startswith("_VisualEpisode") for name in sys.modules),
          "UNEXPECTED_WORKER_ENTRY")
    packages = {package: importlib.metadata.version(package)
                for package in ("mujoco", "numpy", "opencv-python-headless", "pydantic", "pillow")}
    return {"plan": sha(HERE / "plan.json"), "supplement": sha(SUPPLEMENT),
            "runner": sha(Path(__file__)), "reader": sha(HERE / "read_held_pair.py"),
            "test": sha(HERE / "test_held_pair.py"), "imports": import_hashes,
            "python": sys.version, "interpreter": str(Path(sys.executable).absolute()),
            "packages": packages, "egl": verify_egl_qualification(),
            "egl_plan": sha(EGL_PLAN), "egl_receipt": sha(EGL_SOURCE),
            "policy_plan": sha(POLICY_PLAN), "image_plan": sha(IMAGE_PLAN)}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def comparable(value):
    if isinstance(value, dict):
        return {key: comparable(item) for key, item in value.items() if key not in IGNORED_IDENTITY}
    if isinstance(value, (list, tuple)):
        return [comparable(item) for item in value]
    return value


def semantic_config(hard, policy, merged):
    hard_data = hard.model_dump(mode="json")
    policy_data = policy.model_dump(mode="json")
    merged_data = TypeAdapter(MergedSafetyConstraints).dump_python(merged, mode="json")
    hard_data["low_height_exception_skills"] = sorted(hard_data["low_height_exception_skills"])
    merged_data["low_height_exception_skills"] = sorted(merged_data["low_height_exception_skills"])
    check(hard_data["low_height_exception_skills"] == EXPECTED_EXCEPTION_SKILLS
          and policy_data["low_height_exception_skills"] is None
          and merge_constraints(hard, policy) == merged, "PAIR_SHIELD_CONSTRAINTS_CHANGED")
    return {"hard": hard_data, "policy": policy_data, "merged": merged_data,
            "policy_version": policy_data["policy_version"]}


def shield_witness(shield, fault):
    config = shield.config
    canonical_wire = json.dumps(
        {"hard": config.hard_limits.model_dump(), "policy": config.operational_policy.model_dump()},
        sort_keys=True, default=str, separators=(",", ":"),
    )
    check(config.policy_hash == _policy_hash(config.operational_policy, config.hard_limits)
          and config.policy_version == config.operational_policy.policy_version,
          "PAIR_SHIELD_POLICY_HASH_CHANGED")
    witness = {
        "preimage": canonical_wire,
        "policy_hash": config.policy_hash,
        "semantic": semantic_config(config.hard_limits, config.operational_policy, config.merged),
    }
    normalized_fault(fault, witness)
    return witness


def normalized_fault(fault, witness):
    details = fault["error"]["details"]
    raw = witness["preimage"]
    check(pair.sha(raw.encode())[:16] == witness["policy_hash"] == details["policy_hash"],
          "PAIR_SHIELD_REFUSAL_NOT_BOUND")
    preimage = json.loads(raw)
    hard_set = preimage["hard"]["low_height_exception_skills"]
    check(hard_set.startswith("frozenset(") and hard_set.endswith(")"), "PAIR_POLICY_SET_SHAPE")
    preimage["hard"]["low_height_exception_skills"] = sorted(ast.literal_eval(hard_set[10:-1]))
    hard = HardSafetyLimits.model_validate(preimage["hard"])
    policy = OperationalSafetyPolicy.model_validate(preimage["policy"])
    expected = semantic_config(hard, policy, merge_constraints(hard, policy))
    check(preimage == {"hard": expected["hard"], "policy": expected["policy"]}
          and canonical(expected) == canonical(witness["semantic"])
          and details["policy_version"] == expected["policy_version"], "PAIR_SHIELD_POLICY_DRIFT")
    normalized = copy.deepcopy(fault)
    normalized["error"]["details"]["policy_hash"] = pair.sha(canonical(expected).encode())
    return normalized


def image_parts(messages):
    urls = []
    for message in messages:
        check("images" not in message, "PAIR_HTTP_MIXED_IMAGE_REPRESENTATION")
        if isinstance(message["content"], str):
            continue
        for part in message["content"]:
            if part["type"] == "image_url":
                url = part["image_url"]["url"]
                check(message["role"] == "user" and url.startswith(PNG_DATA_PREFIX),
                      "PAIR_HTTP_IMAGE_ROLE_OR_FORMAT")
                data = base64.b64decode(url[len(PNG_DATA_PREFIX):], validate=True)
                check(data.startswith(b"\x89PNG\r\n\x1a\n"), "PAIR_HTTP_IMAGE_NOT_PNG")
                urls.append(url)
    check(len(urls) == 2, "PAIR_WIRE_IMAGE_COUNT")
    return urls


def expected_wire_images(messages):
    with_images = [message for message in messages if "images" in message]
    check(len(with_images) == 1 and with_images[0]["role"] == "user"
          and isinstance(with_images[0]["content"], str), "PAIR_BUILDER_IMAGE_SHAPE")
    images = with_images[0]["images"]
    check(isinstance(images, list) and len(images) == 2 and all(
        isinstance(image, str) and image for image in images
    ), "PAIR_BUILDER_IMAGE_COUNT")
    original = canonical(messages)
    urls = image_parts(compatible_messages(messages))
    check(canonical(messages) == original and urls == [PNG_DATA_PREFIX + item for item in images],
          "PAIR_IMAGE_CONVERSION_CHANGED")
    return urls


def verify_wire_images(messages, expected):
    check(image_parts(messages) == expected, "PAIR_WIRE_IMAGES_CHANGED")



def wire_messages(frame, digest, arm, size, coord):
    schema = VisualRepairIntent.model_json_schema()
    steps = {step: SKILLS[step] for step in ARM_STEPS[arm]}
    task = {
        "binding_hash": digest,
        "source_frame_sha256": frame.checksum_sha256,
        "authorized_steps": steps,
        "failure": "The local scene snapshot was missing before LIFT. GRASP was already completed.",
    }
    messages = pair.build_visual_messages(
        json.dumps(task, sort_keys=True), frame, image_size=size,
        coordinate_system=coord, decision_schema=schema,
    )
    ordered = ", ".join(f"{name} {skill}" for name, skill in steps.items())
    units = "integer pixels" if coord == "pixel" else "integer coordinates normalized from 0 to 1000"
    messages[0]["content"] = (
        f"Copy binding_hash exactly. In this order return {ordered}. "
        "All target_pixel values must be null. For lift both pixels must be null. "
        "For other authorized steps set destination_pixel to an interior point of the flat "
        f"green placement square. Image origin is top left, use [u,v] in {units}. "
        "Do not propose another grasp. Return only JSON. Schema: " + json.dumps(schema, sort_keys=True)
    )
    return messages, schema


def window_for(context, request, arm):
    request = request.model_copy(update={"requested_replan_scope": SCOPES[arm]})
    window = pair.authorized_window(context, arm == "B4")
    expected = ARM_STEPS[arm]
    original = tuple(step.step_id for step in context.active_contract.steps)
    check(
        original == (*PREFIX, *SUFFIX)
        and window.replace_step_ids == expected
        and window.preserved_step_ids == tuple(name for name in original if name not in expected)
        and window.first_affected_step_id == "lift"
        and window.expected_plan_version == request.current_plan_version
        and window.expected_command_seq == request.current_command_seq
        and tuple(request.completed_step_ids) == PREFIX,
        "REPAIR_WINDOW_CHANGED",
    )
    return window, request


def proposals_for(intent, binding, arm):
    check(intent.binding_hash == binding, "REPAIR_BINDING_CHANGED")
    check(tuple(row.step_id for row in intent.replacements) == ARM_STEPS[arm],
          "PROPOSALS_OUTSIDE_AUTHORIZED_ORDER")
    for row in intent.replacements:
        check(row.skill.value == SKILLS[row.step_id], "AUTHORIZED_SKILL_CHANGED")
        check(row.target_pixel is None and (row.destination_pixel is None) == (row.step_id == "lift"),
              "REPAIR_PIXEL_MISSING_OR_UNEXPECTED")
    return {row.step_id: row for row in intent.replacements}


def verify_merge_steps(originals, steps, arm):
    check([s.step_id for s in steps] == [s.step_id for s in originals], "MERGED_TAIL_LOST_OR_REORDERED")
    for original, proposed in zip(originals, steps, strict=True):
        if original.step_id not in ARM_STEPS[arm]:
            check(original.model_dump_json() == proposed.model_dump_json(), "PRESERVED_STEP_MODIFIED")


def fixture_intent(frame, binding, region, arm):
    intent = held_run.fixture_intent(frame, binding, region)
    return intent.model_copy(update={
        "replacements": [item for item in intent.replacements if item.step_id in ARM_STEPS[arm]],
    })


def matching_checkpoint(vector, baselines):
    for baseline in baselines:
        check(canonical(vector) == canonical(baseline), "PAIR_PREDISPATCH_EVIDENCE_MISMATCH")


def record_checkpoint(directory, frame, backend, completed, fault, shield, expected_images):
    state = asdict(backend.current_physics_observation())
    integrated = {key: getattr(backend._data, key).tolist()
                  for key in ("qpos", "qvel", "ctrl", "act", "qacc_warmstart")}
    # This is audit data. No integration state is added to the provider request.
    original = {
        "current_physics": state, "integration": integrated,
        "commands": backend.command_records, "committed": completed, "fault": fault,
        "frame": frame.evidence(), "shield": shield_witness(shield, fault),
    }
    pair.write_json(directory / "predispatch-original.json", original)
    normalized = comparable({
        **original,
        "shield": original["shield"]["semantic"],
        "fault": normalized_fault(fault, original["shield"]),
        "committed": {name: val["receipt"] for name, val in completed.items()},
        "frame": {name: getattr(frame, name) for name in (
            "height", "width", "depth_convention", "sim_time_s",
            "camera_to_world", "intrinsics", "calibration_version",
        )},
    })
    normalized["images"] = {
        f"{stage}/{name}": sha(directory / stage / name)
        for stage in ("initial", "request") for name in ("rgb.png", "depth.f32")
    }
    normalized["validity"] = pair.sha(frame.valid_mask_bytes())
    normalized["wire_images"] = [pair.sha(part.encode()) for part in expected_images]
    pair.write_json(directory / "predispatch-vector.json", normalized)
    return normalized


def reserve_claim(claims, frame, binding, arm):
    existing = {path.name for path in claims.iterdir()}
    allowed = {f"{name}.claim" for name in ARMS}
    check(existing.issubset(allowed) and len(existing) < len(ARMS), "PAIR_BUDGET_EXHAUSTED")
    check((arm == "LOCAL" and not existing) or (arm == "B4" and existing == {"LOCAL.claim"}),
          "PAIR_REQUEST_ORDER_OR_REPEAT")
    path = claims / f"{arm}.claim"
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w") as stream:
        json.dump({"arm": arm, "episode_id": frame.episode_id, "binding_hash": binding}, stream)
        stream.flush()
        os.fsync(stream.fileno())
    fd = os.open(claims, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def cloud_request(planner, ledger, frame, binding, directory, arm, claims, messages, schema, expected_images):
    reserve_claim(claims, frame, binding, arm)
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
            check(data["model"] == pair.CURRENT_SOL_MODEL, "WIRE_INPUT_MODEL_MISMATCH")
            verify_wire_images(data["messages"], expected_images)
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

def merge(context, request, proposals, frame, local, masks, size, coord, arm):
    held_run.check_age(frame.captured_at, local.captured_at, datetime.now(UTC))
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
        prompt_version="g4-held-pair-v1",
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
    verify_merge_steps(context.active_contract.steps, steps, arm)
    return context.active_contract.model_copy(
        update={
            "steps": steps,
            "plan_version": response.new_plan_version,
            "command_seq": response.new_command_seq,
            "issued_at": datetime.now(UTC),
        }
    )

def run(directory, planner, egl_identity, arm, baselines):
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
        actual_renderer = held_run.egl_probe.current_fingerprint()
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
                    action = held_run.attempt(executor, robot, backend, contract, name, event)
                    check(
                        action["success"] and action["action"] is not None,
                        f"{name}:{action['error_code']}",
                    )
                    completed[name] = {"receipt": action, "effect": f"{initial.episode_id}/{name}"}
                held_run.mechanical_hold(backend, robot, samples, speeds, event, "HELD_BEFORE_FAULT")
                start_step, start_time = backend.total_physics_steps, time.monotonic()
                enforce_deadline = True
                event(
                    "FAULT",
                    injected_input="ONE_SCENE_SNAPSHOT_MISSING",
                    after="grasp",
                    before="lift",
                )
                provider.drop_first_scene = True
                fault = held_run.attempt(executor, robot, backend, contract, "lift", event)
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
                held_run.mechanical_hold(backend, robot, samples, speeds, event, "HELD_AFTER_FAULT")
                frame = capture.capture()
                pair.save_observation(frame, directory / "request")
                region, region_mask = held_run.locate_region(frame, initial)
                context, request = held_run.build_context(contract, completed, robot, frame, fault, region)
                window, request = window_for(context, request, arm)
                pair.write_json(
                    directory / "contract-before.json", contract.model_dump(mode="json")
                )
                pair.write_json(
                    directory / "checkpoint.json", context.checkpoint.model_dump(mode="json")
                )
                bound, _ = pair.binding_for(frame, context, request, window)
                bound.update(
                    scope="g4-sol62-held-pair-development", arm=arm, committed=completed, fault=fault,
                    replan_scope=request.requested_replan_scope.value
                )
                binding = pair.digest(bound)
                pair.write_json(directory / "binding.json", {"bound": bound, "digest": binding})
                event(
                    "RECOVERY_BOUND", source=frame.evidence(), window=asdict(window), region=region
                )
                coordinate = "normalized_1000"
                model_size = (320, 240)
                if live:
                    model_size = planner.model_snapshot.image_size
                    coordinate = planner.model_snapshot.coordinate_system
                messages, schema = wire_messages(frame, binding, arm, model_size, coordinate)
                expected_images = expected_wire_images(messages)
                vector = record_checkpoint(
                    directory, frame, backend, completed, fault, shield, expected_images
                )
                matching_checkpoint(vector, baselines)
                if live:
                    intent, size, coord = cloud_request(
                        planner, ledger, frame, binding, directory, arm, PRIVATE / "claims",
                        messages, schema, expected_images
                    )
                else:
                    intent, size, coord = fixture_intent(frame, binding, region, arm), (640, 480), "pixel"
                pair.write_json(directory / "intent.json", intent.model_dump(mode="json"))
                current = capture.capture()
                pair.save_observation(current, directory / "local-review")
                state = robot.get_state()
                check(
                    state.holding_object_id == "object"
                    and held_run.held(samples[-1])
                    and not state.estop_engaged
                    and not state.collision_detected
                    and speeds[-1] <= 0.02,
                    "GRASP_HOLD_CHANGED_BEFORE_REVIEW",
                )
                reviewed, review_mask = held_run.locate_region(current, initial)
                proposals = proposals_for(intent, binding, arm)
                merged = merge(
                    context,
                    request,
                    proposals,
                    frame,
                    current,
                    (region_mask, review_mask),
                    size,
                    coord,
                    arm,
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
                held_run.check_age(frame.captured_at, current.captured_at, datetime.now(UTC))
                for name in SUFFIX:
                    check(
                        elapsed() < pair.RCAP and name not in completed and held_run.held(samples[-1]),
                        "RECOVERY_DEADLINE_OR_COMMITTED_EFFECT_OR_HOLD",
                    )
                    freshness = (frame.captured_at, current.captured_at) if name == "lift" else None
                    result = held_run.attempt(executor, robot, backend, merged, name, event, freshness)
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
                "arm": arm,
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


def checked_private(path, *, absent=False):
    check(path.is_absolute() and path.resolve() == path and path.is_relative_to(PRIVATE)
          and not any(parent.is_symlink() for parent in (path, *path.parents)),
          "PAIR_OUTPUT_PATH_UNSAFE")
    if absent:
        check(not os.path.lexists(path), "PAIR_OUTPUT_ALREADY_EXISTS")
    return path


def raw_inventory(directory):
    paths = sorted(directory.rglob("*"))
    check(all(not path.is_symlink() for path in paths), "PAIR_RAW_HAS_SYMLINK")
    return {path.relative_to(directory).as_posix(): sha(path) for path in paths if path.is_file()}


def preflight_baseline(seal):
    receipts = [checked_private(PRIVATE / "audit" / f"preflight-{name}.json") for name in ("a", "b")]
    check(receipts[0].read_bytes() == receipts[1].read_bytes(), "PAIR_COLD_RECEIPTS_DIFFER")
    proof = read(receipts[0])
    check(proof["qualification"] == seal and proof["preflight_pass"]
          and proof["total_requests"] == 0 and proof["pair_matched"],
          "PAIR_FREE_PREFLIGHT_NOT_PROVEN")
    for arm in ARMS:
        raw = checked_private(PRIVATE / "preflight" / arm / "raw")
        check(raw_inventory(raw) == proof["arms"][arm]["raw_sha256"], "PAIR_PREFLIGHT_RAW_CHANGED")
    return read(PRIVATE / "preflight/LOCAL/raw/predispatch-vector.json")


def take_lock(stack, path, mode="rb"):
    handle = stack.enter_context(path.open(mode))
    fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    return handle


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("verify-inputs", "preflight", "paid"))
    args = parser.parse_args(argv)
    seal = qualify_sources()
    if args.phase == "verify-inputs":
        print(canonical(seal))
        return 0
    if args.phase == "preflight":
        checked_private(PRIVATE, absent=True).mkdir(mode=0o700)
        (PRIVATE / "audit").mkdir(mode=0o700)
        (PRIVATE / "claims").mkdir(mode=0o700)
    check(RETIRED_ROOT.is_dir() and not any((RETIRED_ROOT / "claims").iterdir())
          and not any(RETIRED_ROOT.rglob("cloud-request.body")), "PAIR_PRIOR_PAID_BUDGET_UNCERTAIN")
    check(PRIVATE.is_dir(), "PAIR_PRIVATE_ROOT_UNAVAILABLE")
    plan_root = checked_private(PRIVATE / args.phase, absent=True)
    lock_input = read(CACHED / "g4-canonical-v5-owner-01/native-launch.json")
    from unittest.mock import patch
    from cloud_edge_robot_arm.vision import execution

    def reject_worker(*args, **kwargs):
        raise PairRefusal("UNEXPECTED_WORKER_OR_NATIVE_COMMIT_PATH")

    with ExitStack() as stack:
        take_lock(stack, Path(lock_input["lock_outer"]))
        take_lock(stack, Path(lock_input["lock_internal"]))
        verify_live_egl(seal["egl"])
        take_lock(stack, checked_private(PRIVATE / "run.lock"), "a")
        stack.enter_context(patch.object(execution, "_VisualEpisode", reject_worker))
        stack.enter_context(patch.object(execution, "run_visual_episode", reject_worker))
        if args.phase == "preflight":
            check(not os.environ.get("BIGSMALL_VLM_ALLOW_PAID_CALL"), "PAIR_FREE_NETWORK_ENV_OPEN")
            planner, baselines = None, []
            pair.write_json(PRIVATE / "audit/qualification.json", seal)
        else:
            check(not any((PRIVATE / "claims").iterdir()), "PAIR_PRIOR_PAID_CLAIMS")
            baselines = [preflight_baseline(seal)]
            planner = pair.base.load_planner()
            check(planner.model_snapshot.image_size == (320, 240)
                  and planner.model_snapshot.coordinate_system == "normalized_1000",
                  "PAIR_MODEL_IMAGE_PROFILE_CHANGED")
        plan_root.mkdir(mode=0o700)
        for arm in ARMS:
            raw = checked_private(plan_root / arm / "raw", absent=True)
            raw.parent.mkdir(mode=0o700)
            report = run(raw, planner, seal["egl"], arm, baselines)
            print(canonical({name: report[name] for name in ("arm", "live", "refusal", "physical")}),
                  flush=True)
            if arm == "LOCAL":
                vector = raw / "predispatch-vector.json"
                if vector.is_file():
                    baselines.append(read(vector))
                if report["refusal"] and (
                    planner is None
                    or not (PRIVATE / "claims/LOCAL.claim").exists()
                    or not report["refusal"].startswith((
                        "CLOUD_REPAIR_TRANSPORT:", "CLOUD_REPAIR_EXPIRED", "INVALID_REPAIR_INTENT",
                        "PROPOSALS_OUTSIDE_AUTHORIZED_ORDER", "AUTHORIZED_SKILL_CHANGED",
                        "REPAIR_BINDING_CHANGED", "REPAIR_PIXEL_MISSING_OR_UNEXPECTED",
                        "CLOUD_PIXEL_NOT_IN_VERIFIED_GREEN_REGION",
                    ))
                    or report["physical"]["safety_violation"]
                ):
                    return 1
            if arm == "B4" and (report["refusal"] or not report["physical"]["success"]):
                return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
