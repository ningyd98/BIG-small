"""Re-evaluate a frozen Sol reply on the exposure it used and on a one-pixel derivative."""

import argparse
import base64
import hashlib
import json
import struct
import sys
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = next(parent for parent in HERE.parents if (parent / ".git").exists())
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]
from cloud_edge_robot_arm.cloud.planning.models import InitialPlanningRequest, SceneSummary
from cloud_edge_robot_arm.vision.messages import build_visual_messages, model_to_observation_pixel
from cloud_edge_robot_arm.vision.observations import RGBDObservation
from cloud_edge_robot_arm.vision.planner import (
    RGBDPlannerAdapter, VisualDecision, compatible_messages,
)

CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
ORIGINAL = CACHE / "g3-live-nominal-01/probe/attempt-00"
PRIVATE = CACHE / "g3-native-depth-invalid-20261204-03"
PLAN = HERE / "plan.json"
CENTER = (179, 119)
CORRUPTED_NEIGHBOR = (180, 119)
MIME = "data:image/png;base64,"


def read(path):
    return json.loads(path.read_bytes())


def digest_bytes(payload):
    return hashlib.sha256(payload).hexdigest()


def digest(path):
    return digest_bytes(path.read_bytes())


def write(path, value):
    with path.open("x") as stream:
        json.dump(value, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


def check_pins():
    plan = read(PLAN)
    for name, expected in plan["inputs_sha256"].items():
        path = ROOT / name
        if digest(path) != expected:
            raise ValueError(f"pinned input changed: {name}")
    return len(plan["inputs_sha256"])


def private_directory(path, *, create=False):
    absolute = path.absolute()
    if absolute.resolve() != absolute or not absolute.is_relative_to(PRIVATE):
        raise ValueError("private output or registration path mismatch")
    if create:
        absolute.mkdir(mode=0o700, parents=False)
    return absolute


def builder_from_wire(wire):
    messages = []
    urls = []
    for message in wire["messages"]:
        if isinstance(message["content"], str):
            messages.append(message)
            continue
        assert message["role"] == "user"
        text = [part["text"] for part in message["content"] if part["type"] == "text"]
        assert len(text) == 1
        urls = [part["image_url"]["url"] for part in message["content"] if part["type"] == "image_url"]
        assert len(urls) == 2 and all(value.startswith(MIME) for value in urls)
        messages.append({"role": "user", "content": text[0],
                         "images": [value.removeprefix(MIME) for value in urls]})
    assert len(urls) == 2
    return messages


def original_observation():
    metadata = read(ORIGINAL / "observation.json")
    values = {field: metadata[field] for field in RGBDObservation.model_fields if field in metadata}
    for field, file in (("rgb_png_base64", "rgb.png"), ("depth_float32_base64", "depth.f32"),
                        ("valid_mask_base64", "valid_mask.u8")):
        values[field] = base64.b64encode((ORIGINAL / file).read_bytes()).decode()
    original = RGBDObservation.model_validate(values)
    assert original.source == "mujoco_camera"
    assert metadata["ground_truth_used_for_control"] is False
    assert original.evidence()["ground_truth_used_for_control"] is False
    assert metadata["pass_state_hashes"] == [metadata["physics_state_hash"]] * 3
    assert (original.width, original.height) == (320, 240)
    return original


def register(output):
    original = original_observation()
    attempt = read(ORIGINAL / "attempt.json")
    outbound = read(ORIGINAL / "request.raw")
    inbound = read(ORIGINAL / "response.raw")
    assert attempt["request_sha256"] == digest(ORIGINAL / "request.raw")
    assert attempt["response_sha256"] == digest(ORIGINAL / "response.raw")
    assert attempt["request_parsed_sha256"] == digest(ORIGINAL / "request.json")
    assert attempt["response_parsed_sha256"] == digest(ORIGINAL / "response.json")
    assert read(ORIGINAL / "request.json") == outbound
    assert read(ORIGINAL / "response.json") == inbound
    assert outbound["model"] == inbound["model"] == "gpt-6.2-sol"
    actual = attempt["actual_request_settings"]
    assert actual["model"] == inbound["model"] and len(outbound["messages"]) == 2
    assert attempt["observation_evidence"]["ground_truth_used_for_control"] is False
    assert attempt["observation_evidence"]["checksum_sha256"] == original.checksum_sha256
    assert attempt["observation_evidence"]["calibration_version"] == original.calibration_version
    message_builder = builder_from_wire(outbound)
    regenerated = build_visual_messages(
        attempt["parsed_json"]["user_instruction"], original, image_size=tuple(actual["image_size"]),
        coordinate_system=actual["coordinate_system"], decision_schema=VisualDecision.model_json_schema(),
    )
    assert message_builder[1] == regenerated[1]
    assert compatible_messages(message_builder) == outbound["messages"]
    assert attempt["transport_two_images"] and attempt["grounded"]
    worker = next(step for step in attempt["parsed_json"]["steps"] if step["step_id"] == "step-02")
    assert worker["skill"] == "MOVE_ABOVE" and worker["timeout_ms"] == 5000
    assert worker["expected_duration_ms"] == 2000
    assert attempt["parsed_json"]["steps"][0]["skill"] == "HOME"
    choice = VisualDecision.model_validate_json(inbound["choices"][0]["message"]["content"], strict=True)
    locate = lambda point: model_to_observation_pixel(
        point, original, image_size=tuple(actual["image_size"]),
        coordinate_system=actual["coordinate_system"],
    )
    assert locate(choice.target_pixel) == CENTER and locate(choice.destination_pixel) == (132, 73)
    index = CORRUPTED_NEIGHBOR[1] * original.width + CORRUPTED_NEIGHBOR[0]
    depth = bytearray((ORIGINAL / "depth.f32").read_bytes())
    mask = bytearray((ORIGINAL / "valid_mask.u8").read_bytes())
    recorded_depth = bytes(depth[index * 4:index * 4 + 4])
    recorded_mask = mask[index]
    assert struct.unpack("<f", recorded_depth)[0] > 0 and recorded_mask > 0
    struct.pack_into("<f", depth, index * 4, 0.0)
    mask[index] = 0
    derived = RGBDObservation.model_validate(original.model_dump() | {
        "depth_float32_base64": base64.b64encode(depth).decode(),
        "valid_mask_base64": base64.b64encode(mask).decode(),
        "checksum_sha256": "",
    })
    assert derived.rgb_png_base64 == original.rgb_png_base64
    assert derived.captured_at == original.captured_at and derived.episode_id == original.episode_id
    assert derived.frame_id == original.frame_id and derived.observation_id == original.observation_id
    assert derived.checksum_sha256 != original.checksum_sha256
    # Private blind inputs contain neither instance IDs nor the arm labels.
    blind = {
        "settings": actual,
        "instruction": attempt["parsed_json"]["user_instruction"],
        "messages": message_builder,
        "response": inbound,
        "original_latency_ms": attempt["wall_latency_ms"],
        "observations": {
            "fixed-native-00": original.model_dump(mode="json"),
            "fixed-native-01": derived.model_dump(mode="json"),
        },
    }
    write(output / "blind-input.json", blind)
    with (output / "blind-seal.sha256").open("x") as seal:
        seal.write(digest(output / "blind-input.json") + "\n")
    write(output / "registration.json", {
        "source_sha256": {name: digest(ORIGINAL / name) for name in (
            "rgb.png", "depth.f32", "valid_mask.u8", "observation.json", "request.raw",
            "response.raw", "attempt.json",
        )},
        "same_real_exposure": True, "parent_checksum_sha256": original.checksum_sha256,
        "derived_checksum_sha256": derived.checksum_sha256, "blind_input_sha256": digest(output / "blind-input.json"),
        "candidate": {"step_id": worker["step_id"], "skill": worker["skill"],
                      "expected_duration_ms": worker["expected_duration_ms"], "timeout_ms": worker["timeout_ms"]},
        "derivation": {"pixel_xy": list(CORRUPTED_NEIGHBOR), "removed_depth_f32_le": recorded_depth.hex(),
                       "inserted_depth_f32_le": "00000000", "removed_mask": recorded_mask, "inserted_mask": 0},
    })


def offline_not_allowed(*_args, **_kwargs):
    raise AssertionError("network must not run in an archived gate readback")


def verified_blind_input(registration, expected):
    payload = registration / "blind-input.json"
    seal = registration / "blind-seal.sha256"
    assert seal.read_bytes() == expected.encode("ascii") + b"\n"
    assert len(expected) == 64 and all(character in "0123456789abcdef" for character in expected)
    assert digest(payload) == expected
    return payload


def replay(registration, output, expected):
    payload = verified_blind_input(registration, expected)
    raw = read(payload)
    settings = raw["settings"]
    adapter = RGBDPlannerAdapter(
        base_url="https://api.openai.com", model=settings["model"], provider=settings["provider"],
        chat_path=settings["chat_path"], allow_paid=False,
    )
    results = {}
    with patch.object(adapter, "_post", offline_not_allowed), patch.object(adapter, "_get", offline_not_allowed):
        for case, source in raw["observations"].items():
            obs = RGBDObservation.model_validate(source)
            request = InitialPlanningRequest(
                request_id="cloud-role-probe-00",
                user_instruction=raw["instruction"],
                observation=obs,
                scene=SceneSummary(scene_version=1, updated_at=obs.captured_at),
            )
            draft = adapter._ground_response(
                request, raw["response"], raw["original_latency_ms"], obs, raw["messages"],
                tuple(settings["image_size"]), settings["coordinate_system"], settings["grasp_profile"],
            )
            parsed = draft.parsed_json
            assert not draft.parse_error and parsed is not None
            results[case] = {
                "observation_checksum_sha256": obs.checksum_sha256,
                "grounding_status": parsed.get("_sentinel", "PARSED"),
                "grounding_reason": parsed.get("_reason"),
                "grounded_steps": [step["step_id"] for step in parsed.get("steps", [])],
                "resolved_grasp_tcp_m": draft.observation_evidence.get("resolved_top_grasp_tcp"),
                "original_pixel_xy": draft.observation_evidence.get("original_pixel_target"),
                "prompt_hash": draft.observation_evidence["prompt_hash"],
                "native_commit": "NOT_REACHED",
            }
    write(output / "gate-replay.json", {"scope": "ARCHIVED_COMPONENT", "cases": results})


def score(registration, blind_a, blind_b, output):
    receipt = read(registration / "registration.json")
    a, b = (directory / "gate-replay.json" for directory in (blind_a, blind_b))
    assert a.read_bytes() == b.read_bytes()
    results = read(a)["cases"]
    clean, damaged = (results["fixed-native-00"], results["fixed-native-01"])
    assert clean["grounding_status"] == "PARSED" and clean["resolved_grasp_tcp_m"] is not None
    assert damaged["grounding_status"] == "REQUEST_MORE_OBSERVATION"
    assert damaged["grounding_reason"] == "top grasp patch contains invalid metric depth"
    assert clean["original_pixel_xy"] == damaged["original_pixel_xy"] == list(CENTER)
    assert clean["prompt_hash"] == damaged["prompt_hash"]
    expected = read(ORIGINAL / "attempt.json")["observation_evidence"]
    assert clean["resolved_grasp_tcp_m"] == expected["resolved_top_grasp_tcp"]
    assert clean["prompt_hash"] == expected["prompt_hash"]
    observations = read(verified_blind_input(registration, receipt["blind_input_sha256"]))["observations"]
    values = [RGBDObservation.model_validate(o) for o in observations.values()]
    depth_before, depth_after = [base64.b64decode(item.depth_float32_base64) for item in values]
    mask_before, mask_after = [item.valid_mask_bytes() for item in values]
    index = CORRUPTED_NEIGHBOR[1] * values[0].width + CORRUPTED_NEIGHBOR[0]
    assert set(i // 4 for i, (x, y) in enumerate(zip(depth_before, depth_after, strict=True)) if x != y) == {index}
    assert [i for i, (x, y) in enumerate(zip(mask_before, mask_after, strict=True)) if x != y] == [index]
    assert len(depth_before) == 320 * 240 * 4
    assert values[0].world_point(CENTER) == values[1].world_point(CENTER)
    write(output / "summary.json", {
        "scope": "ARCHIVED_REAL_RGBD_GROUNDING_REPLAY", "source": receipt["source_sha256"],
        "independent_exposures": 1, "derived_depth_cases": 1, "cold_runs_match": True,
        "cold_sha256": digest(a), "original_cloud_requests_reused": 1, "new_requests": 0,
        "changed_depth_pixels": 1, "changed_mask_pixels": 1, "preserved_center_pixel": list(CENTER),
        "corrupted_neighbor": list(CORRUPTED_NEIGHBOR), "actual_primitive_dispatches": 0,
        "home_executed": False, "formal_g3_added": 0,
        "blind_methods": {"B3": "NOT_REACHED", "JOINT": "NOT_REACHED"},
        "clean": clean, "damaged": damaged,
    })



def worker_preflight(registration, output):
    from cloud_edge_robot_arm.datasets.rgbd.models import SceneSpec
    from cloud_edge_robot_arm.research.pilot_worker import compile_pilot_scene
    from cloud_edge_robot_arm.simulation.config import SimulatorConfig

    current_record = CACHE / "b0-vector-depth-worker-admission-01/registration.json"
    assert digest(current_record) == "acaa1547e2acb5e54ccae5a9887ad31a93755a4656260af7459c3c1a89139a2d"
    source = SceneSpec.model_validate(read(current_record)["scene"])
    marked_family = "1e95054dc74e1c8ff51042290450b5e01e7410dd653870c553f056892efca140"
    candidate = SceneSpec.from_parameters(source.scene_parameters, marked_family, source.seed)
    config = SimulatorConfig()
    current_asset = (ROOT / config.model_path).resolve(strict=True)
    assert digest(current_asset) == source.asset_family_hash
    xml, _ = compile_pilot_scene(source, config)
    try:
        compile_pilot_scene(candidate, config)
    except ValueError as refused:
        assert str(refused) == "pilot scene asset family differs from calibrated asset"
        reason = str(refused)
    else:
        raise AssertionError("marked pilot asset unexpectedly passed source admission")
    write(output / "summary.json", {
        "scope": "CURRENT_PRODUCTION_SCENE_COMPILER_PREFLIGHT",
        "baseline_compiled_xml_sha256": digest_bytes(xml.encode()),
        "requested_marked_family_sha256": marked_family,
        "current_pilot_asset_sha256": digest(current_asset),
        "registration_sha256": digest(registration / "registration.json"),
        "marked_worker_preflight": "REFUSED", "reason": reason,
        "worker_jobs_created": 0, "physical_steps": 0, "new_model_requests": 0,
        "native_commits": 0, "formal_g3_added": 0,
    })


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest="mode", required=True)
    start = modes.add_parser("register")
    start.add_argument("--source", required=True, type=Path)
    for name in ("replay", "score", "worker-preflight"):
        mode = modes.add_parser(name)
        mode.add_argument("--registration", required=True, type=Path)
        if name == "replay":
            mode.add_argument("--expected-blind-sha256", required=True)
        if name == "score":
            mode.add_argument("--blind-a", required=True, type=Path)
            mode.add_argument("--blind-b", required=True, type=Path)
        if name == "worker-preflight":
            mode.add_argument("--deny-network", action="store_true", required=True)
    for mode in modes.choices.values():
        mode.add_argument("--out", required=True, type=Path)
    args = cli.parse_args()
    def deny_network(event, _args):
        if event.startswith("socket."):
            raise PermissionError("this archived validation must not use network sockets")

    sys.addaudithook(deny_network)
    pins = None if args.mode == "replay" else check_pins()
    if args.mode == "register":
        assert args.source.resolve() == ORIGINAL
        private_directory(PRIVATE).mkdir(mode=0o700)
        register(private_directory(args.out, create=True))
    else:
        origin = private_directory(args.registration)
        assert origin == PRIVATE / "registration"
        output = private_directory(args.out, create=True)
        if args.mode == "replay":
            replay(origin, output, args.expected_blind_sha256)
        elif args.mode == "score":
            score(origin, private_directory(args.blind_a), private_directory(args.blind_b), output)
        else:
            worker_preflight(origin, output)
    print(json.dumps({"pinned_inputs": pins, "completed": args.mode}))


if __name__ == "__main__":
    main()
