"""Reproduce the missing gate provenance with the existing T8a software author."""

import hashlib
import json
import sys
from datetime import timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(1, str(ROOT))

from scripts.run_rgbd_gate_replay import _blind_opportunity  # noqa: E402
from tests.test_protocol_evidence_generation import inputs, opportunity  # noqa: E402

from cloud_edge_robot_arm.datasets.rgbd.models import canonical_json, content_digest  # noqa: E402
from cloud_edge_robot_arm.edge.evidence.models import (  # noqa: E402
    ActionEvidenceContract,
    EvidenceVerdict,
    VisualEvidence,
)
from cloud_edge_robot_arm.edge.evidence.opportunities import (  # noqa: E402
    BlindGateReplayRecord,
    _canonical,
    replay_blind_opportunities,
    summarize_blind_gate_replay,
)
from cloud_edge_robot_arm.research.protocol_evidence import (  # noqa: E402
    load_protocol_opportunities,
    prepare_protocol_evidence,
    verify_protocol_evidence,
)
from cloud_edge_robot_arm.vision.observations import RGBDObservation  # noqa: E402


def read(path):
    return json.loads(path.read_bytes())


def write(path, record):
    with path.open("x") as stream:
        stream.write(canonical_json(record) + "\n")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(out):
    out.mkdir(mode=0o700)
    source = out / "fixture-source"
    source.mkdir(mode=0o700)
    archived = out / "fixture-archive"
    pools = inputs(source)
    selected = pools["formal"][0]
    assignment = selected["assignment_id"]
    pools["_evidence"]["opportunity_sources"][assignment] = str(opportunity(source, selected))
    prepare_protocol_evidence(pools, archived)
    audit = verify_protocol_evidence(archived)
    assert audit["integrity_valid"] and audit["status"] == "INCOMPLETE"
    [item] = load_protocol_opportunities(archived, consumer_role="offline_evaluation")
    seed = item["seed"]
    assert seed["oracle_label"] == "VALID"
    assert all(sha(archived / path) == digest for path, digest in item["payload_hashes"].items())
    archive_digest = content_digest(item["payload_hashes"])
    assert archive_digest == seed["observation_hash"]
    bundle = archived / item["raw_bundle"]
    original = RGBDObservation.model_validate(read(bundle / "observation.json"))
    assert original.checksum_sha256 != archive_digest
    actual_candidate = read(bundle / "candidate-actions.json")
    assert actual_candidate[0]["candidate_spec"] == seed["action_spec"]

    def hypothetic_contract(duration):
        evidence = VisualEvidence(
            original.observation_id, original.calibration_version, original.captured_at,
            0.002, 0.020, "CONFIRMED", "VALID",
        )
        action = ActionEvidenceContract(
            evidence, duration, 0.010, ("rgbd",), (), (), 1, 1, "software-witness",
        )
        return {
            "opportunity_id": seed["opportunity_id"],
            "group_id": seed["group_id"],
            "candidate": actual_candidate[0]["candidate_spec"],
            "provenance_hash": archive_digest,
            "observation": original.model_dump(mode="json"),
            "action_contract": _canonical(action),
            "replay_at": (original.captured_at + timedelta(seconds=0.1)).isoformat(),
            "replay_calibration_version": original.calibration_version,
        }

    one_raw, two_raw = hypothetic_contract(0.2), hypothetic_contract(0.4)
    one, two = map(_blind_opportunity, (one_raw, two_raw))
    pair = [replay_blind_opportunities([row], "JOINT")[0] for row in (one, two)]
    assert one.input_hash != two.input_hash and pair[0].candidate_hash == pair[1].candidate_hash
    assert [row.verdict.status for row in pair] == ["VALID", "INVALID"]
    for root in (out / "method-input", out / "scorer"):
        root.mkdir(mode=0o700)
    write(out / "method-input/blind.json", {
        "schema_version": "ced.blind-opportunity-set.v1",
        "opportunities": [one_raw],
        "content_hash": content_digest([one_raw]),
    })
    write(out / "scorer/legacy-witness.json", {
        "evidence_kind": "MOCK",
        "old_archive": {
            "verified": audit["integrity_valid"],
            "status": audit["status"],
            "archive_sha256": archive_digest,
            "opportunity_manifest_sha256": sha(archived / "opportunities.json"),
            "observation_sha256": original.checksum_sha256,
        },
        "same_source_different_expected_durations_s": [0.2, 0.4],
        "blind_hashes": [row.input_hash for row in pair],
        "fixed_candidate_sha256": one.candidate.content_hash,
        "joint_verdicts": [row.verdict.status for row in pair],
        "bound_at_completion_m": [row.verdict.bound_at_completion_m for row in pair],
        "formal_source_accepted": False,
    })


def score(out, b3, joint, result):
    out = out.resolve()
    blind = read(out / "method-input/blind.json")
    [row] = blind["opportunities"]
    fixed = [_blind_opportunity(row)]
    [item] = load_protocol_opportunities(
        out / "fixture-archive", consumer_role="offline_evaluation"
    )
    labels = {item["seed"]["opportunity_id"]: item["seed"]["oracle_label"]}
    summaries = {}
    for method, file in (("B3", b3), ("JOINT", joint)):
        payload = read(file)
        assert payload["source_hash"] == blind["content_hash"]
        records = [
            BlindGateReplayRecord(**(entry | {"verdict": EvidenceVerdict(**entry["verdict"])}))
            for entry in payload["records"]
        ]
        summaries[method] = summarize_blind_gate_replay(fixed, records, labels, method_id=method)
        assert summaries[method]["eligible_valid"] == 1
        changed = {fixed[0].opportunity_id: "INVALID"}
        alternative = summarize_blind_gate_replay(fixed, records, changed, method_id=method)
        assert alternative["eligible_invalid"] == 1 and alternative["false_acceptance"] == 1
    write(result, {
        "evidence_kind": "MOCK",
        "formal_source_accepted": False,
        "archive": read(out / "scorer/legacy-witness.json"),
        "separate_method_records_sha256": {"B3": sha(b3), "JOINT": sha(joint)},
        "independent_label_join": summaries,
        "label_changes_leave_gate_results_bound": True,
    })


if __name__ == "__main__":
    assert sys.flags.isolated and sys.dont_write_bytecode
    if sys.argv[1] == "prepare":
        prepare(Path(sys.argv[2]).resolve())
    else:
        assert sys.argv[1] == "score"
        score(*map(Path, sys.argv[2:]))
