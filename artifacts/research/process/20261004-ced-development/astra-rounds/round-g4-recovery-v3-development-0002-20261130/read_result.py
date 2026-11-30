"""Cold-read the original allocation, complete payload inventory and separate version counts."""
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / ".git").exists())
sys.path.insert(0, str(ROOT / "src"))
from cloud_edge_robot_arm.research.protocol_evidence import _recovery
from cloud_edge_robot_arm.research.recovery_wall_readback import verify_recovery_wall_receipt

def read(path):
    return json.loads(path.read_bytes())

def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

plan = read(HERE / "preflight.json")
contract = read(HERE / "plan.json")
out = Path(contract["conditions"]["output"])
result = read(out / "result.json")
assert read(out / "execution-plan.json") == plan
assert read(HERE / "actual-cli.json") == result
assert result["g4_measured"] is result["formal_wall_accepted"] is False
files = {str(p.relative_to(out)): p for p in out.rglob("*") if p.is_file() and p != out/"result.json"}
assert result["payload_hashes"] == {k: digest(p) for k, p in files.items()}
assert result["retained_bytes"] == sum(p.stat().st_size for p in files.values())
wall = verify_recovery_wall_receipt(out, plan)
assert wall == result["wall_readback"]
try:
    _, proof = _recovery(out/"source", plan["row"], plan["fault"], read(Path(plan["input_directory"])/"recipe.json"))
    error = None
except (ValueError, OSError, KeyError, TypeError) as exc:
    proof = None
    error = f"{type(exc).__name__}: {exc}"
assert proof == result["proof"]
by_version = {}
seen = set()
for path in sorted(Path(plan["allocation_directory"]).glob("*.json")):
    entry = read(path)
    group = entry["assignment_id"]
    hist = read(Path(entry["output"])/"result.json")
    assert hist["assignment_id"] == group and hist["attempt"] == entry["attempt"]
    key = entry["protocol_hash"]
    version = {plan["protocol_hash"]: "v3", plan["predecessor_protocol_hash"]: "v2",
               plan["origin_protocol_hash"]: "v1"}[key]
    by_version.setdefault(version, []).append(dict(assignment=group, attempt=entry["attempt"],
                                                  status=hist["status"], allocation_sha256=digest(path)))
    seen.add(group)
assert result["attempted"] == len(seen)
print(json.dumps(dict(status=result["status"], reason=result["reason"], failures=result["failures"],
                      diagnostics=result["diagnostics"], wall=wall, physical=proof,
                      physical_readback_error=error, original_result_sha256=digest(out/"result.json"),
                      original_payload_members=len(files), retained_bytes=result["retained_bytes"],
                      assignments_by_version=by_version, unallocated=200-len(seen),
                      formal_wall_accepted=False, g4_measured=False), indent=2))
