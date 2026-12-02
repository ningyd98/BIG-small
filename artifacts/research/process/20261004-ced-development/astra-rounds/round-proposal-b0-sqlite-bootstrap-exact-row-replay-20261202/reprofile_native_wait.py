"""Repeat the eight-step measurement on one fresh fixture after the SQLite change."""

import argparse
import os
import statistics
import sys
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
PROFILE = HERE.parent / "round-proposal-b0-native-wait-eight-step-profile-20261202"
sys.path.insert(0, str(PROFILE))
import run_wait_profile as profile  # noqa: E402

previous = profile.previous
ROOT = previous.CACHE / "b0-bootstrap-exact-row-native-01"
PREVIOUS_TRIAL = profile.ROOT
BENCHMARK = previous.CACHE / "b0-bootstrap-exact-row-benchmark-01"
SOFTWARE = previous.CACHE / "b0-bootstrap-exact-row-software-02"
SQLITE_SOURCE = "src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py"


def candidate_sources():
    settings, pools, refs, existing = profile.source_inputs()
    earlier = previous.read(PREVIOUS_TRIAL / "registration.json")
    measured = previous.read(PREVIOUS_TRIAL / "native-timing.json")
    identifier = earlier["scene"]["group_id"]
    assert earlier["scene"]["seed"] == 984567 and identifier not in existing
    assert measured["setup"]["commands"] == 0 and measured["setup"]["physics_step"] == 120
    refs.append(("prior_consumed_wait_profile", identifier, measured["setup"]["observed_geometry"]))
    existing.add(identifier)
    assert len(refs) == 4827
    return settings, pools, refs, existing


def verify_software():
    expected = previous.read(HERE / "plan.json")["inputs_sha256"]
    actual_storage = previous.digest(Path(SQLITE_SOURCE))
    assert actual_storage != expected[SQLITE_SOURCE]
    for name, sha in expected.items():
        if name != SQLITE_SOURCE:
            assert previous.digest(Path(name)) == sha, name
    assert (SOFTWARE / "green.exit").read_text().strip() == "0"
    for group in ("01", "02"):
        before = previous.read(BENCHMARK / f"baseline-{group}" / "result.json")
        after = previous.read(BENCHMARK / f"candidate-{group}" / "result.json")
        assert before["storage_sha256"] == expected[SQLITE_SOURCE]
        assert after["storage_sha256"] == actual_storage
        assert before["cpu"] == after["cpu"] and before["verified_files"] == after["verified_files"]
        assert before["native_original_sha256"] == after["native_original_sha256"]
        assert (
            before["comparison"]["native"]["payload_sha256"]
            == after["comparison"]["native"]["payload_sha256"]
        )
        for name in ("native", "software"):
            old, new = before["comparison"][name], after["comparison"][name]
            assert old["actual_legacy_row_selects"] == new["actual_legacy_row_selects"] == 9
            old_time = statistics.median(row["wall_ns"] for row in old["reads"][1:])
            new_time = statistics.median(row["wall_ns"] for row in new["reads"][1:])
            assert new_time < old_time
    return actual_storage


def registration(storage_sha):
    prior_policy = previous.check_pins()
    settings, pools, refs, existing = candidate_sources()
    config = previous.placements.pool_config(settings, existing)
    limit = 2 * previous.read(previous.placements.POLICY)["radius_per_side_m"]
    rejected = []
    for seed in range(984568, 994568):
        candidate = previous.sample_scene(config, seed)
        if candidate.group_id in existing:
            rejected.append({"seed": seed, "reason": "EXISTING_GROUP"})
            continue
        xml, coordinates = previous.placements.compiled_geometry(candidate)
        nearest = min(
            (previous.placements.separation(coordinates, row) for row in refs),
            key=lambda row: row["axis_gap_m"],
        )
        if nearest["axis_gap_m"] > limit:
            break
        rejected.append({"seed": seed, "nearest": nearest})
    else:
        raise RuntimeError("no source-separated fixture in the preregistered sequence")
    original = previous.read(PREVIOUS_TRIAL / "registration.json")
    return dict(
        original,
        scope="NO_MODEL_NATIVE_WAIT_AFTER_SQLITE_ROW_REPLAY",
        scene=candidate.model_dump(mode="json"),
        scene_hash=candidate.scene_hash,
        scene_xml_sha256=xml,
        geometry=coordinates,
        nearest_reference=nearest,
        rejected_candidates=rejected,
        references_compared=len(refs),
        geometry_radius_limit_m=limit,
        pool_digest=previous.content_digest(pools),
        bundle_hash=prior_policy["derived_bundle_hash"],
        changed_sqlite_source_sha256=storage_sha,
    )


def main(stage):
    current = registration(verify_software())
    if stage == "register":
        os.umask(0o077)
        ROOT.mkdir(mode=0o700)
        previous.write(ROOT / "registration.json", current)
        print(current["scene"]["seed"], current["references_compared"])
        return
    assert previous.read(ROOT / "registration.json") == current
    assert profile.verify_descriptors() == 16
    with (
        patch.object(profile, "ROOT", ROOT),
        patch.object(previous, "ROOT", ROOT),
        patch.object(previous, "registered_sources", candidate_sources),
        patch.object(previous, "diagnose_episode", profile.diagnose_episode),
    ):
        previous.run()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("register", "run"))
    main(parser.parse_args().stage)
