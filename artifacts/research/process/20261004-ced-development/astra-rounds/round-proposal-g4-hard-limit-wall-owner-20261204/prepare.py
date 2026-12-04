"""Bind an independently identified development-only fixture to private outputs."""
import hashlib
import json
import sys
from pathlib import Path

from cloud_edge_robot_arm.datasets.rgbd.models import SceneSpec, canonical_json, content_digest

ROOT = Path(sys.argv[1]).resolve(strict=True)
TEMPLATE = Path(sys.argv[2]).resolve(strict=True)

def write(path, value):
    with path.open("x") as stream:
        stream.write(canonical_json(value) + "\n")

template = json.loads(TEMPLATE.read_bytes())
row = template["row"]
scene = row["scene"]
scene.update(seed=98710, group_id="G4_dev_hard_limit_98710")
scene["scene_parameters"]["target"]["position"][:2] = [0.47, -0.07]
row["scene_hash"] = content_digest(SceneSpec.model_validate(scene).model_dump(mode="json"))
config = template["config"] | {"camera_width": 80, "camera_height": 60}
asset = ROOT / "export" / config["model_path"]
assert hashlib.sha256(asset.read_bytes()).hexdigest() == scene["asset_family_hash"]
budget = template["budgets"] | {"wall_s": 40.0, "retained_bytes": 64 * 1024**2}
fault = template["fault"]
fault["parameters"]["duration_s"] = config["physics_dt_s"] * 3
common = {
    "scope": "HARD_LIMIT_WALL_OWNER_DEVELOPMENT_ONLY",
    "previous_template_sha256": hashlib.sha256(TEMPLATE.read_bytes()).hexdigest(),
    "candidate_manifest_sha256": hashlib.sha256(
        (ROOT / "audit/export.sha256").read_bytes()).hexdigest(),
    "schema_version": "ced.recovery-generation.v5",
    "row": row, "config": config, "budgets": budget, "fault": fault,
    "settle_steps": 5, "wall_contract": template["wall_contract"],
    "diagnostic_step_cap": 25,
    "fixtures": {"fault": {"right_m": 0.0399, "velocity_m_s": 0.32}, "safe": None},
    "eligible": False, "attempt": 1,
}
protocol = ROOT / "inputs/protocol.json"
write(protocol, common)
protocol_hash = hashlib.sha256(protocol.read_bytes()).hexdigest()
assert protocol_hash != template["protocol_hash"]
for mode in ("fault", "safe"):
    assignment = f"dev-wall-stop-{mode}"
    output = ROOT / mode
    output.mkdir(mode=0o700)
    work = dict(common, row=row | {"assignment_id": assignment}, protocol_hash=protocol_hash,
                allocation_directory=str(ROOT / "inputs/allocations"),
                input_directory=str(ROOT / "inputs"), case=mode)
    write(ROOT / "inputs" / f"{mode}.json", work)
    write(ROOT / "inputs/allocations" / f"{assignment}-attempt-1.json", {
        "assignment_id": assignment, "attempt": 1, "state": "ALLOCATED",
        "protocol_hash": protocol_hash, "output": str(output),
    })
print(protocol_hash)
