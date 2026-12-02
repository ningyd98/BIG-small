"""Record the exact B0 trial sources listed in the frozen Git export."""

import argparse
import json
import stat
import subprocess
from hashlib import sha256
from pathlib import Path

PLAN = Path(__file__).with_name("plan.json")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def build(trial, output):
    plan = json.loads(PLAN.read_bytes())
    for name, expected in plan["inputs_sha256"].items():
        assert digest(Path(name)) == expected, name
    tree = subprocess.check_output(
        ["git", "ls-tree", "-rz", plan["baseline"], "--", *plan["export_scope"]]
    )
    assert sha256(tree).hexdigest() == plan["git_tree_list_sha256"]
    manifest = {}
    for row in tree.rstrip(b"\0").split(b"\0"):
        info, raw_name = row.split(b"\t", 1)
        mode, kind, oid = info.decode().split()
        name = raw_name.decode()
        relative = Path(name)
        assert name not in manifest and not relative.is_absolute() and ".." not in relative.parts
        assert kind == "blob" and mode in {"100644", "100755"}, name
        original = sha256(subprocess.check_output(["git", "cat-file", "blob", oid])).hexdigest()
        target = trial / relative
        assert stat.S_ISREG(target.lstat().st_mode) and target.resolve() == target, name
        assert bool(target.stat().st_mode & stat.S_IXUSR) == (mode == "100755"), name
        assert digest(relative) == original, name
        manifest[name] = {"baseline": original, "candidate": digest(target)}
    assert len(manifest) == plan["file_count"]
    changes = {
        name: value for name, value in manifest.items() if value["baseline"] != value["candidate"]
    }
    assert changes == plan["candidate_changes"]
    extras = {
        path.relative_to(trial).as_posix(): digest(path)
        for path in sorted(trial.rglob("*"))
        if path.is_file() and path.relative_to(trial).as_posix() not in manifest
    }
    assert sorted(extras) == sorted(plan["observed_extra_files"])
    with output.open("x") as stream:
        json.dump(manifest, stream, indent=2, sort_keys=True)
        stream.write("\n")
    return {
        "baseline_commit": plan["baseline"],
        "files": len(manifest),
        "candidate_changes": changes,
        "root_worktree_differences": 0,
        "excluded_ruff_generated_files_sha256": extras,
        "manifest_sha256": digest(output),
        "git_tree_sha256": sha256(tree).hexdigest(),
        "verified_plan_pins": len(plan["inputs_sha256"]),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trial", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.trial.resolve(), args.output.resolve()), indent=2, sort_keys=True))
