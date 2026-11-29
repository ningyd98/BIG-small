"""Read the registered four-pair G1 study without dispatching a trial."""

from __future__ import annotations

import hashlib
import json
import math
from collections import Counter
from pathlib import Path

from numpy import quantile

MANIFEST = "642b48f85b742cbc76994c069bfeaf8f02a6caa219c9802bd93ca2895b347490"
SCORING = "009b8f6af68712cc7de003292f2ae343c47e05faf994edcfbef238a83b62cbbf"
PUBLIC = Path(__file__).resolve().parents[3] / (
    "artifacts/research/process/20261004-ced-development/astra-rounds/"
    "round-g1-formal-paired-20261124"
)
ARMS = ("original", "dual")
SLOTS = {f"f{i:02d}-{arm}" for i in range(1, 5) for arm in ARMS}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def member(root, name):
    path = root / name
    require(path.resolve() == path and path.is_relative_to(root), "foreign archive path")
    return path


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def pinned(root, name, expected):
    data = member(root, name).read_bytes()
    require(hashlib.sha256(data).hexdigest() == expected, f"changed source {name}")
    return json.loads(data)


def checked_slots(rows):
    indexed = {r["id"]: r for r in rows}
    require(len(rows) == len(indexed) and set(indexed) == SLOTS, "incomplete fixed placement pairs")
    for slot, row in indexed.items():
        require(slot == f"{row['group']}-{row['arm']}", "assignment arm or placement mismatch")
    return indexed


def localization(frames, registered_ids):
    values, refusals = [], Counter()
    for f in frames:
        if not f["usable"]:
            refusals[f["reason"]] += 1
            continue
        marker = f["selected_id"]
        require(
            marker in registered_ids
            and marker in f["observed_ids"]
            and marker in f["usable_ids"]
            and str(marker) in f["per_id"],
            "selected pose lacks registered blind depth evidence",
        )
        error = f["top_error_mm"] / 1000
        require(math.isfinite(error) and error >= 0, "invalid top-centre error")
        values.append(error)
    n, total = len(values), len(frames)
    return {
        "valid_frames": n,
        "acquired_frames": total,
        "valid_coverage": n / total if total else None,
        "p90_m": float(quantile(values, 0.9)) if n else None,
        "over_10_mm": sum(x > 0.01 for x in values),
        "rejections": dict(refusals),
    }


def compare_outcome(result, original):
    keys = (
        "episode",
        "online_success",
        "physical_success",
        "joint_success",
        "registered_windows",
        "independent_physical_outcome",
        "stop",
        "first_unaccepted_feedback",
        "verified_posts",
    )
    require(
        all(result[k] == original[k] for k in keys), "recomputed outcome differs from sealed score"
    )


def verify_reviewed_sources(repo, frozen, inventory):
    mount_sha = "45fd1ffc567c546a8bfe909acf0f4679886b9ca9601dc95c018c12346224addf"
    backend_sha = "120869db03b009b919c550c01d2b9803e9203523148484d24bb99403edf0e843"
    reviewed = {
        "scripts/graduation/g1_mount_trials.py": mount_sha,
        "src/cloud_edge_robot_arm/simulation/mujoco/backend.py": backend_sha,
    }
    for name, active_sha in reviewed.items():
        require(sha(member(repo, name)) == active_sha, f"changed reviewed source {name}")
        require(sha(member(frozen, name)) == inventory[name], f"changed frozen source {name}")


