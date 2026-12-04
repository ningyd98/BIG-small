"""Verify held-arm parsing, unchanged tail, and billing admission without simulator or network."""

import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_held_pair as runner


def proposal(arm):
    return runner.VisualRepairIntent.model_validate({
        "schema_version": "role.visual-repair-intent.v1",
        "binding_hash": "a" * 64,
        "replacements": [
            {"step_id": name, "skill": runner.SKILLS[name], "target_pixel": None,
             "destination_pixel": None if name == "lift" else [320, 240]}
            for name in runner.ARM_STEPS[arm]
        ],
    })


def test_old_parser_cannot_accept_single_local_lift():
    intent = proposal("LOCAL")
    with pytest.raises(runner.PairRefusal, match="COMMITTED_PREFIX_OR_WINDOW_CHANGED"):
        runner.held_run.parse_proposals(intent, "a" * 64)
    assert tuple(runner.proposals_for(intent, "a" * 64, "LOCAL")) == ("lift",)


@pytest.mark.parametrize("change", ["full", "order", "grasp", "wrong_binding"])
def test_local_rejects_out_of_scope_or_bad_binding(change):
    source = proposal("B4").model_dump(mode="json")
    if change != "full":
        source["replacements"] = source["replacements"][:1]
    if change == "order":
        source["replacements"].insert(0, {"step_id": "place", "skill": "PLACE", "target_pixel": None,
                                         "destination_pixel": [300, 222]})
    if change == "grasp":
        source["replacements"][0].update(step_id="grasp", skill="GRASP")
    if change == "wrong_binding":
        source["binding_hash"] = "b" * 64
    intent = runner.VisualRepairIntent.model_validate(source)
    with pytest.raises(runner.PairRefusal):
        runner.proposals_for(intent, "a" * 64, "LOCAL")


def task_steps():
    return [runner.pair.TaskStep(step_id=name, skill=skill, timeout_ms=6000, expected_duration_ms=4000, retry_limit=0)
            for name, skill in zip((*runner.PREFIX, *runner.SUFFIX),
                                  ("MOVE_ABOVE", "APPROACH", "GRASP", *runner.SKILLS.values()),
                                  strict=True)]


def test_current_step_merge_preserves_three_later_steps():
    steps = task_steps()
    validator = runner.ReplanMergeValidator()
    parameters = dict(active_steps=steps, replacement_steps=[steps[3]], failed_step_id="lift",
                      completed_step_ids=list(runner.PREFIX))
    old = validator.merge_steps(scope=runner.SCOPES["B4"], **parameters)
    assert len(old) == 4
    with pytest.raises(runner.PairRefusal, match="MERGED_TAIL_LOST"):
        runner.verify_merge_steps(steps, old, "LOCAL")
    actual = validator.merge_steps(scope=runner.SCOPES["LOCAL"], **parameters)
    runner.verify_merge_steps(steps, actual, "LOCAL")
    actual[-1] = actual[-1].model_copy(update={"timeout_ms": 5999})
    with pytest.raises(runner.PairRefusal, match="PRESERVED_STEP_MODIFIED"):
        runner.verify_merge_steps(steps, actual, "LOCAL")


@pytest.mark.parametrize("field", ["images", "validity", "current_physics"])
def test_predispatch_wrong_rgb_depth_or_physics_refuses(field):
    original = {"images": {"request/depth.f32": "a"}, "validity": "b", "current_physics": [0.0, 1.0]}
    runner.matching_checkpoint(original, [original])
    with pytest.raises(runner.PairRefusal, match="PAIR_PREDISPATCH_EVIDENCE_MISMATCH"):
        runner.matching_checkpoint(original | {field: "different"}, [original])


@pytest.mark.parametrize(("cloud", "local"),
                         [(10.01, 1.0), (1.0, 5.01)])
def test_expired_cloud_or_recaptured_frame_refuses(cloud, local):
    now = datetime.now(UTC)
    with pytest.raises(runner.PairRefusal):
        runner.held_run.check_age(now - timedelta(seconds=cloud), now - timedelta(seconds=local), now)


def test_claim_order_total_and_repeat(tmp_path):
    frame = SimpleNamespace(episode_id="test")
    with pytest.raises(runner.PairRefusal, match="PAIR_REQUEST_ORDER"):
        runner.reserve_claim(tmp_path, frame, "a" * 64, "B4")
    runner.reserve_claim(tmp_path, frame, "a" * 64, "LOCAL")
    with pytest.raises(runner.PairRefusal, match="PAIR_REQUEST_ORDER"):
        runner.reserve_claim(tmp_path, frame, "a" * 64, "LOCAL")
    runner.reserve_claim(tmp_path, frame, "b" * 64, "B4")
    with pytest.raises(runner.PairRefusal, match="PAIR_BUDGET_EXHAUSTED"):
        runner.reserve_claim(tmp_path, frame, "b" * 64, "B4")
    assert {path.name for path in tmp_path.iterdir()} == {"LOCAL.claim", "B4.claim"}


