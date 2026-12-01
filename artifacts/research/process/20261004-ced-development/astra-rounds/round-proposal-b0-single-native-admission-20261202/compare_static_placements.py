"""Compare one proposed B0 placement against the registered scene configurations."""

import argparse
import hashlib
import json
import math
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree

import yaml
from read_development_placements import CACHE, PLAN, ROUNDS, file_hash, read

from cloud_edge_robot_arm.datasets.rgbd.models import SceneSpec, content_digest
from cloud_edge_robot_arm.datasets.rgbd.scene_sampler import sample_scene
from cloud_edge_robot_arm.research import protocol
from cloud_edge_robot_arm.research.pilot import validate_pilot_pools
from cloud_edge_robot_arm.research.pilot_worker import compile_pilot_scene
from cloud_edge_robot_arm.simulation.config import SimulatorConfig

HISTORICAL = (
    ROUNDS / "round-proposal-b0-nominal-role-reset-provenance-20261202/verification.public.json"
)
DEVELOPMENT = Path(__file__).with_name("placement-readback.public.json")
POLICY = Path(__file__).with_name("placement-comparison-policy.json")
HISTORICAL_GROUPS = CACHE / "b0-admission-dry-02/historical-source-groups.json"
SELECTION_CONFIG = Path("configs/research/ced_selection.yaml")
POOLS = CACHE / "selection-dry/pools.json"
EXCLUSION_INVENTORY = Path("configs/research/ced_exclusions.yaml")
G4_DATA = CACHE / "g4-pair-live-sol62-02"


def fields(target, region, region_half, target_half=None):
    values = dict(
        zip(
            ("target_x", "target_y", "region_x", "region_y", "region_half_x", "region_half_y"),
            (*target[:2], *region[:2], *region_half[:2]),
            strict=True,
        )
    )
    if target_half is not None:
        values.update(
            zip(("target_half_x", "target_half_y", "target_half_z"), target_half, strict=True)
        )
    assert all(math.isfinite(value) for value in values.values())
    return values


def scene_fields(scene):
    target = scene.scene_parameters["target"]
    region = scene.scene_parameters["destination"]
    return fields(target["position"], region["position"], region["half_size"], target["half_size"])


def scene_row(row):
    scene = SceneSpec.model_validate(row)
    identity = SceneSpec.from_parameters(
        scene.scene_parameters, scene.asset_family_hash, scene.seed
    )
    assert identity.group_id == scene.group_id
    return scene.group_id, scene_fields(scene)


def sample_rows(path):
    with path.open() as stream:
        for line in stream:
            row = json.loads(line)
            assert row["scene"]["group_id"] == row["group_id"]
            yield row["scene"]


def assignment_rows(path):
    value = read(path)
    rows = value if isinstance(value, list) else value["assignments"]
    for row in rows:
        yield row.get("base_assignment", row)["scene"]


def group_geometry(rows):
    output = {}
    for row in rows:
        group_id, coordinates = scene_row(row)
        assert output.setdefault(group_id, coordinates) == coordinates
    return output


def catalog(config, pools):
    expected_exclusions = read(HISTORICAL_GROUPS)
    by_source = {}
    source_hashes = {}
    for name, rows in pools.items():
        by_source[f"pool:{name}"] = group_geometry(row["scene"] for row in rows)

    for root in config["exclude_datasets"]:
        path = Path(root) / "samples.jsonl"
        by_source[root] = group_geometry(sample_rows(path))
        source_hashes[str(path)] = file_hash(path)
    for root in config["exclude_pilots"]:
        path = Path(root) / "assignments.json"
        by_source[root] = group_geometry(assignment_rows(path))
        source_hashes[str(path)] = file_hash(path)

    frozen = yaml.safe_load(EXCLUSION_INVENTORY.read_text())
    registered = {}
    for reference in frozen["sources"]:
        path = Path(reference["path"])
        assert file_hash(path) == reference["sha256"]
        if reference["kind"] == "samples_jsonl":
            rows = sample_rows(path)
        else:
            assert reference["kind"] == "assignment"
            rows = [read(path)["scene"]]
        for group, coordinates in group_geometry(rows).items():
            assert registered.setdefault(group, coordinates) == coordinates
        source_hashes[str(path)] = reference["sha256"]
    assert set(registered) == set(frozen["group_ids"])
    by_source["registered_development_groups"] = registered
    assert all(
        set(by_source[source]) == set(groups) for source, groups in expected_exclusions.items()
    )
    return by_source, source_hashes


def native_reference_rows():
    earlier = read(HISTORICAL)
    recent = read(DEVELOPMENT)
    for row in recent["g1_native_resets"]:
        yield (
            "g1",
            row["case"],
            fields(
                row["target_geom_center_world_m"],
                row["region_xy_from_original_containment_reader_m"],
                row["region_half_extent_xy_from_original_containment_reader_m"],
                row["target_local_box_half_size_m"],
            ),
        )
    for row in recent["g3_native_resets"]:
        yield (
            "g3-recent",
            row["batch"] + "/" + row["arm"],
            fields(
                row["target_geom_center_world_m"],
                row["region_center_world_m"],
                row["region_half_size_m"],
                row["target_local_box_half_size_m"],
            ),
        )
    for family in ("translated_g3", "fixed_g3"):
        for row in earlier[family]["resets"]:
            yield (
                family,
                row["case_id"],
                fields(
                    row["object_geom_position_m"],
                    row["region_center_m"],
                    row["region_half_extent_m"],
                    row["object_half_extent_m"],
                ),
            )
    for row in recent["g4_native_resets"]:
        arm = row["arm"]
        yield (
            "g4-reset",
            arm,
            fields(
                row["target_center_world_m"],
                row["region_center_xy_m"],
                row["region_half_extent_xy_m"],
            ),
        )
        path = G4_DATA / arm / "physics.json"
        assert file_hash(path) == row["physics_sha256"]
        (finished,) = [
            event
            for event in read(G4_DATA / arm / "faults.json")
            if event["event"] == "TARGET_MOTION_FINISHED"
        ]
        (post_fault,) = [
            item for item in read(path) if item["physics_step"] == finished["physics_step"]
        ]
        yield (
            "g4-motion-end",
            arm,
            fields(
                post_fault["object_position_m"],
                post_fault["region_center_xy_m"],
                post_fault["region_half_extent_xy_m"],
            ),
        )
    nominal = earlier["nominal_role_scene"]
    assert nominal["direct_physics_geometry"] is False
    yield (
        "sol-probe-inferred-reset",
        nominal["scene_id"],
        fields(
            nominal["target_geom_position_m"],
            nominal["region_center_m"],
            nominal["region_half_extent_m"],
            nominal["target_local_box_half_size_m"],
        ),
    )


