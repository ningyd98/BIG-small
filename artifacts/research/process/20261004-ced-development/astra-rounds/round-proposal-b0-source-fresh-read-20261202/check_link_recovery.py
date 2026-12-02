"""Compare original source admission with recovery after a native link refusal."""

import argparse
import errno
import json
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

from check_link_window import HERE, PREVIOUS, digest, support

from cloud_edge_robot_arm.vision.worker_owner import pin_worker_source_inventory


def restore(folder):
    folder.unlink()
    folder.with_name("held").rename(folder)


def evaluate(work, mode, locator):
    root = work / "root"
    folder = root / "shared"
    external = work / "external"
    folder.mkdir(parents=True)
    external.mkdir()
    name = support.FILENAME
    path = folder / name
    path.write_bytes(support.CONTENTS)
    (external / name).write_bytes(support.CONTENTS)
    relative = path.relative_to(root).as_posix()
    expected = {relative: digest(path)}
    original_inode = path.stat().st_ino
    folder.rename(folder.with_name("held"))
    folder.symlink_to(external, target_is_directory=True)
    linked_inode = path.stat().st_ino
    assert linked_inode != original_inode
    phases = []

    def restore_in_peer():
        result = subprocess.run(
            [sys.executable, __file__, "restore", str(folder)],
            check=True,
            capture_output=True,
            text=True,
            timeout=5,
        )
        assert not folder.is_symlink() and path.stat().st_ino == original_inode
        assert int(result.stdout) != support.os.getpid()
        phases.append("ordinary_ancestor_restored_by_independent_process")

    def pin():
        return dict(pin_worker_source_inventory(root, expected, required_paths={relative}))

    if mode == "original":
        check_link = Path.is_symlink

        def observe_leaf(candidate):
            result = check_link(candidate)
            if candidate == path:
                assert result is False and check_link(folder)
                phases.append("original_leaf_link_check_returned_false")
                restore_in_peer()
            return result

        with patch.object(Path, "is_symlink", observe_leaf):
            accepted = pin() == expected
    else:
        try:
            with locator.open_path(path):
                raise AssertionError("locator accepted an ancestor link")
        except OSError as error:
            assert error.errno == errno.ELOOP
            phases.append("native_full_path_returned_eloop")
            restore_in_peer()
            if mode == "fallback":
                accepted = pin() == expected
            else:
                accepted = False
    return {"accepted": accepted, "phases": phases}


def run(output, library):
    sys.addaudithook(support.no_network)
    inputs = json.loads((HERE / "plan.json").read_bytes())["inputs_sha256"]
    for path, expected in inputs.items():
        assert digest(Path(path)) == expected, path
    pins = json.loads((PREVIOUS / "open-reopen.public.json").read_bytes())
    assert library.is_absolute() and digest(library) == pins["local_helper_binary_sha256"]
    output.mkdir(mode=0o700)
    locator = support.SourceLocator(library)
    results = {
        mode: evaluate(output / mode, mode, locator)
        for mode in ("original", "fallback", "hold_refusal")
    }
    assert results["original"]["accepted"]
    assert results["fallback"]["accepted"]
    assert not results["hold_refusal"]["accepted"]
    receipt = {
        "helper_sha256": digest(library),
        "cases": results,
        "proof_scope": "ancestor restored after each implementation's first filesystem probe",
    }
    with (output / "result.json").open("x") as stream:
        json.dump(receipt, stream, indent=2, sort_keys=True)
        stream.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    operations = parser.add_subparsers(dest="operation", required=True)
    trial = operations.add_parser("run")
    trial.add_argument("output", type=Path)
    trial.add_argument("library", type=Path)
    peer = operations.add_parser("restore")
    peer.add_argument("folder", type=Path)
    args = parser.parse_args()
    if args.operation == "restore":
        restore(args.folder)
        print(support.os.getpid())
    else:
        run(args.output, args.library)