def test_old_source_digest_and_output_alias_refuse(tmp_path, monkeypatch):
    source = runner.ROOT / "src/cloud_edge_robot_arm/vision/execution.py"
    expected = runner.read(runner.SUPPLEMENT)["historical_16_sha256"]
    old = expected[str(source.relative_to(runner.ROOT))]
    with pytest.raises(runner.PairRefusal, match="PINNED_INPUT_CHANGED"):
        runner.check_pins({str(source.relative_to(runner.ROOT)): old})
    monkeypatch.setattr(runner, "PRIVATE", tmp_path)
    alias = tmp_path / "alias"
    alias.symlink_to(tmp_path)
    with pytest.raises(runner.PairRefusal, match="PAIR_OUTPUT_PATH_UNSAFE"):
        runner.checked_private(alias / "raw", absent=True)


def test_unordered_policy_repr_normalizes_without_relaxing_constraints():
    import copy
    import json

    shield = runner.pair.research_safety_shield()
    original = {"error": {"details": {
        "policy_hash": shield.config.policy_hash, "policy_version": shield.config.policy_version,
    }}}
    first = runner.shield_witness(shield, original)
    alternate = copy.deepcopy(first)
    decoded = json.loads(alternate["preimage"])
    decoded["hard"]["low_height_exception_skills"] = (
        "frozenset({'RELEASE', 'PLACE', 'GRASP', 'APPROACH'})"
    )
    alternate["preimage"] = runner.canonical(decoded)
    alternate["policy_hash"] = runner.pair.sha(alternate["preimage"].encode())[:16]
    second = copy.deepcopy(original)
    second["error"]["details"]["policy_hash"] = alternate["policy_hash"]
    assert runner.normalized_fault(original, first) == runner.normalized_fault(second, alternate)
    for category, name, value in (
        ("hard", "max_reach_m", 0.12),
        ("hard", "command_ttl_ms", 9999),
        ("merged", "max_joint_velocity", 0.9),
        ("policy", "scene_staleness_ms", 1),
    ):
        edited = copy.deepcopy(first)
        edited["semantic"][category][name] = value
        with pytest.raises(runner.PairRefusal, match="PAIR_SHIELD_POLICY_DRIFT"):
            runner.normalized_fault(original, edited)
    with pytest.raises(runner.PairRefusal, match="PAIR_SHIELD_REFUSAL_NOT_BOUND"):
        runner.normalized_fault(original, first | {"preimage": "{}"})


@pytest.mark.parametrize("condition", ["more_software", "hardware", "wrong_display", "wrong_renderer"])
def test_egl_drift_blocks_before_native_capture(monkeypatch, condition):
    fingerprint = runner.verify_egl_qualification()
    qualified = fingerprint["device"]
    choices = [dict(qualified)]
    device = dict(qualified)
    current = dict(fingerprint)
    if condition == "more_software":
        choices.append(qualified | {"ordinal": 1})
    if condition == "hardware":
        device["software"] = False
    if condition == "wrong_display":
        current["device"] = qualified | {"ordinal": 1}
    if condition == "wrong_renderer":
        current["renderer"] = "NVIDIA"
    monkeypatch.setattr(runner.held_run.egl_probe, "devices", lambda: (choices, []))
    monkeypatch.setattr(runner.held_run.egl_probe, "selected_software", lambda: (device, None))
    monkeypatch.setattr(runner.held_run.egl_probe, "minimal_context", lambda: current)
    with pytest.raises(runner.PairRefusal, match="PAIR_EGL_DEVICE_NOT_QUALIFIED"):
        runner.verify_live_egl(fingerprint)


@pytest.mark.parametrize("arm", ["LOCAL", "B4"])
def test_real_builder_to_exact_http_images(arm):
    import copy
    import read_prefix

    request_frame = read_prefix.frame(runner.RETIRED_ROOT / "preflight/LOCAL/raw/request")
    built, _ = runner.wire_messages(request_frame, "a" * 64, arm, (320, 240), "normalized_1000")
    before = copy.deepcopy(built)
    with pytest.raises(runner.PairRefusal, match="PAIR_HTTP_MIXED_IMAGE_REPRESENTATION"):
        runner.image_parts(built)
    intended = runner.expected_wire_images(built)
    actual = runner.compatible_messages(built)
    assert built == before and len(intended) == 2
    runner.verify_wire_images(actual, intended)
    assert [part["image_url"]["url"] for part in actual[1]["content"][1:]] == [
        runner.PNG_DATA_PREFIX + image for image in built[1]["images"]
    ]
    for mode in ("missing", "swapped", "extra", "mime", "byte", "nonuser", "mixed"):
        wrong = copy.deepcopy(actual)
        if mode == "missing":
            wrong[1]["content"].pop()
        if mode == "swapped":
            wrong[1]["content"][1:] = list(reversed(wrong[1]["content"][1:]))
        if mode == "extra":
            wrong[1]["content"].append(wrong[1]["content"][1])
        if mode == "mime":
            wrong[1]["content"][1]["image_url"]["url"] = intended[0].replace("image/png", "image/gif")
        if mode == "byte":
            part = wrong[1]["content"][1]["image_url"]
            part["url"] = intended[0][:50] + ("A" if intended[0][50] != "A" else "B") + intended[0][51:]
        if mode == "nonuser":
            wrong[1]["role"] = "system"
        if mode == "mixed":
            wrong[1]["images"] = built[1]["images"]
        with pytest.raises((ValueError, runner.PairRefusal)):
            runner.verify_wire_images(wrong, intended)


def test_prior_real_wire_body_has_two_images():
    actual = runner.read(runner.held_run.PRIVATE / "paid-egl-02/raw/cloud-request.body")
    assert len(runner.image_parts(actual["messages"])) == 2
