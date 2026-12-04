"""Read consumed R439 archives using only their original source generation."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(parent for parent in HERE.parents if (parent / ".git").exists())
STAGES = (
    "round468-current-teacher-first-full-runtime-20261108",
    "round470-teacher-monitor-transient-file-race-20261108",
)
PREFIXES = ("src", "scripts", "configs", "assets", "pyproject.toml")
RESUME = Path("/tmp/g3-r439-cold-launch.1qaw5a/readback")
META_PLAN = HERE.parent / "round-proposal-g3-r439-readback-meta-schema-20261204/plan.json"
ENTRY = '''import hashlib,json,runpy,sys
from pathlib import Path
tree, inventory, receipt, script, *args = sys.argv[1:]
tree = Path(tree)
inventory = json.loads(Path(inventory).read_bytes())
sys.path[:0] = [str(tree/"src"), str(tree)]
sys.argv = [script, *args]
try:
    runpy.run_path(script, run_name="__main__")
finally:
    imports = {}
    for name, module in list(sys.modules.items()):
        if name == "cloud_edge_robot_arm" or name.startswith("cloud_edge_robot_arm."):
            path = getattr(module, "__file__", None)
            if path is None:
                continue
            path = Path(path).resolve(strict=True)
            relative = path.relative_to(tree).as_posix()
            observed = hashlib.sha256(path.read_bytes()).hexdigest()
            assert inventory[relative] == observed, name
            imports[name] = {"path": relative, "sha256": observed}
    assert imports
    Path(receipt).write_text(json.dumps(imports, indent=2, sort_keys=True)+"\\n")
'''


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def dump(path, value):
    with path.open("x") as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write("\n")


def full_sources(commit, destination):
    listing = subprocess.check_output(
        ["git", "ls-tree", "-rz", "--full-tree", commit, "--", *PREFIXES], cwd=ROOT,
    )
    inventory = {}
    with subprocess.Popen(["git", "cat-file", "--batch"], cwd=ROOT,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as git:
        for row in listing.split(b"\0"):
            if not row:
                continue
            head, name = row.split(b"\t", 1)
            mode, kind, oid = head.split()
            rel = Path(name.decode())
            assert mode in (b"100644", b"100755") and kind == b"blob"
            assert not rel.is_absolute() and ".." not in rel.parts
            git.stdin.write(oid + b"\n")
            git.stdin.flush()
            found, encoding, length = git.stdout.readline().split()
            assert found == oid and encoding == b"blob"
            body = git.stdout.read(int(length))
            assert len(body) == int(length) and git.stdout.read(1) == b"\n"
            assert not body.startswith(b"version https://git-lfs.github.com/spec/v1\n")
            path = destination / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                stream.write(body)
            path.chmod(0o444 if mode == b"100644" else 0o555)
            inventory[rel.as_posix()] = hashlib.sha256(body).hexdigest()
        git.stdin.close()
        assert git.wait() == 0
    return inventory


def original_inventory(location, output):
    pinned = read(location)["files"]
    checked = {}
    for row in pinned:
        path = ROOT / row["path"]
        assert path.is_relative_to(output) and path.resolve(strict=True) == path
        info = path.stat()
        assert info.st_size == row["bytes"]
        if row["sha256"] is None:
            assert ".db" in path.name
            checked[row["path"]] = {"size": info.st_size, "mtime_ns": info.st_mtime_ns}
        else:
            assert sha(path) == row["sha256"]
            checked[row["path"]] = row["sha256"]
    assert set(checked) == {
        path.relative_to(ROOT).as_posix() for path in output.rglob("*") if path.is_file()
    }
    return checked


def run_reader(tree, inventory, protocol, original, directory, *, resume_completed=False):
    if not resume_completed:
        directory.mkdir(mode=0o700)
    receipt = directory / "imports.json"
    result = directory / "readout"
    interpreter = Path(sys.executable).absolute()
    args = [
        "/usr/bin/bwrap", "--unshare-net", "--die-with-parent", "--clearenv",
        "--setenv", "LANG", "C.UTF-8", "--setenv", "OPENBLAS_NUM_THREADS", "1",
        "--ro-bind", "/usr", "/usr", "--ro-bind", "/lib", "/lib", "--ro-bind", "/lib64", "/lib64",
        "--ro-bind", "/etc/ld.so.cache", "/etc/ld.so.cache",
        "--ro-bind", "/etc/localtime", "/etc/localtime", "--proc", "/proc", "--dev", "/dev",
        "--ro-bind", str(ROOT / ".venv"), str(ROOT / ".venv"),
        "--ro-bind", str(tree), str(tree),
        "--ro-bind", str(inventory), str(inventory),
        "--ro-bind", str(protocol), str(protocol),
        "--ro-bind", str(original), str(original),
        "--bind", str(directory), str(directory),
        "--chdir", str(tree),
        str(interpreter), "-I", "-B", "-c", ENTRY, str(tree), str(inventory),
        str(receipt), str(tree / "scripts/collect_native_calibration.py"),
        "--verify", "--protocol", str(protocol), "--output", str(result),
    ]
    if resume_completed:
        assert directory == RESUME / "round468/first"
        assert read(directory / "argv.json") == args
        assert (directory / "exit").read_text() == "0\n"
        assert (directory / "stderr").stat().st_size == 0
        assert json.loads((directory / "stdout").read_bytes())["assigned_groups"] == 9
        imported = read(receipt)
        full_inventory = read(inventory)
        assert len(imported) == 130
        for row in imported.values():
            assert full_inventory[row["path"]] == row["sha256"] == sha(tree / row["path"])
        return result
    dump(directory / "argv.json", args)
    with (directory / "stdout").open("xb") as out, (directory / "stderr").open("xb") as err:
        process = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                                 close_fds=True, timeout=70, check=False)
    (directory / "exit").write_text(f"{process.returncode}\n")
    if process.returncode:
        raise RuntimeError((directory / "stderr").read_text())
    return result


def validate_historical_after(pin, after, stage):
    payload = read(after)
    expected = 71 if stage.startswith("round468-") else 645
    assert payload["status"] == "UNCHANGED" and payload["input_manifest_sha256"] == sha(pin)
    if expected == 71:
        assert payload["verified_non_database_sha256"] == expected
        assert payload["database_stat_only"] is True
    else:
        assert payload["non_database_files_sha256_verified"] == expected
        assert payload["database_contents_read"] is False
    rows = read(pin)["files"]
    assert len(rows) == expected + 2 and sum(row["sha256"] is not None for row in rows) == expected


def parse_stage(history, protocol, original, tree, inventory, work, *, reuse_first=False):
    pin = history / "actual/read-input-pin.json"
    validate_historical_after(pin, history / "actual/read-input-after.json", history.name)
    protocol_before = sha(protocol / "protocol.json")
    original_claim = sha(protocol / "claims/native-r439-0001.json")
    snapshots = []
    readouts = []
    for pass_name in ("first", "second"):
        before = original_inventory(pin, original)
        reused = pass_name == "first" and reuse_first
        stamp = "resume-current-stat" if reused else "before"
        dump(work / f"{pass_name}-{stamp}.json", before)
        result = run_reader(tree, inventory, protocol, original, work / pass_name, resume_completed=reused)
        after = original_inventory(pin, original)
        dump(work / f"{pass_name}-after.json", after)
        assert before == after
        assert sha(protocol / "protocol.json") == protocol_before
        assert original_claim == sha(protocol / "claims/native-r439-0001.json")
        readouts.append(result)
        snapshots.append({"pass": pass_name, "reused_finished_process": reused,
                          "pre_invocation_database_stat_preserved": not reused})
    first, second = readouts
    row = {}
    for name in ("groups.json", "diagnostics.json"):
        assert (first / name).read_bytes() == (second / name).read_bytes()
        historic = history / "actual/readout" / name
        old_bytes_equal = historic.read_bytes() == (first / name).read_bytes()
        row[name] = {"replayed": sha(first / name), "historical": sha(historic),
                     "historical_matches": old_bytes_equal}
        if not old_bytes_equal:
            row[name]["first_differing_data"] = first_difference(read(historic), read(first / name))
    groups = read(first / "groups.json")
    diag = read(first / "diagnostics.json")
    assert diag["joint_bound_m"] is None and len(groups) == 9
    assert all(item["state"] == "NOT_RUN" for item in groups[1:])
    return {"raw_files_verified": len(before), "timestamps_and_hashes_preserved": True,
            "live_snapshot_boundaries": snapshots,
            "assignment_id": groups[0]["assignment_id"], "assigned_groups": len(groups),
            "joint_bound_m": diag["joint_bound_m"],
            "first_group": groups[0], "other_groups": [item["state"] for item in groups[1:]],
            "pair_of_independent_reads": row,
            "observed_module_hashes": sha(work / "first/imports.json")}


def first_difference(previous, current, path="$"):
    if previous == current:
        return None
    if isinstance(previous, dict) and isinstance(current, dict):
        for key in sorted(previous.keys() | current.keys()):
            found = first_difference(previous.get(key), current.get(key), f"{path}.{key}")
            if found is not None:
                return found
    elif isinstance(previous, list) and isinstance(current, list) and len(previous) == len(current):
        for index, (a, b) in enumerate(zip(previous, current, strict=True)):
            found = first_difference(a, b, f"{path}[{index}]")
            if found is not None:
                return found
    return {"field": path, "historical": previous, "replayed": current}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    path = cli.parse_args().output.absolute()
    assert path.is_relative_to("/tmp") and path.resolve() == path
    resume = path == RESUME
    if not resume:
        path.mkdir(mode=0o700)
    plan = read(HERE / "plan.json")
    for current_plan in (plan, read(META_PLAN)):
        for name, expected in current_plan["inputs_sha256"].items():
            changed_runner = (ROOT / name) == Path(__file__).resolve()
            # The meta plan pins the archived buggy supervisor. Its edited entry
            # is deliberately different, but the completed child command is exact.
            if not changed_runner:
                assert sha(ROOT / name) == expected, name
    tree = path / "runtime"
    manifest = path / "source-inventory.json"
    if resume:
        inventory = read(manifest)
        actual = {item.relative_to(tree).as_posix(): sha(item)
                  for item in tree.rglob("*") if item.is_file() and not item.is_symlink()}
        assert actual == inventory
    else:
        tree.mkdir()
        inventory = full_sources(plan["historical_commit"], tree)
        dump(manifest, inventory)
    report = {"commit": plan["historical_commit"], "registered_sources": 423,
              "exported_files": len(inventory), "stages": {}, "new_assignments": 0, "new_physics": 0}
    for stage in STAGES:
        history = HERE.parent / stage
        protocol = history / "actual/protocol"
        registered = read(protocol / "protocol.json")
        source = registered["source_hashes"]
        assert len(source) == 423
        assert all(inventory[path] == value for path, value in source.items())
        assert {p for p in inventory if p.startswith("src/cloud_edge_robot_arm/") and p.endswith(".py")} == {
            p for p in source if p.startswith("src/cloud_edge_robot_arm/") and p.endswith(".py")
        }
        allocation = read(protocol / "claims/native-r439-0001.json")
        original = Path(allocation["output"])
        work = path / stage.split("-")[0]
        reuse_first = resume and stage.startswith("round468-")
        if not reuse_first:
            work.mkdir()
        report["stages"][stage] = parse_stage(
            history, protocol, original, tree, manifest, work, reuse_first=reuse_first,
        )
    assert set(s["assignment_id"] for s in report["stages"].values()) == {"native-r439-0001"}
    dump(path / "summary.json", report)
    print(json.dumps({key: {scope: stage[scope] for scope in (
        "assigned_groups", "joint_bound_m", "raw_files_verified", "pair_of_independent_reads"
    )} for key, stage in report["stages"].items()}))


if __name__ == "__main__":
    main()
