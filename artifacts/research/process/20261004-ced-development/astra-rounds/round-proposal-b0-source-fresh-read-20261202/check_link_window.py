"""Compare the containment rejection at the old and proposed source boundaries."""

import argparse
import hashlib
import json
import stat
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

from cloud_edge_robot_arm.vision.worker_owner import pin_worker_source_inventory

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "round-proposal-b0-source-lexical-open-20261202"
sys.path.insert(0, str(PREVIOUS))
import check_source_reopen as support  # noqa: E402


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def swap_folder(folder, outside):
    folder.rename(folder.with_name("previous"))
    folder.symlink_to(outside, target_is_directory=True)


def evaluate(parent, mode, locator):
    root, external = parent / "root", parent / "external"
    folder = root / "shared"
    folder.mkdir(parents=True)
    external.mkdir()
    path = folder / support.FILENAME
    path.write_bytes(support.CONTENTS)
    (external / support.FILENAME).write_bytes(support.CONTENTS)
    expected = digest(path)
    name = path.relative_to(root).as_posix()
    transitions = []

    def swap():
        subprocess.run(
            [sys.executable, __file__, "swap", str(folder), str(external)],
            check=True,
            timeout=5,
        )
        assert folder.is_symlink() and not path.resolve().is_relative_to(root)
        transitions.append("external_same_bytes_link_installed")

    if mode in ("old_before_containment", "old_after_containment"):
        if mode == "old_before_containment":
            base = Path.is_file

            def original(self):
                result = base(self)
                if self == path:
                    assert result
                    swap()
                return result

            method = "is_file"
        else:
            base = Path.read_bytes

            def original(self):
                if self == path:
                    swap()
                return base(self)

            method = "read_bytes"
        with patch.object(Path, method, original):
            try:
                value = pin_worker_source_inventory(root, {name: expected}, required_paths={name})
            except ValueError as err:
                outcome = {"accepted": False, "reason": str(err)}
            else:
                outcome = {"accepted": dict(value) == {name: expected}}
    else:
        with locator.open_path(path) as fd:
            assert stat.S_ISREG(support.os.fstat(fd).st_mode)
        swap()
        if mode == "locator_with_containment" and (
            not path.is_file() or not path.resolve().is_relative_to(root)
        ):
            outcome = {
                "accepted": False,
                "reason": "regular source inside registered root required",
            }
        else:
            outcome = {"accepted": digest(path) == expected}
    assert transitions == ["external_same_bytes_link_installed"]
    return outcome | {"transition": transitions[0]}


def run(output, library):
    sys.addaudithook(support.no_network)
    inputs = json.loads((HERE / "plan.json").read_bytes())["inputs_sha256"]
    for path, expected in inputs.items():
        assert digest(Path(path)) == expected, path
    receipt = json.loads((PREVIOUS / "open-reopen.public.json").read_bytes())
    assert digest(library) == receipt["local_helper_binary_sha256"]
    output.mkdir(mode=0o700)
    locator = support.SourceLocator(library)
    results = {
        mode: evaluate(output / mode, mode, locator)
        for mode in (
            "old_before_containment",
            "locator_only",
            "locator_with_containment",
            "old_after_containment",
        )
    }
    assert not results["old_before_containment"]["accepted"]
    assert results["locator_only"]["accepted"]
    assert results["locator_with_containment"] == results["old_before_containment"]
    assert results["old_after_containment"]["accepted"]
    with (output / "result.json").open("x") as stream:
        json.dump(results, stream, sort_keys=True, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main_parser = argparse.ArgumentParser(description=__doc__)
    operations = main_parser.add_subparsers(dest="operation", required=True)
    trial = operations.add_parser("run")
    trial.add_argument("output", type=Path)
    trial.add_argument("library", type=Path)
    peer = operations.add_parser("swap")
    peer.add_argument("folder", type=Path)
    peer.add_argument("external", type=Path)
    args = main_parser.parse_args()
    if args.operation == "swap":
        swap_folder(args.folder, args.external)
    else:
        run(args.output, args.library)
