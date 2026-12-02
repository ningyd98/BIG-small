"""A raw candidate seal and a label-free input seal precede independent G3 scoring."""

from dataclasses import replace
from datetime import timedelta

import pytest

from cloud_edge_robot_arm.edge.evidence.opportunities import (
    BlindOpportunity,
    FixedMoveCandidate,
    replay_blind_opportunities,
    summarize_blind_gate_replay,
)
from tests.test_fixed_opportunity_replay import opportunities


def _blind_opportunities():
    return [
        BlindOpportunity(
            raw.opportunity_id,
            raw.group_id,
            raw.observation,
            raw.action_contract,
            FixedMoveCandidate(raw.opportunity_id, "MOVE_TCP", "object", (0.4, 0.0, 0.16), 0.02, 8),
            "a" * 64,
            replay_at=raw.replay_at,
            replay_calibration_version=raw.replay_calibration_version,
        )
        for raw in opportunities()
    ]


def test_methods_share_identical_blind_inputs_and_only_scoring_reads_labels():
    values = _blind_opportunities()
    assert not any(hasattr(value, "oracle_label") for value in values)
    b3 = replay_blind_opportunities(values, "B3")
    joint = replay_blind_opportunities(values, "JOINT")
    assert [(row.candidate_hash, row.input_hash) for row in b3] == [
        (row.candidate_hash, row.input_hash) for row in joint
    ]
    labels = {"opp-safe": "VALID", "opp-unsafe": "INVALID", "opp-unknown": "UNKNOWN"}
    baseline = summarize_blind_gate_replay(values, b3, labels, method_id="B3")
    assert baseline["false_acceptance"] == 1 and baseline["oracle_unknown"] == 1
    changed_labels = labels | {"opp-unsafe": "VALID"}
    rescored = summarize_blind_gate_replay(values, b3, changed_labels, method_id="B3")
    assert rescored["false_acceptance_rate"] is None
    assert replay_blind_opportunities(values, "B3") == b3
    with pytest.raises(ValueError, match="label-free"):
        replay_blind_opportunities(opportunities(), "B3")


@pytest.mark.parametrize("changed", ["target", "clock", "provenance"])
def test_blind_scoring_rejects_mutated_candidate_or_online_input(changed):
    values = _blind_opportunities()
    records = replay_blind_opportunities(values, "B3")
    original = values[0]
    if changed == "target":
        candidate = replace(original.candidate, target_position_m=(0.41, 0.0, 0.16))
        assert candidate.content_hash != original.candidate.content_hash
        values[0] = replace(original, candidate=candidate)
    elif changed == "clock":
        values[0] = replace(original, replay_at=original.replay_at + timedelta(seconds=1))
    else:
        values[0] = replace(original, provenance_hash="b" * 64)
    assert values[0].input_hash != original.input_hash
    labels = {value.opportunity_id: "UNKNOWN" for value in values}
    with pytest.raises(ValueError, match="changed before scoring"):
        summarize_blind_gate_replay(values, records, labels, method_id="B3")


def test_blind_scoring_rejects_reordered_or_missing_results_and_cross_method_mix():
    values = _blind_opportunities()
    records = replay_blind_opportunities(values, "B3")
    labels = {value.opportunity_id: "UNKNOWN" for value in values}
    for modified in (records[::-1], records[:-1], [records[0], *records[:-1]]):
        with pytest.raises(ValueError, match="whole fixed set"):
            summarize_blind_gate_replay(values, modified, labels, method_id="B3")
    with pytest.raises(ValueError, match="whole fixed set"):
        summarize_blind_gate_replay(values, records, {values[0].opportunity_id: "UNKNOWN"},
                                    method_id="B3")
    joint = replay_blind_opportunities(values, "JOINT")
    with pytest.raises(ValueError, match="mixed or unexpected"):
        summarize_blind_gate_replay(values, [*records[:-1], joint[-1]], labels, method_id="B3")