def read_fixed_placements(root: Path):
    root = root.absolute()
    manifest = pinned(root, "originals-manifest.json", MANIFEST)
    files = manifest["files"]
    found = {
        p.relative_to(root).as_posix()
        for name in ("trials", "claims")
        for p in member(root, name).rglob("*")
        if p.is_file()
    }
    require(found == set(files) and len(files) == 919, "incomplete original archive")
    for name, desc in files.items():
        p = member(root, name)
        require(
            p.stat().st_size == desc["bytes"] and sha(p) == desc["sha256"],
            f"changed original {name}",
        )

    # Only project-installed helpers execute. The selected archive supplies data.
    from scripts.graduation import (
        dynamic_physics,
        guarded_clock,
        guarded_clock_score,
        perception_io,
    )
    from scripts.graduation import g1_dual_batch_score as dual
    from scripts.graduation import g1_formal_score as formal

    from cloud_edge_robot_arm.simulation.mujoco import episode_evaluator

    verification = pinned(PUBLIC, "scoring-verification.public.json", SCORING)
    allocation = pinned(root, "trials/allocation.json", manifest["registration_sha256"])
    require(
        manifest["registration_sha256"] == verification["allocation_sha256"],
        "different registration",
    )
    acquisitions = pinned(root, "trials/acquisition.json", verification["acquisition_sha256"])
    lock = pinned(root, "runtime-source/runtime-build.json", verification["runtime_build_sha256"])
    repo = Path(__file__).resolve().parents[3]
    for module in (
        dual,
        formal,
        dual.vision,
        dual.mount,
        dual.physics,
        dynamic_physics,
        guarded_clock,
        guarded_clock_score,
        perception_io,
        episode_evaluator,
    ):
        path = Path(module.__file__).resolve()
        name = str(path.relative_to(repo))
        require(sha(path) == lock["runtime_files_sha256"][name], f"changed scoring helper {name}")

    # The registered replays use one reviewed definition from each of these two
    # modules. Their other functions changed after the historical trial.
    verify_reviewed_sources(repo, root / "runtime-source", lock["runtime_files_sha256"])

    scoring = member(root, "scoring-q6lm7_gt")
    scores = {}
    for name, token in verification["result_sha256"].items():
        for folder in ("score-one", "score-two"):
            scores[name] = pinned(scoring, f"{folder}/{name}", token)
    seal = pinned(scoring, "blind-one/seal.json", verification["blind_seal_sha256"])
    pinned(scoring, "blind-two/seal.json", verification["blind_seal_sha256"])
    bundles = pinned(scoring, "packets/index.json", seal["index_sha256"])
    require(set(bundles) == set(seal["packets"]) and len(bundles) == 8, "missing blind bundle")
    specs = checked_slots(allocation["cases"])
    acquired = checked_slots(acquisitions["cases"])
    cases = checked_slots(scores["paired-results.public.json"]["cases"])
    frames_by_arm = {arm: [] for arm in ARMS}
    ids_by_arm = {}
    slots, tokens, identities, episodes = {}, set(), set(), set()
    for slot, spec in specs.items():
        arm = spec["arm"]
        row, old = acquired[slot], cases[slot]
        require(
            all(
                old[k] == row[k] == spec[k]
                for k in (
                    "group",
                    "arm",
                    "slot",
                    "scene_id",
                    "seed",
                    "asset_sha256",
                    "allocation_sha256",
                )
            ),
            "slot identity mismatch",
        )
        alloc = pinned(root, f"trials/{slot}/allocation.json", spec["allocation_sha256"])
        claim = pinned(root, f"claims/{slot}.json", row["claim_sha256"])
        pinned(root, f"trials/{slot}/claim.json", row["claim_sha256"])
        require(
            claim["id"] == slot
            and claim["attempt"] == 1
            and claim["allocation_sha256"] == spec["allocation_sha256"],
            "crossed or repeated claim",
        )
        raw = member(root, f"trials/{slot}/instance")
        cap = pinned(raw, "acquisition-seal.json", row["capture_sha256"])
        receipt = pinned(raw, "receipt.json", row["receipt_sha256"])
        require(
            sha(member(raw, "backend-commands.json")) == receipt["full_commands_sha256"]
            and receipt["claim_sha256"] == row["claim_sha256"],
            "changed command/claim binding",
        )
        index = pinned(raw, "pixel-index.json", cap["index_sha256"])
        truth = pinned(raw, "offline-truth.json", cap["truth_sha256"])
        formal.check_scene(allocation["release"], spec, receipt, index, truth)
        token, episode = cap["index_sha256"], index["episode"]
        require(token not in tokens and episode not in episodes, "duplicate capture or episode")
        tokens.add(token)
        episodes.add(episode)
        bundle = bundles[token]
        require(
            bundle["mode"] == arm
            and bundle["episode"] == episode
            and bundle["registered_scene"] == bundle["scene"] == spec["scene_id"]
            and bundle["geometry"] == alloc["geometry"],
            "foreign blind input",
        )
        packet = token + ".json"
        require(seal["packets"][token] == old["blind_set_sha256"], "blind score mismatch")
        pixels = pinned(scoring, "blind-one/" + packet, seal["packets"][token])
        pinned(scoring, "blind-two/" + packet, seal["packets"][token])
        for i, (pixel, src, copy) in enumerate(
            zip(pixels, index["frames"], bundle["frames"], strict=True)
        ):
            require(
                all(pixel[k] == src[k] == copy[k] for k in dual.KEYS)
                and src["file"] == f"frames/{i:04d}.json"
                and copy["file"] == f"{i:04d}.json"
                and pixel["frame_id"] not in identities,
                "blind frame/source mismatch",
            )
            identities.add(pixel["frame_id"])
            require(
                files[f"trials/{slot}/instance/{src['file']}"]["sha256"] == src["file_sha256"]
                and math.isclose(
                    pixel["time"],
                    truth["samples"][src["physics_step"]]["sim_time_s"],
                    abs_tol=1e-12,
                    rel_tol=0,
                ),
                "frame time or original differs",
            )
        member(root, "runtime-source/" + spec["asset_path"])
        result, _, frames = dual.score_case(
            spec,
            alloc,
            row,
            raw,
            root / "runtime-source",
            scoring / "blind-one",
            seal,
            expected_scene=spec["scene_id"],
        )
        compare_outcome(result, old)
        geometry = alloc["geometry"]
        ids = {geometry["pose_marker"]["marker_id"]} | {
            int(n) for n in geometry.get("development_dual", {}).get("markers", {})
        }
        require(ids_by_arm.setdefault(arm, ids) == ids, "registration varied within arm")
        loc = localization(frames, ids)
        archived = old["overall_pixels"]
        require(
            loc["valid_frames"] == archived["usable"]
            and loc["acquired_frames"] == archived["frames"]
            and math.isclose(loc["p90_m"] * 1000, archived["top_p90_mm"], abs_tol=1e-9, rel_tol=0),
            "conditional localization differs from sealed score",
        )
        frames_by_arm[arm].extend(frames)
        slots[slot] = {
            "group": spec["group"],
            "arm": arm,
            "episode": episode,
            "allocation_sha256": spec["allocation_sha256"],
            "localization": loc,
            "online_success": result["online_success"],
            "physical_success": result["physical_success"],
            "joint_success": result["joint_success"],
            "windows": result["registered_windows"],
            "stop": result["stop"]["actual_stop"],
            "first_rejected_feedback": result["first_unaccepted_feedback"],
            "acquired_stage_frames": {
                k: v["pixels"]["frames"] for k, v in result["phases"].items()
            },
        }
    require(
        tokens == set(bundles) and len(identities) == seal["n_frames"], "partial blind coverage"
    )
    arms = {}
    for arm, frames in frames_by_arm.items():
        selected = [s for s in slots.values() if s["arm"] == arm]
        loc = localization(frames, ids_by_arm[arm])
        arms[arm] = {
            "localization": loc,
            "localization_target_met": loc["p90_m"] <= 0.01,
            "allocated": len(selected),
            "online_completed": sum(s["online_success"] for s in selected),
            "physically_successful": sum(s["physical_success"] for s in selected),
            "joint_successes": sum(s["joint_success"] for s in selected),
        }
        arms[arm]["static_success_rate"] = arms[arm]["joint_successes"] / len(selected)
        arms[arm]["static_target_met"] = arms[arm]["static_success_rate"] >= 0.9
    return {
        "status": "VERIFIED_FIXED_PLACEMENTS",
        "scope": "FORMAL_G1_FIXED_PLACEMENT_PAIRED",
        "manifest_sha256": MANIFEST,
        "scoring_verification_sha256": SCORING,
        "original_files": len(files),
        "original_bytes": sum(v["bytes"] for v in files.values()),
        "independent_placements": 4,
        "allocated_per_arm": dict.fromkeys(ARMS, 4),
        "assessed_per_arm": dict.fromkeys(ARMS, 4),
        "arms": arms,
        "slots": slots,
        "t16_population_status": "NOT_RUN",
        "separate_depth_eligibility_for_unobserved_markers": None,
        "coverage_note": (
            "A missing registered marker has no independent target depth measurement. "
            "Unreached phases supply no frames."
        ),
    }
