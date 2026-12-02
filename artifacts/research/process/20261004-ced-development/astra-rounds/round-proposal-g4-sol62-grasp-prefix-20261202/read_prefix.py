"""Independently score the retained prefix, transport and terminal physics."""

import base64
import io
import json
import sys
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
PAIR = HERE.parent / "round-proposal-g4-paired-development-20261201"
sys.path[:0] = [str(HERE), str(PAIR), str(ROOT / "src"), str(ROOT)]
import read_pair as audit  # noqa: E402
from run_prefix import (  # noqa: E402
    EGL_PLAN,
    PREFIX,
    PRIVATE,
    SUFFIX,
    check_age,
    pair,
    parse_proposals,
)

read, check, sha = audit.read, audit.check, audit.sha
assert Path(audit.__file__).resolve() == PAIR / "read_pair.py"
assert Path(sys.modules["run_prefix"].__file__).resolve() == HERE / "run_prefix.py"


def verify_committed(events, committed, episode):
    first_fault = next((i for i, row in enumerate(events) if row["stage"] == "FAULT"), None)
    check(first_fault is not None, "missing original fault boundary")
    prefix = [
        row
        for row in events[:first_fault]
        if row["stage"] == "ATTEMPT" and row["success"] and row["action"] is not None
    ]
    check(tuple(row["step_id"] for row in prefix) == PREFIX, "original prefix order differs")
    check(
        set(committed) == set(PREFIX) and len(committed) == len(PREFIX), "committed prefix differs"
    )
    for row in prefix:
        name = row["step_id"]
        wrapped = {"stage", "step", "sim_time_s", "wall_since_fault_s", "utc"}
        receipt = {key: value for key, value in row.items() if key not in wrapped}
        check(
            committed[name] == {"receipt": receipt, "effect": f"{episode}/{name}"},
            "committed effect or receipt changed",
        )


def frame(directory):
    receipt = audit.image_receipt(directory)
    fields = {
        key: value for key, value in receipt.items() if key in pair.RGBDObservation.model_fields
    }
    return pair.RGBDObservation.model_validate(
        fields
        | {
            "rgb_png_base64": base64.b64encode((directory / "rgb.png").read_bytes()).decode(),
            "depth_float32_base64": base64.b64encode(
                (directory / "depth.f32").read_bytes()
            ).decode(),
        }
    )


def read_wire(directory, result, binding, request_frame):
    wire_path = directory / "wire.json"
    if not wire_path.exists():
        check(not result["requests"], "request ledger exists without a transport receipt")
        return None
    records = read(wire_path)
    decoded = {}
    for phase, record in records.items():
        check(phase in {"REQUEST", "RESPONSE"}, "unexpected transport phase")
        raw = (directory / f"cloud-{phase.lower()}.body").read_bytes()
        check(len(raw) == record["bytes"] and sha(raw) == record["sha256"], "wire digest differs")
        decoded[phase] = json.loads(raw)
    request = decoded["REQUEST"]
    messages = request["messages"]
    images = [
        part["image_url"]["url"]
        for message in messages
        if isinstance(message["content"], list)
        for part in message["content"]
        if part.get("type") == "image_url"
    ]
    check(
        request["model"] == "gpt-6.2-sol"
        and request["reasoning_effort"] == "low"
        and request["max_completion_tokens"] == 4096
        and binding["digest"] in json.dumps(messages)
        and request_frame.checksum_sha256 in json.dumps(messages)
        and [
            Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1], validate=True))).size
            for url in images
        ]
        == [(320, 240), (320, 240)],
        "request model, binding, RGB-D or budget changed",
    )
    response = decoded.get("RESPONSE")
    counts = {
        "transmitted": records["REQUEST"]["bytes"],
        "received": None,
        "tokens": None,
        "monetary_cost": None,
    }
    if response is not None:
        counts["received"] = records["RESPONSE"]["bytes"]
        counts["tokens"] = response.get("usage")
        if (directory / "intent.json").is_file():
            claim = audit.check_ledger(result["requests"], records, "REPLANNER")
            intent = pair.parse_intent(response)
            check(
                intent.model_dump(mode="json") == read(directory / "intent.json"),
                "saved intent changed",
            )
            counts["monetary_cost"] = claim.monetary_cost
    return counts