class PoolDesignCaptured(Exception):
    pass


def pool_config(settings, excluded):
    captured = []

    def capture(config, seed):
        captured.append((config, seed))
        raise PoolDesignCaptured

    with patch.object(protocol, "sample_scene", capture):
        try:
            protocol.build_scene_pools(
                settings["seed"], excluded, protocol_version=settings["protocol_version"]
            )
        except PoolDesignCaptured:
            pass
    ((config, seed),) = captured
    assert seed == settings["seed"] == 981301
    return config


def separation(candidate, reference):
    source, identity, coordinates = reference
    deltas = {key: abs(coordinates[key] - candidate[key]) for key in coordinates}
    key = max(deltas, key=deltas.get)
    return {"source": source, "reference": identity, "axis": key, "axis_gap_m": deltas[key]}


def compiled_geometry(scene):
    simulator = SimulatorConfig(seed=scene.seed, domain_randomization=False)
    xml, scenario = compile_pilot_scene(scene, simulator)
    model = ElementTree.fromstring(xml)
    target = model.find("./worldbody/body[@name='object']")
    region = model.find("./worldbody/body[@name='target_region']")
    assert target is not None and region is not None
    assert target.attrib.keys() == region.attrib.keys() == {"name", "pos"}
    resolved = fields(
        list(map(float, target.get("pos").split())),
        list(map(float, region.get("pos").split())),
        list(map(float, region.find("geom").get("size").split())),
        list(map(float, target.find("geom").get("size").split())),
    )
    assert resolved == scene_fields(scene)
    assert [getattr(scenario.object_pose, axis) for axis in "xy"] == [
        resolved["target_x"],
        resolved["target_y"],
    ]
    return hashlib.sha256(xml.encode()).hexdigest(), resolved


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    plan = read(PLAN)
    assert all(file_hash(Path(path)) == digest for path, digest in plan["inputs_sha256"].items())
    policy = read(POLICY)
    limit = 2 * policy["radius_per_side_m"]
    settings = yaml.safe_load(SELECTION_CONFIG.read_text())
    pools = read(POOLS)
    validate_pilot_pools(pools)
    assert (
        content_digest(pools) == "180653d504596bde8062345452e946e3b655534cc6c0a81aca5f49165da88b8a"
    )
    inventory, source_hashes = catalog(settings, pools)
    by_group = {}
    native = list(native_reference_rows())
    references = list(native)
    for source, rows in inventory.items():
        for group, coordinates in rows.items():
            references.append((source, group, coordinates))
            by_group.setdefault(group, []).append(source)
    config = pool_config(settings, set(by_group))
    group_rejections = Counter()
    geometry_rejections = []
    for seed in range(981302, 991302):
        scene = sample_scene(config, seed)
        if scene.group_id in by_group:
            group_rejections.update(by_group[scene.group_id])
            continue
        xml_sha, candidate = compiled_geometry(scene)
        comparisons = [separation(candidate, row) for row in references]
        nearest = min(comparisons, key=lambda row: row["axis_gap_m"])
        if nearest["axis_gap_m"] <= limit:
            geometry_rejections.append({"seed": seed, "known_neighbor": nearest})
            continue
        break
    else:
        raise RuntimeError("No statically separated candidate in the preregistered range")

    summary = {
        "physical_scope": "STATIC_DECLARED_GEOMETRY_ONLY",
        "source_readbacks": {
            str(path): file_hash(path)
            for path in (HISTORICAL, DEVELOPMENT, HISTORICAL_GROUPS, POLICY, POOLS)
        },
        "source_catalog_files_sha256": source_hashes,
        "reference_counts": {source: len(groups) for source, groups in inventory.items()},
        "native_or_derived_reference_counts": dict(Counter(source for source, _, _ in native)),
        "distinct_registered_group_count": len(by_group),
        "total_geometry_comparisons": len(comparisons),
        "seed": seed,
        "group_id": scene.group_id,
        "static_geometry": candidate,
        "scene_hash": scene.scene_hash,
        "compiled_xml_sha256": xml_sha,
        "minimum_required_axis_gap_m": limit,
        "nearest_reference": nearest,
        "group_rejections_by_source": dict(group_rejections),
        "geometry_rejections": geometry_rejections,
        "engine_reset_verified": False,
        "paid_execution_admitted": False,
        "formal_accepted": False,
    }
    args.output.mkdir(mode=0o700)
    for name, data in (
        ("summary.json", summary),
        ("candidate-scene.json", scene.model_dump(mode="json")),
        ("reference-comparisons.json", comparisons),
    ):
        with (args.output / name).open("x") as stream:
            json.dump(data, stream, indent=2, sort_keys=True)
            stream.write("\n")


if __name__ == "__main__":
    main()
