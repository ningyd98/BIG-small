"""Verify the candidate's loaded producer in the same pytest process."""

import hashlib
import json
import sys
from pathlib import Path

import pytest


class Origin:
    def __init__(self, runtime, digest, output):
        self.runtime = runtime
        self.digest = digest
        self.output = output

    def pytest_sessionstart(self, session):
        from cloud_edge_robot_arm.research import protocol_generation

        source = Path(protocol_generation.__file__).resolve()
        expected = self.runtime / "src/cloud_edge_robot_arm/research/protocol_generation.py"
        actual_sha = hashlib.sha256(source.read_bytes()).hexdigest()
        with self.output.open("x") as stream:
            json.dump(
                {
                    "imported_file": str(source),
                    "sha256": actual_sha,
                    "python": sys.executable,
                    "configuration": str(session.config.inipath),
                    "rootdir": str(session.config.rootpath),
                    "sys_path": sys.path,
                },
                stream,
                indent=2,
                sort_keys=True,
            )
            stream.write("\n")
        assert source == expected and actual_sha == self.digest


if __name__ == "__main__":
    runtime, configuration, expected_digest, output, *arguments = sys.argv[1:]
    root = Path(runtime).resolve(strict=True)
    assert root == Path.cwd()
    sys.exit(
        pytest.main(
            [
                "-c",
                configuration,
                "--rootdir",
                str(root),
                "-o",
                f"pythonpath={root / 'src'} {root}",
                "-p",
                "no:cacheprovider",
                *arguments,
            ],
            plugins=[Origin(root, expected_digest, Path(output))],
        )
    )