def verify(directory):
    events = read(directory / "events.json")
    commands = read(directory / "commands.json")
    result = read(directory / "result.json")
    egl_fingerprint = read(directory / "egl-context.json")
    check(
        egl_fingerprint == read(PRIVATE / "egl-diagnostic/escalated-context.json")
        and egl_fingerprint["device"]["software"]
        and "llvmpipe" in egl_fingerprint["renderer"].lower(),
        "capture EGL device was not the qualified software context",
    )
    samples = [audit.read_sample(row) for row in read(directory / "physics.json")]
    clocks = read(directory / "clocks.json")
    criteria = audit.CompletionCriteria(object_id="object", target_region_id="target_region")
    check(
        [sample.physics_step for sample in samples] == list(range(len(samples))),
        "missing physics steps",
    )
    check(
        len(clocks["wall_s"]) == len(clocks["peak_joint_speed_rad_s"]) == len(samples),
        "missing clock rows",
    )
    check(
        all(row["episode_id"] == result["episode_id"] for row in commands)
        and [row["command_seq"] for row in commands] == list(range(1, 1 + len(commands))),
        "command identity or order changed",
    )
    outcome = audit.evaluate_evidence(
        samples, criteria, evaluation_start_step=result["fault_start_step"]
    )
    check(
        json.dumps(asdict(outcome), sort_keys=True)
        == json.dumps(result["physical"], sort_keys=True),
        "independent physical evaluator disagrees",
    )
    attempts = [row for row in events if row["stage"] == "ATTEMPT"]
    faults = [row for row in events if row["stage"] == "FAULT"]
    grasp_closes = [
        i
        for i, row in enumerate(commands)
        if row["type"] == "gripper" and row["target_open"] is False
    ]
    executed = [row["step_id"] for row in attempts if row["action"] is not None]
    check(
        len(grasp_closes) <= 1 and executed.count("grasp") <= 1,
        "grasp repeated at controller boundary",
    )
    held_windows = [
        row for row in events if row["stage"] in {"HELD_BEFORE_FAULT", "HELD_AFTER_FAULT"}
    ]
    for window in held_windows:
        a, b = window["first_step"], window["last_step"]
        check(
            samples[b].sim_time_s - samples[a].sim_time_s >= 0.1 - 1e-8
            and all(
                row.left_finger_contact and row.right_finger_contact and not row.gripper_open
                for row in samples[a : b + 1]
            )
            and max(clocks["peak_joint_speed_rad_s"][a : b + 1]) <= 0.02,
            "verified hold window invalid",
        )
    source_bound = False
    first_placed = None
    approved = None
    wire = None
    if faults:
        check(
            len(faults) == 1
            and faults[0]["step"] == result["fault_start_step"]
            and tuple(executed[:3]) == PREFIX,
            "fault does not follow the committed prefix",
        )
        rejected = [row for row in attempts if row["action"] is None and row["step_id"] == "lift"]
        check(
            len(rejected) == 1
            and rejected[0]["error_code"] == "SAFETY_PAUSE_REQUESTED"
            and rejected[0]["error"]["details"]["reason_code"] == "SCENE_MISSING"
            and rejected[0]["command_index_before"] == rejected[0]["command_index_after"],
            "missing independently observed pre-dispatch refusal",
        )
        grasp = next(row for row in attempts if row["step_id"] == "grasp")
        check(
            len(grasp_closes) == 1
            and grasp["command_index_before"] <= grasp_closes[0] < grasp["command_index_after"],
            "gripper close does not belong to the committed grasp",
        )
        if (directory / "binding.json").is_file():
            binding = read(directory / "binding.json")
            request = frame(directory / "request")
            check(
                pair.digest(binding["bound"]) == binding["digest"]
                and tuple(binding["bound"]["window"]["replace_step_ids"]) == SUFFIX
                and request.checksum_sha256 == binding["bound"]["frame"]["checksum_sha256"],
                "original cloud input differs from approved prefix/window",
            )
            verify_committed(events, binding["bound"]["committed"], result["episode_id"])
            checkpoint = read(directory / "checkpoint.json")
            before_contract = read(directory / "contract-before.json")
            window = binding["bound"]["window"]
            check(
                pair.digest(checkpoint) == binding["bound"]["checkpoint_sha256"]
                and pair.digest(before_contract) == binding["bound"]["active_contract_sha256"]
                and tuple(checkpoint["completed_step_ids"]) == PREFIX
                and tuple(checkpoint["pending_step_ids"]) == SUFFIX
                and tuple(window["preserved_step_ids"]) == PREFIX
                and window["first_affected_step_id"] == "lift"
                and window["expected_plan_version"] == before_contract["plan_version"]
                and window["expected_command_seq"] == before_contract["command_seq"],
                "checkpoint or repair window changed",
            )
            source_bound = True
            if result["live"]:
                wire = read_wire(directory, result, binding, request)
            else:
                check(
                    not result["requests"] and not (directory / "wire.json").exists(),
                    "preflight sent a request",
                )
            dispatched_lift = next(
                (row for row in attempts if row["step_id"] == "lift" and row["action"]), None
            )
            if dispatched_lift:
                merged = read(directory / "merged.json")
                check(
                    tuple(step["step_id"] for step in merged["steps"]) == (*PREFIX, *SUFFIX)
                    and merged["steps"][:3] == before_contract["steps"][:3],
                    "completed steps changed at merge",
                )
                local = frame(directory / "local-review")
                check(
                    request.observation_id != local.observation_id
                    and request.episode_id == local.episode_id,
                    "local review did not recapture the same episode",
                )
                boundary = datetime.fromisoformat(dispatched_lift["dispatch_boundary_utc"])
                check_age(request.captured_at, local.captured_at, boundary)
                approved = (boundary - request.captured_at).total_seconds()
                intent = pair.VisualRepairIntent.model_validate(read(directory / "intent.json"))
                check(
                    tuple(parse_proposals(intent, binding["digest"])) == SUFFIX,
                    "intent differs from approved suffix",
                )
                first_placed = audit.first_placed_index(
                    samples, criteria, result["fault_start_step"]
                )
    if first_placed is not None:
        check(
            clocks["wall_s"][first_placed] <= 60
            and tuple(executed) == (*PREFIX, *SUFFIX)
            and outcome.success
            and outcome.safety_assessment == "SCOPED_NO_VIOLATION",
            "terminal recovery exceeded its physical or deadline scope",
        )
    passed = bool(
        first_placed is not None
        and source_bound
        and len(held_windows) == 2
        and result["refusal"] is None
    )
    files = {
        path.relative_to(directory).as_posix(): sha(path.read_bytes())
        for path in sorted(directory.rglob("*"))
        if path.is_file()
    }
    return {
        "preflight_pass": passed and not result["live"],
        "live": result["live"],
        "formal_g4_added": 0,
        "requests": len(result["requests"]),
        "wire": wire,
        "actual_steps": executed,
        "actual_gripper_close_dispatches": len(grasp_closes),
        "final_center_xyz_m": samples[-1].object_position_m,
        "physical": asdict(outcome),
        "local_refusal": result["refusal"],
        "cloud_frame_age_at_first_recovery_dispatch_s": approved,
        "fault_to_first_placed_wall_s": clocks["wall_s"][first_placed]
        if first_placed is not None
        else None,
        "runner_sha256": sha((HERE / "run_prefix.py").read_bytes()),
        "plan_sha256": sha((HERE / "plan.json").read_bytes()),
        "egl_fingerprint": egl_fingerprint,
        "egl_probe_sha256": sha((HERE / "egl_probe.py").read_bytes()),
        "egl_plan_sha256": sha(EGL_PLAN.read_bytes()),
        "raw_sha256": files,
    }


if __name__ == "__main__":
    source, output = map(Path, sys.argv[1:])
    with output.open("x") as stream:
        json.dump(verify(source), stream, sort_keys=True, indent=2)
        stream.write("\n")
