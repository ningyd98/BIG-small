"""Record file and ancestor checks against controlled changes in private source trees."""

import argparse
import hashlib
import json
import os
from pathlib import Path
from unittest.mock import patch

from cloud_edge_robot_arm.vision.worker_owner import pin_worker_source_inventory

CHANGE_CASES = {
    "parent_symlink",
    "missing_parent",
    "file_symlink",
    "same_size_changed_bytes",
    "identical_replacement",
    "read_error",
}
VALID_CASES = {"unchanged", "identical_replacement"}


def relative(path, base):
    if path.is_relative_to(base):
        return path.relative_to(base).as_posix()
    if base.is_relative_to(path):
        return f"ancestor:{len(base.parts) - len(path.parts)}"
    return path.as_posix()


def swap(case, root, alternate):
    folder = root / "nested" / "shared"
    if case in ("parent_symlink", "missing_parent"):
        folder.rename(root / "old-directory")
        if case == "parent_symlink":
            folder.symlink_to(alternate, target_is_directory=True)
        return
    target = folder / "b.py"
    if case == "file_symlink":
        replacement = folder / "link-replacement"
        replacement.symlink_to(alternate / "b.py")
        replacement.replace(target)
    elif case in ("same_size_changed_bytes", "identical_replacement"):
        original = target.stat()
        bytes_ = b"diff\n" if case == "same_size_changed_bytes" else b"beta\n"
        assert len(bytes_) == original.st_size
        replacement = folder / "regular-replacement"
        replacement.write_bytes(bytes_)
        os.utime(replacement, ns=(original.st_atime_ns, original.st_mtime_ns))
        replacement.replace(target)
        current = target.stat()
        assert current.st_size == original.st_size and current.st_mtime_ns == original.st_mtime_ns


def evaluate(case, suite):
    directory = suite / case
    root = directory / "root"
    folder = root / "nested" / "shared"
    folder.mkdir(parents=True)
    alternate = directory / "alternate"
    alternate.mkdir()
    sources = {}
    for name, value in (("a.py", b"alpha\n"), ("b.py", b"beta\n"), ("c.py", b"gamma\n")):
        (alternate / name).write_bytes(value)
        (folder / name).write_bytes(value)
        sources[f"nested/shared/{name}"] = hashlib.sha256(value).hexdigest()
    requested = set(sources)
    observed = root
    if case == "root_ancestor_alias":
        alias = directory / "alias"
        alias.symlink_to(root, target_is_directory=True)
        observed = alias / ".." / "root"
    elif case == "missing_required":
        requested.add("nested/shared/missing.py")
    elif case in ("absolute", "duplicate_separator", "backslash"):
        original = "nested/shared/b.py"
        alternate_name = {
            "absolute": "/nested/shared/b.py",
            "duplicate_separator": "nested//shared/b.py",
            "backslash": "nested\\shared\\b.py",
        }[case]
        sources[alternate_name] = sources.pop(original)
        requested = set(sources)
    original_symlink = Path.is_symlink
    original_read = Path.read_bytes
    actions = []
    altered = False

    def is_symlink(path):
        actions.append(["link", relative(path, suite)])
        return original_symlink(path)

    def read(path):
        nonlocal altered
        name = relative(path, suite)
        actions.append(["read", name])
        if path == folder / "b.py" and case == "read_error":
            raise OSError("controlled source read failure")
        body = original_read(path)
        if not altered and path == folder / "a.py" and case in CHANGE_CASES:
            altered = True
            swap(case, root, alternate)
        return body

    outcomes = []
    with patch.object(Path, "is_symlink", is_symlink), patch.object(Path, "read_bytes", read):
        for _ in range(2):
            actions.clear()
            try:
                found = pin_worker_source_inventory(observed, sources, required_paths=requested)
            except (ValueError, OSError, TypeError) as err:
                assert case not in VALID_CASES
                outcomes.append(
                    {"error": type(err).__name__, "message": str(err), "actions": actions[:]}
                )
            else:
                assert case in VALID_CASES and dict(found) == sources
                outcomes.append({"source_hashes": dict(found), "actions": actions[:]})
    return outcomes


def main(root):
    root.mkdir(mode=0o700)
    fixed = (
        "unchanged",
        "root_ancestor_alias",
        "missing_required",
        "absolute",
        "duplicate_separator",
        "backslash",
    )
    results = {case: evaluate(case, root) for case in (*fixed, *sorted(CHANGE_CASES))}
    with (root / "result.json").open("x") as stream:
        json.dump(results, stream, sort_keys=True, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    main(parser.parse_args().output)
