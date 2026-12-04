"""Read-only freezer for the current product role lane."""
import hashlib
import json
from pathlib import Path

LIVE = Path(__file__).resolve().parents[1]
ROOT = Path("/home/ningyd/文档/ChatGPT/BIGsmall")
ROUNDS = ROOT / "artifacts/research/process/20261004-ced-development/astra-rounds"
PLAN = ROUNDS / "round-proposal-b0-current-41628692-sol-role-20261205/plan.json"
FROZEN = LIVE / "frozen"
ROLE_CONFIG = Path("configs/research/ced_roles.yaml")
HISTORICAL_0522 = Path("/tmp/bigsmall-g3-blind-frame.9kP0JY/live/role-evidence")
CLOSEST = (
    ROOT / "cache/research/proposal-all-tests-sol62-20261130"
    / "g3-workbench-v4-live-sol62-20261205/role/nominal/probe"
)
COMMIT = "416286920ece20bc7029e36eee42f25cef345a18"


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, data):
    with path.open("x") as stream:
        json.dump(data, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


def inventory(runtime):
    files = {}
    for path in sorted(runtime.rglob("*")):
        assert not path.is_symlink()
        if path.is_file():
            files[path.relative_to(runtime).as_posix()] = digest(path)
    return files


def validate_generation(runtime, *, lane):
    assert runtime == LIVE / "role-runtime" and lane == "role"
    plan = read(PLAN)
    inputs = plan.get("inputs")
    assert isinstance(inputs, dict) and len(inputs) == 21
    assert all(isinstance(name, str) and isinstance(expected, str)
               and len(expected) == 64 for name, expected in inputs.items())
    for name, expected in inputs.items():
        assert digest(ROOT / name) == expected, name
    manifest = read(FROZEN / "role-runtime.json")
    assert manifest["commit"] == COMMIT and manifest["plan_sha256"] == digest(PLAN)
    assert manifest["files"] == inventory(runtime)
    for name, expected in manifest["launcher_hashes"].items():
        assert digest(LIVE / name) == expected, name
    return manifest, manifest
