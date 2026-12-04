"""The registered Workbench PLAN contract keeps the original eight-step proposal."""

import json
from datetime import datetime

import pytest

from cloud_edge_robot_arm.cloud.planning.models import InitialPlanningRequest
from cloud_edge_robot_arm.contracts.models import RobotState
from cloud_edge_robot_arm.repositories.event_autonomy.visual_bootstrap import (
    _lease,
    compile_bootstrap_original_plan,
)
from cloud_edge_robot_arm.vision.planner import RGBDPlannerAdapter, VisualDecision
from cloud_edge_robot_arm.vision.worker_owner import _POST, _PRE
from tests.test_operational_windows import captured, exercise
from tests.test_visual_worker_runtime import frame
from tests.test_workbench_plan_reply_age import ten_seconds_on_enqueued_job  # noqa: F401

SKILLS = (
    "MOVE_ABOVE",
    "APPROACH",
    "GRASP",
    "LIFT",
    "MOVE_TO_REGION",
    "PLACE",
    "RELEASE",
    "RETREAT",
)


def feed_plan(monkeypatch, instruction, observation, skills, *, registered=True):
    request = InitialPlanningRequest(
        request_id="registered-workbench-software-only",
        user_instruction=instruction,
        observation=observation,
    )
    request._workbench_registered_skills = registered
    payload = {
        "target_pixel": [0, 0] if skills else None,
        "destination_pixel": [0, 0] if skills else None,
        "reported_confidence": 1.0 if skills else 0.0,
        "target_label": "red block",
        "skills": skills,
        "reason": "" if skills else "target is not visible",
    }
    raw = json.dumps(payload)
    planner = RGBDPlannerAdapter()
    boundary = {}

    def receive(messages, schema):
        boundary.update(messages=messages, schema=schema)
        return {"message": {"content": raw}}

    monkeypatch.setattr(planner, "_request_visual", receive)
    return planner.plan(request), boundary, raw


def test_workbench_message_and_schema_allow_only_the_registered_sequence(monkeypatch):
    observation = frame()
    _, registered, _ = feed_plan(monkeypatch, "red block to green", observation, SKILLS)
    _, legacy, _ = feed_plan(
        monkeypatch, "red block to green", observation, SKILLS, registered=False
    )
    system = registered["messages"][0]["content"]
    assert "HOME" not in system
    assert json.dumps(list(SKILLS), separators=(",", ":")) in system
    assert registered["messages"][1] == legacy["messages"][1]
    possibilities = registered["schema"]["properties"]["skills"]["anyOf"]
    assert possibilities[0]["maxItems"] == 0
    assert [field["const"] for field in possibilities[1]["prefixItems"]] == list(SKILLS)
    assert possibilities[1]["items"] is False
    assert legacy["schema"] == VisualDecision.model_json_schema()
    assert "HOME" in legacy["messages"][0]["content"]
    assert set(SKILLS) == _PRE.keys() == _POST.keys()


@pytest.mark.parametrize(
    "skills",
    [
        ("HOME", *SKILLS, "HOME"),
        (SKILLS[1], SKILLS[0], *SKILLS[2:]),
        (SKILLS[0], *SKILLS),
        SKILLS[:-1],
        (*SKILLS, "CLOSE_GRIPPER"),
    ],
)
def test_workbench_rejects_changed_sequences_and_preserves_the_raw_reply(monkeypatch, skills):
    proposal, _, raw = feed_plan(monkeypatch, "red block to green", frame(), skills)
    assert proposal.raw_text == raw
    assert proposal.parse_error is not None
    assert proposal.parsed_json is None


def test_public_draft_cannot_select_the_registered_workbench_profile():
    payload = {"request_id": "public", "user_instruction": "move the red block"}
    original = InitialPlanningRequest.model_validate(payload)
    submitted = InitialPlanningRequest.model_validate(
        original.model_dump(mode="json") | {"_workbench_registered_skills": True}
    )
    assert not submitted._workbench_registered_skills
    assert submitted.model_dump(mode="json") == original.model_dump(mode="json")


def test_workbench_empty_uncertain_skills_stay_a_reobservation(monkeypatch):
    proposal, _, _ = feed_plan(monkeypatch, "red block to green", frame(), [])
    assert proposal.parsed_json["_sentinel"] == "REQUEST_MORE_OBSERVATION"


@pytest.mark.usefixtures("ten_seconds_on_enqueued_job")
def test_workbench_registered_proposal_compiles_without_changing_its_steps(monkeypatch, tmp_path):
    def run(module, runtime, counter, *args):
        observation = captured(runtime)
        robot = RobotState(connected=True)
        claim = runtime.reserve_plan(robot)
        definition = runtime.bootstrap.definition
        proposal, _, _ = feed_plan(monkeypatch, definition.user_instruction, observation, SKILLS)
        assert proposal.parse_error is None and proposal.parsed_json
        proposal.observation_evidence.update(
            model_snapshot_hash=definition.model_snapshot_hash,
            role_bundle_hash=definition.role_bundle_hash,
        )
        counter.now = 6_000_000_000
        runtime.complete_plan(claim, proposal, robot)
        after = runtime.bootstrap
        receipt = after.to_payload()["history"][-1]
        original = compile_bootstrap_original_plan(
            after,
            current_lease=_lease(receipt["request"]["current_lease"]),
            plan_id="workbench-registered-skills-software-only",
            robot_id="sim-arm-1",
            registered_at=datetime.fromisoformat(receipt["committed_at"]),
        )
        assert [step.skill.value for step in original.contract.steps] == list(SKILLS)
        assert len(original.requirements) == len(SKILLS)
        assert all(value.ordinary_ttl_s == 5 for value in original.requirements.values())
        assert module._check_observation(observation, "grounding") is False

    exercise(monkeypatch, tmp_path, run)
