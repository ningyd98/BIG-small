"""Run one reviewed recorder/worker suite with explicit isolated source provenance."""

import hashlib
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
FILES = (
    "test_mujoco_execution_guard_v1.py",
    "test_native_reset_capture_v2.py",
    "test_pilot_visual_worker.py",
    "test_rgbd_capture_session.py",
    "test_visual_raw_recorder_transform.py",
    "test_visual_raw_recorder_v3.py",
    "test_visual_worker_owner.py",
    "test_visual_worker_runtime.py",
)
BACKEND = "src/cloud_edge_robot_arm/simulation/mujoco/backend.py"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Readback:
    def __init__(self, tree, manifest, output):
        self.tree = tree
        self.manifest = manifest
        self.output = output

    def pytest_collection_finish(self, session):
        self.nodes = [item.nodeid for item in session.items]
        assert len(set(self.nodes)) == len(self.nodes) and self.nodes

    def pytest_sessionfinish(self, session, exitstatus):
        modules = {}
        for name, module in tuple(sys.modules.items()):
            file = getattr(module, "__file__", None)
            if file and (
                name == "cloud_edge_robot_arm" or name.startswith("cloud_edge_robot_arm.")
            ):
                path = Path(file).resolve(strict=True)
                relative = path.relative_to(self.tree).as_posix()
                modules[name] = {"file": relative, "sha256": sha(path)}
                assert modules[name]["sha256"] == self.manifest[relative]
        assert modules["cloud_edge_robot_arm.simulation.mujoco.backend"]["file"] == BACKEND
        with self.output.open("x") as stream:
            json.dump(
                {"nodes": self.nodes, "modules": modules, "pytest_exit": int(exitstatus)},
                stream,
                sort_keys=True,
                indent=2,
            )
            stream.write("\n")


if __name__ == "__main__":
    arm, storage, stage = sys.argv[1:]
    directory = Path(storage).resolve(strict=True)
    tree = directory / arm
    assert sys.flags.isolated and sys.dont_write_bytecode and Path.cwd() == tree
    assert stage in {"collect", "execute"}
    manifests = json.loads((directory / "source-manifests.json").read_bytes())
    expected = manifests[("baseline", "candidate").index(arm)]
    assert all(
        sha(tree / path) == expected[path] for path in [BACKEND, *(f"tests/{p}" for p in FILES)]
    )
    sys.path[:0] = [str(tree / "src"), str(tree)]
    audit = Readback(tree, expected, directory / f"{arm}.{stage}.source.json")
    if stage == "collect":
        selection = ["--collect-only", *(f"tests/{name}" for name in FILES)]
    else:
        collection = [
            json.loads((directory / f"{name}.collect.source.json").read_bytes())
            for name in ("baseline", "candidate")
        ]
        assert collection[0]["nodes"] == collection[1]["nodes"]
        selection = [
            "--basetemp",
            str(directory / f"{arm}.tmp"),
            "--junitxml",
            str(directory / f"{arm}.xml"),
            *collection[0]["nodes"],
        ]
    sys.exit(
        pytest.main(
            [
                "-q",
                "-p",
                "no:cacheprovider",
                "-c",
                str(tree / "pyproject.toml"),
                "--rootdir",
                str(tree),
                "-o",
                f"pythonpath={tree / 'src'} {tree}",
                *selection,
            ],
            plugins=[audit],
        )
    )
