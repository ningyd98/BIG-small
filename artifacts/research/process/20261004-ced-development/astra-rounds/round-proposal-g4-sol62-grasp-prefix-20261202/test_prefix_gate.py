import json
from datetime import UTC, datetime, timedelta

import egl_probe
import pytest
from read_prefix import verify_committed
from run_prefix import (
    PREFIX,
    SUFFIX,
    PairRefusal,
    VisualRepairIntent,
    approved_receipts,
    approved_trial_path,
    authorize_suffix,
    check_age,
    completed_effect_ids,
    parse_proposals,
)

BINDING = "9" * 64


def proposal():
    skills = ("LIFT", "MOVE_TO_REGION", "PLACE", "RELEASE")
    return {
        "schema_version": "role.visual-repair-intent.v1",
        "binding_hash": BINDING,
        "replacements": [
            {
                "step_id": name,
                "skill": skill,
                "target_pixel": None,
                "destination_pixel": None if index == 0 else (3, 4),
            }
            for index, (name, skill) in enumerate(zip(SUFFIX, skills, strict=True))
        ],
    }


@pytest.mark.parametrize(
    "reason", ["repeated", "alias", "reorder", "binding", "lift_pixel", "green"]
)
def test_rejects_bad_proposals_before_any_dispatch(reason):
    draft = proposal()
    assert tuple(parse_proposals(VisualRepairIntent.model_validate(draft), BINDING)) == SUFFIX
    items = draft["replacements"]
    if reason == "repeated":
        items[0]["step_id"] = "grasp"
    elif reason == "alias":
        items[0]["skill"] = "GRASP"
    elif reason == "reorder":
        items.reverse()
    elif reason == "binding":
        draft["binding_hash"] = "0" * 64
    elif reason == "lift_pixel":
        items[0]["target_pixel"] = (2, 4)
    else:
        items[1]["destination_pixel"] = None
    with pytest.raises(PairRefusal):
        parse_proposals(VisualRepairIntent.model_validate(draft), BINDING)


def test_completed_prefix_survives_a_new_plan_version():
    authorize_suffix(PREFIX, SUFFIX)
    with pytest.raises(PairRefusal):
        authorize_suffix(PREFIX, ("grasp", *SUFFIX[1:]))
    with pytest.raises(PairRefusal):
        authorize_suffix((), SUFFIX)


def test_two_wall_clock_admission_boundaries():
    now = datetime.now(UTC)
    check_age(now - timedelta(seconds=10), now - timedelta(seconds=5), now)
    for cloud, local in ((10.001, 0), (0, 5.001), (-0.001, 0)):
        with pytest.raises(PairRefusal):
            check_age(now - timedelta(seconds=cloud), now - timedelta(seconds=local), now)


def test_exact_private_paths_and_receipt_names(tmp_path):
    for name in ("preflight-egl-03", "paid-egl-02"):
        (tmp_path / name).mkdir()
    free = tmp_path / "preflight-egl-03/raw"
    paid = tmp_path / "paid-egl-02/raw"
    assert approved_trial_path(str(free), False, tmp_path) == free
    assert approved_trial_path(str(paid), True, tmp_path) == paid
    for name, live in (
        (str(paid), False),
        (str(free), True),
        ("preflight/raw", False),
        (str(free.parent / ".." / "preflight" / "raw"), False),
        (str(free) + "/../raw", False),
        (str(free.parent), False),
    ):
        with pytest.raises(PairRefusal):
            approved_trial_path(name, live, tmp_path)
    free.mkdir()
    with pytest.raises(PairRefusal):
        approved_trial_path(str(free), False, tmp_path)
    paid.symlink_to(free, target_is_directory=True)
    with pytest.raises(PairRefusal):
        approved_trial_path(str(paid), True, tmp_path)
    a, b = [tmp_path / f"preflight-egl-03-{name}.json" for name in ("a", "b")]
    for path in (a, b):
        path.write_text("{}")
    assert approved_receipts((str(a), str(b)), tmp_path) == (a, b)
    for provided in ((str(a), str(a)), (str(a), str(b.parent / ".." / b.parent.name / b.name))):
        with pytest.raises(PairRefusal):
            approved_receipts(provided, tmp_path)


def test_sorted_binding_uses_the_real_attempt_sequence():
    events = []
    committed = {}
    for name in PREFIX:
        row = {"step_id": name, "success": True, "action": {"action_id": name}}
        events.append(row | {"stage": "ATTEMPT"})
        committed[name] = {"receipt": row, "effect": f"E/{name}"}
    events.append({"stage": "FAULT"})
    bound = json.loads(json.dumps(committed, sort_keys=True))
    verify_committed(events, bound, "E")
    with pytest.raises(ValueError):
        verify_committed(events[:1] + events[-1:] + events[1:-1], bound, "E")
    with pytest.raises(ValueError):
        verify_committed(events[1:2] + events[:1] + events[2:], bound, "E")
    with pytest.raises(ValueError):
        verify_committed(events, bound | {"extra": {}}, "E")
    with pytest.raises(ValueError):
        verify_committed(events, bound | {"grasp": committed["grasp"] | {"effect": "other"}}, "E")


def test_completed_flags_come_from_actual_prefix_receipts():
    ledger = {
        name: {
            "receipt": {"step_id": name, "success": True, "action": {"success": True}},
            "effect": f"E/{name}",
        }
        for name in PREFIX
    }
    assert completed_effect_ids(ledger, "E") == PREFIX
    with pytest.raises(PairRefusal):
        completed_effect_ids(dict(reversed(list(ledger.items()))), "E")
    with pytest.raises(PairRefusal):
        completed_effect_ids(ledger | {"grasp": ledger["grasp"] | {"effect": "forged"}}, "E")
    with pytest.raises(PairRefusal):
        completed_effect_ids(
            ledger | {"grasp": ledger["grasp"] | {"receipt": {"success": False}}}, "E"
        )


def test_explicit_software_device_gate(monkeypatch):
    rows = [{"software": False, "ordinal": 0}, {"software": True, "ordinal": 1}]
    monkeypatch.setattr(egl_probe, "devices", lambda: (rows, [100, 200]))
    for value in ("0", "2", "bad", "-1"):
        monkeypatch.setenv("MUJOCO_EGL_DEVICE_ID", value)
        with pytest.raises(ValueError):
            egl_probe.selected_software()
    monkeypatch.setenv("MUJOCO_EGL_DEVICE_ID", "1")
    assert egl_probe.selected_software() == (rows[1], 200)
