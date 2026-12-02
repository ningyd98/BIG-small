"""Re-run the experiment with only the scenario receipt expression corrected."""

import ast
import dataclasses
import json
import os
import sys
import types
from pathlib import Path

CURRENT = Path(__file__).resolve()
sys.path.insert(0, str(CURRENT.parent))
import probe_successor as endpoint_guard  # noqa: E402

original = endpoint_guard.parent
RECOVERY = original.HERE.parent / "round-proposal-b0-sealed-scenario-receipt-20261203/plan.json"
OUTPUT = original.CACHE / "b0-sealed-import-runtime-03"
GENERATED = OUTPUT.with_suffix(".generated.py")
ORIGINAL = original.HERE / "probe_project_load.py"
OLD_EXPRESSION = "sha(scenario.model_dump_json().encode())"
NEW_EXPRESSION = "scenario_fingerprint(scenario)"
POSE_FIELDS = {"object_pose", "target_region_pose"}


def scenario_values(scenario):
    from cloud_edge_robot_arm.contracts.models import Pose
    from cloud_edge_robot_arm.simulation.models import PhysicalScenarioConfig

    if type(scenario) is not PhysicalScenarioConfig:
        raise ValueError("expected the original PhysicalScenarioConfig")
    fields = dataclasses.asdict(scenario)
    assert fields.keys() == {field.name for field in dataclasses.fields(scenario)}
    for name in POSE_FIELDS:
        pose = fields[name]
        if type(pose) is not Pose:
            raise ValueError("unexpected scenario pose type")
        fields[name] = pose.model_dump(mode="json")
        assert fields[name] == getattr(scenario, name).model_dump(mode="json")
    if any(
        type(value) not in (str, int, float)
        for key, value in fields.items()
        if key not in POSE_FIELDS
    ):
        raise ValueError("unexpected scenario scalar type")
    return fields


def canonical_scenario(scenario):
    return json.dumps(
        scenario_values(scenario),
        sort_keys=True,
        ensure_ascii=False,
        allow_nan=False,
        separators=(",", ":"),
    ).encode("utf-8")


def scenario_fingerprint(scenario):
    return original.sha(canonical_scenario(scenario))


def generated_source():
    raw = ORIGINAL.read_text()
    (target,) = [
        node
        for node in ast.parse(raw).body
        if isinstance(node, ast.FunctionDef) and node.name == "measure_core"
    ]
    assert (
        sum(
            isinstance(node, ast.Call) and ast.unparse(node) == OLD_EXPRESSION
            for node in ast.walk(target)
        )
        == 1
    )
    assert raw.count(OLD_EXPRESSION) == 1 and NEW_EXPRESSION not in raw
    repaired = raw.replace(OLD_EXPRESSION, NEW_EXPRESSION, 1)
    assert repaired.replace(NEW_EXPRESSION, OLD_EXPRESSION, 1) == raw
    return repaired.encode("utf-8")


def source_controls(source):
    original.begin_child(original.TREE)
    from cloud_edge_robot_arm.research import pilot_worker
    from cloud_edge_robot_arm.simulation.config import SimulatorConfig

    registration = original.read(original.RUN / "native/registration.json")
    scene = pilot_worker.SceneSpec.model_validate(registration["scene"])
    config = SimulatorConfig(seed=scene.seed, domain_randomization=False)
    xml, scenario = pilot_worker.compile_pilot_scene(scene, config)
    initial = canonical_scenario(scenario)
    assert json.loads(initial) == scenario_values(scenario)
    assert canonical_scenario(scenario) == initial
    repeated_xml, repeated = pilot_worker.compile_pilot_scene(scene, config)
    assert original.sha(xml.encode()) == registration["scene_xml_sha256"]
    assert xml == repeated_xml and initial == canonical_scenario(repeated)
    invalid = dataclasses.replace(scenario, table_height_m=float("nan"))
    original.refused(lambda: canonical_scenario(invalid), ValueError)
    return {
        "inputs": len(scenario_values(scenario)),
        "pose_fields": sorted(POSE_FIELDS),
        "original_launcher_sha256": original.sha(ORIGINAL.read_bytes()),
        "generated_launcher_sha256": original.sha(source),
        "compiled_xml_sha256": original.sha(xml.encode()),
        "scenario_sha256": original.sha(initial),
        "nonfinite_refused": True,
    }


def execute(source):
    core = types.ModuleType("b0_sealed_project_load_recovered")
    core.__file__ = str(ORIGINAL)
    core.scenario_fingerprint = scenario_fingerprint
    exec(compile(source, str(GENERATED), "exec"), core.__dict__)
    core.OUTPUT = OUTPUT
    core.offline_endpoint = endpoint_guard.offline_endpoint
    core.__file__ = str(CURRENT)
    core.main()


def main():
    os.umask(0o077)
    sys.addaudithook(original.reject_network)
    for path in (RECOVERY, endpoint_guard.RECOVERY_FILE):
        for name, sha in original.read(path)["input_sha256"].items():
            assert original.sha((original.ROOT / name).read_bytes()) == sha, name
    source = generated_source()
    if sys.argv[1:2] == ["scenario-controls"]:
        print(json.dumps(source_controls(source), sort_keys=True))
        return
    if sys.argv[1:2] == ["run"]:
        endpoint_guard.endpoint_controls()
        with GENERATED.open("xb") as stream:
            stream.write(source)
    assert GENERATED.read_bytes() == source
    execute(source)


if __name__ == "__main__":
    main()
