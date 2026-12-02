"""Resolve the archived JUnit identities against actual pytest collection."""

import json
import runpy
import sys
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree

import pytest
from _pytest.junitxml import mangle_test_address


def junit_identities(path):
    return [
        (case.get("classname", ""), case.get("name"))
        for case in ElementTree.parse(path).iter("testcase")
    ]


def unique_exact(expected, actual):
    if Counter(expected) != Counter(actual) or len(set(actual)) != len(actual):
        raise ValueError("collected identities differ from the reviewed unique regression nodes")


class Collect:
    def pytest_collection_finish(self, session):
        self.nodes = [(item.nodeid, item.path) for item in session.items]


def main():
    plan, reference, runtime, config, origin_plugin, digest, origin, output, *files = sys.argv[1:]
    runtime = Path(runtime).resolve(strict=True)
    assert runtime == Path.cwd()
    approved = json.loads(Path(plan).read_bytes())
    expected = junit_identities(Path(reference))
    assert expected == [(owner, case) for owner, case, result in approved["historical_cases"]]
    assert len(expected) == len(set(expected)) == 120
    assert any("[" in name for _, name in expected)
    extra = [(owner, case) for owner, case, result in approved["additional_cases"]]
    assert len(extra) == len(set(extra)) == 227 and not set(expected).intersection(extra)
    original = runpy.run_path(origin_plugin)["Origin"]
    collector = Collect()
    status = pytest.main(
        [
            "-c",
            config,
            "--rootdir",
            str(runtime),
            "-o",
            f"pythonpath={runtime / 'src'} {runtime}",
            "-p",
            "no:cacheprovider",
            "--collect-only",
            "-q",
            *files,
        ],
        plugins=[original(runtime, digest, Path(origin)), collector],
    )
    if status:
        return status
    by_identity = {}
    by_node = {}
    identities = []
    for node, path in collector.nodes:
        parts = mangle_test_address(node)
        identity = (".".join(parts[:-1]), parts[-1])
        identities.append(identity)
        by_identity[identity] = node
        by_node[node] = f"{path}{node}" if node.startswith("::") else node
    unique_exact(expected + extra, identities)
    for rejected in (
        expected[:-1],
        expected[:-1] + expected[:1],
        expected[:-1] + extra[:1],
        [(owner, case + "[alien]") for owner, case in expected[:1]] + expected[1:],
    ):
        try:
            unique_exact(expected, rejected)
        except ValueError:
            continue
        raise AssertionError("incorrect regression identities were accepted")
    selected = [by_identity[identity] for identity in expected]
    assert len(set(selected)) == 120
    with Path(output).open("x") as stream:
        json.dump(
            {
                "collected": len(identities),
                "negative_controls": 4,
                "nodes": selected,
                "selectors": [by_node[node] for node in selected],
            },
            stream,
            indent=2,
        )
        stream.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
