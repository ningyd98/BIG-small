"""Join separately sealed acquisition and readback outputs, then score fixed opportunities."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from blind_gate import reconstruct
from sealed_bytes import pinned, sha, write

from cloud_edge_robot_arm.edge.evidence.models import EvidenceVerdict
from cloud_edge_robot_arm.edge.evidence.opportunities import (
    GateReplayRecord,
    Opportunity,
    summarize_gate_replay,
)

IDENTITY = (
    "allocation_sha256",
    "slot",
    "opportunity",
    "episode_id",
    "frame_id",
    "checksum_sha256",
    "step_sha256",
    "binding_sha256",
)
METHODS = ("B3", "JOINT")


def agree(primary, secondary):
    if primary["label"] != secondary["label"]:
        raise ValueError("independent truth labels disagree")
    if primary["label"] == "UNKNOWN":
        return
    for first, second in (
        (primary["metric"]["candidate_error_m"], secondary["candidate_error_m"]),
        (primary["metric"]["depth_plane_error_m"], secondary["depth_plane_error_m"]),
        (primary["motion"]["terminal_error_m"], secondary["terminal_error_m"]),
        (primary["clock"]["age_at_entry_s"], secondary["capture_age_s"]),
    ):
        if first is None and second is None:
            continue
        if first is None or second is None or not math.isclose(first, second, abs_tol=1e-10):
            raise ValueError("independent numerical readbacks disagree")


def summarize(directory, results, seals):
    assignment = json.loads((directory / "assignment.json").read_bytes())
    if assignment["order"] != ["P", "N"] or set(seals) != {"P", "N"}:
        raise ValueError("exact two-slot assignment required")
    rows, opportunities = [], []
    method_records = {key: [] for key in METHODS}
    episodes = set()
    frames = set()
    for slot in assignment["order"]:
        path = directory / slot
        seal_sha = seals[slot]
        seal = pinned(path / "capture-seal.json", seal_sha)
        assigned = assignment["slots"][slot]
        if (
            seal["allocation_sha256"] != assigned["allocation_sha256"]
            or seal["opportunity"] != assigned["opportunity"]
            or seal["slot"] != slot
        ):
            raise ValueError("acquisition does not match a preregistered slot")
        primary = json.loads((results / f"{slot}.physical.json").read_bytes())
        secondary = json.loads((results / f"{slot}.cross.json").read_bytes())
        if (
            primary["capture_seal_sha256"] != seal_sha
            or secondary["capture_seal_sha256"] != seal_sha
            or primary["reader_sha256"] == secondary["reader_sha256"]
        ):
            raise ValueError("independently sealed readback references required")
        agree(primary, secondary)
        row = {
            "slot": slot,
            "opportunity": seal["opportunity"],
            "truth": primary["label"],
            "primary_readback_sha256": sha(results / f"{slot}.physical.json"),
            "secondary_readback_sha256": sha(results / f"{slot}.cross.json"),
        }
        rows.append(row)
        blind_path = results / f"{slot}.methods.json"
        if not seal["blind_available"] or not blind_path.is_file():
            row["method_decisions"] = None
            row["missing_method_reason"] = (
                primary.get("reason")
                if not seal["blind_available"]
                else "blind_process_unavailable"
            )
            continue
        decision = json.loads(blind_path.read_bytes())
        packet = pinned(path / "blind" / "input.json", seal["blind_sha256"])
        frame, snapshot, native, _, now, _ = reconstruct(packet)
        if decision["blind_sha256"] != seal["blind_sha256"]:
            raise ValueError("blind evaluation used different bytes")
        if frame.episode_id in episodes or frame.frame_id in frames:
            raise ValueError("opportunities must use distinct physical resets and observations")
        episodes.add(frame.episode_id)
        frames.add(frame.frame_id)
        for report in (primary, secondary):
            if "episode_id" not in report and report["label"] == "UNKNOWN":
                continue
            if any(report[key] != decision[key] for key in IDENTITY):
                raise ValueError("cross-frame, candidate or binding splice")
        value = Opportunity(
            seal["opportunity"],
            assignment["same_scene_placement"],
            frame,
            native,
            row["truth"],
            replay_at=now,
            replay_calibration_version=frame.calibration_version,
            online_evidence=snapshot,
        )
        opportunities.append(value)
        for method in METHODS:
            raw = decision["decisions"][method]
            verdict = EvidenceVerdict(raw["status"], raw["reasons"], raw["bound_at_completion_m"])
            method_records[method].append(
                GateReplayRecord(value.opportunity_id, method, verdict, value.content_hash)
            )
        row.update(
            episode_id=frame.episode_id,
            frame_id=frame.frame_id,
            method_decisions=decision["decisions"],
            clock=decision["clock"],
            method_receipt_sha256=sha(blind_path),
            independent_candidate_error_m=primary.get("metric", {}).get("candidate_error_m"),
            final_action_distance_m=primary.get("motion", {}).get("terminal_error_m"),
            path_safety=primary.get("motion", {}).get("path_safety"),
        )
    scores = {}
    for method in METHODS:
        scores[method] = (
            summarize_gate_replay(opportunities, method_records[method])
            if opportunities
            else {
                "total": 0,
                "method_id": method,
                "eligible_valid": 0,
                "eligible_invalid": 0,
                "oracle_unknown": 0,
                "false_acceptance": 0,
                "false_rejection": 0,
                "unknown_on_valid": 0,
                "unknown_on_invalid": 0,
                "false_acceptance_rate": None,
                "false_rejection_rate": None,
            }
        )
        scores[method]["labeled_but_unpaired"] = sum(
            row["truth"] in {"VALID", "INVALID"} and row["method_decisions"] is None for row in rows
        )
    return {
        "study": "development_only",
        "assigned": 2,
        "paired": len(opportunities),
        "physical_placements": 1,
        "slots": rows,
        "scores": scores,
        "formal_accepted": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("acquisitions", type=Path)
    parser.add_argument("results", type=Path)
    parser.add_argument("p_seal_sha")
    parser.add_argument("n_seal_sha")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    write(
        args.output,
        summarize(args.acquisitions, args.results, {"P": args.p_seal_sha, "N": args.n_seal_sha}),
    )


if __name__ == "__main__":
    main()
