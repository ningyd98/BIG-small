"""Read the independent AB/BA end states and report only source-guard evidence."""

import argparse
import hashlib
import json
from pathlib import Path
import statistics


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_run(root, label):
    folder = root / label
    ready, original = map(json.loads, (folder / "stdout").read_text().splitlines())
    assert ready == {"event": "READY_FOR_INDEPENDENT_WRITER"}
    assert (folder / "stderr").read_bytes() == b""
    host = read(folder / "host.json")
    writer = read(folder / "writer.json")
    assert host["exit"] == 0 and host["fd_members"] == 674
    assert writer["same_inode"] and writer["before"] != writer["after"]
    assert writer["process_exit"] == 0
    stable = original["stable"]
    assert stable["private_after_writer_matches"]
    assert stable["shared_bind_writer_refusal"] == "current source bytes differ from registered source"
    assert stable["role_sources"] == [15, 5, 13]
    assert len(stable["production_required_members"]) == 35
    assert len(stable["actual_python_members"]) == 151
    status = original["mount_evidence"]
    for target in ("/", "/release", "/ordinary"):
        assert "ro" in status["mounts"][target]["options"]
    for operation in ("rename_parent", "rename_leaf", "truncate", "parent_alias"):
        assert stable["mutation_controls"][operation] == 30
    assert stable["mutation_controls"]["nested_userns"]["subcommand_marker"]["stdout"] == ""
    assert original["authority_probe"]["tested"] is False
    timing = original["timing"]

    def measure(data):
        assert len(data) == 12 and min(data) > 0
        return {"median_ms": statistics.median(data) / 1e6, "max_ms": max(data) / 1e6}

    return dict(
        stable=stable, namespace=status, writer=writer, host=host,
        timings={key: measure(value) for key, value in timing["batches_ns"].items()},
        cold_ms={key: value / 1e6 for key, value in timing["cold_ns"].items()},
        evidence={name: sha(folder / name) for name in ("stdout", "stderr", "host.json", "writer.json")},
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--reverse", action="store_true")
    a = p.parse_args()
    labels = ("BA", "AB") if a.reverse else ("AB", "BA")
    runs = {label: load_run(a.root, label) for label in labels}
    assert runs["AB"]["stable"] == runs["BA"]["stable"]
    assert len({runs[label]["evidence"]["host.json"] for label in labels}) == 2
    assert len({runs[label]["evidence"]["stdout"] for label in labels}) == 2
    for label in labels:
        assert list(runs[label]["timings"]) == list(sorted(label))
        assert runs[label]["writer"]["process_exit"] == 0
    namespace_numbers_reused = runs["AB"]["namespace"]["namespaces"] == runs["BA"]["namespace"]["namespaces"]
    partial = a.root.with_name("readback54") / "partial/stdout"
    result = read(partial)
    assert result["scope"] == "EXACT_54_ONLY" and result["files"] == 54
    assert result["missing_module"] == "cloud_edge_robot_arm.contracts"
    with a.out.open("x") as out:
        json.dump(dict(
            scope="B0_SOURCE_VFS_DIAGNOSTIC", revision="416286920ece20bc7029e36eee42f25cef345a18",
            source_batch_size=18, source_members=54, isolated_full_release_files=674,
            first_missing_module_54_only=result["missing_module"], partial_readback_sha256=sha(partial),
            sequential_namespace_numbers_reused=namespace_numbers_reused,
            production_role_replacement=False, actual_cloud_requests=0, actions=0, physical_steps=0,
            formal_allocations=0, source_snapshot_is_not_signing_authority=True, runs=runs,
        ), out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
