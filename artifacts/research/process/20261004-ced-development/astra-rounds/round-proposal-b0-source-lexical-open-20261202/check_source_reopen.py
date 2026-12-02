"""Check Linux lookup capabilities and compare retained and reopened source files."""

import argparse
import ctypes
import errno
import hashlib
import json
import os
import stat
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

from cloud_edge_robot_arm.vision.worker_owner import pin_worker_source_inventory

HERE = Path(__file__).resolve().parent
CONTENTS = b"original guard source\n"
CHANGED = b"changed! guard source\n"
FILENAME = "worker.py"


def verify_inputs():
    pins = json.loads((HERE / "plan.json").read_bytes())["inputs_sha256"]
    for path, expected in pins.items():
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == expected, path


def no_network(event, _):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
        raise PermissionError("controlled source replacement is local only")


def release_checked(fd):
    os.close(fd)
    try:
        os.fstat(fd)
    except OSError as err:
        assert err.errno == errno.EBADF
    else:
        raise AssertionError("source locator descriptor remained open")


class SourceLocator:
    def __init__(self, path):
        api = ctypes.CDLL(str(path.resolve()), use_errno=True)
        self.open = api.locate_source_without_links
        self.open.argtypes = [ctypes.c_char_p]
        self.open.restype = ctypes.c_int

    @contextmanager
    def open_path(self, path):
        fd = self.open(os.fsencode(path))
        if fd < 0:
            code = ctypes.get_errno()
            raise OSError(code, os.strerror(code), path)
        try:
            yield fd
        finally:
            release_checked(fd)


def capability(locator, work):
    source = work / "regular.py"
    source.write_bytes(CONTENTS)
    folder = work / "sub"
    folder.mkdir()
    leaf = work / "leaf.py"
    leaf.symlink_to(source)
    (folder / "worker.py").write_bytes(CONTENTS)
    parent = work / "alias"
    parent.symlink_to(folder, target_is_directory=True)
    fifo = work / "fifo"
    os.mkfifo(fifo)
    with locator.open_path(source) as fd:
        assert stat.S_ISREG(os.fstat(fd).st_mode) and not os.get_inheritable(fd)
    with locator.open_path(fifo) as fd:
        assert stat.S_ISFIFO(os.fstat(fd).st_mode)
    blocked = {}
    for name, path in (("leaf", leaf), ("parent", parent / "worker.py")):
        try:
            with locator.open_path(path):
                raise AssertionError("symbolic link unexpectedly opened")
        except OSError as err:
            assert err.errno == errno.ELOOP
            blocked[name] = errno.errorcode[err.errno]
    return {
        "regular_file_type_verified": True,
        "linked_paths_rejected": blocked,
        "fifo_type_detected_with_path_only_descriptor": True,
        "descriptors_closed": True,
    }


def replace_peer(variant, root, replacement):
    if variant == "directory":
        root.rename(root.with_name("retired"))
        replacement.rename(root)
    else:
        replacement.replace(root / FILENAME)


def prepare_change(directory, kind):
    directory.mkdir()
    root = directory / "root"
    root.mkdir()
    target = root / FILENAME
    target.write_bytes(CONTENTS)
    initial = target.stat()
    replacement = directory / "new"
    if kind == "directory":
        replacement.mkdir()
        candidate = replacement / FILENAME
    else:
        candidate = replacement
    candidate.write_bytes(CHANGED)
    os.utime(candidate, ns=(initial.st_atime_ns, initial.st_mtime_ns))
    return root, replacement


def replacement_barrier(kind, root, replacement):
    original = (root / FILENAME).stat()
    subprocess.run(
        [sys.executable, __file__, "replace", kind, str(root), str(replacement)],
        check=True,
        timeout=5,
    )
    current = (root / FILENAME).stat()
    assert current.st_ino != original.st_ino and current.st_size == original.st_size
    assert current.st_mtime_ns == original.st_mtime_ns


def baseline(root, replacement, kind):
    digest = hashlib.sha256(CONTENTS).hexdigest()
    original_read = Path.read_bytes
    before = []

    def read(path):
        if path == root / FILENAME:
            replacement_barrier(kind, root, replacement)
            before.append("replaced_before_lookup")
        return original_read(path)

    with patch.object(Path, "read_bytes", read):
        try:
            pin_worker_source_inventory(root, {FILENAME: digest}, required_paths={FILENAME})
        except ValueError as err:
            assert str(err) == "current source bytes differ from registered source"
            assert before == ["replaced_before_lookup"]
            return str(err)
    raise AssertionError("baseline accepted replaced source")


def compare(locator, work, kind):
    old_path, old_peer = prepare_change(work / f"{kind}-baseline", kind)
    failure = baseline(old_path, old_peer, kind)
    root, replacement = prepare_change(work / f"{kind}-locator", kind)
    path = root / FILENAME
    with locator.open_path(path) as fd:
        assert stat.S_ISREG(os.fstat(fd).st_mode)
        replacement_barrier(kind, root, replacement)
        through_old_fd = Path(f"/proc/self/fd/{fd}").read_bytes()
        assert through_old_fd == CONTENTS
        with locator.open_path(path) as after:
            assert os.fstat(after).st_ino != os.fstat(fd).st_ino
        reopened = path.read_bytes()
        assert reopened == CHANGED
    return {
        "old_reader_rejected": failure,
        "retained_descriptor_accepted_old_bytes": True,
        "fresh_absolute_lookup_observed_new_inode": True,
        "fresh_absolute_read_found_changed_bytes": True,
    }


def main(output, compiled):
    sys.addaudithook(no_network)
    verify_inputs()
    output.mkdir(mode=0o700)
    probe = output / "capabilities"
    probe.mkdir()
    locator = SourceLocator(compiled)
    evidence = {"capability": capability(locator, probe), "replacements": {}}
    for case in ("file", "directory"):
        evidence["replacements"][case] = compare(locator, output, case)
    with (output / "result.json").open("x") as stream:
        json.dump(evidence, stream, sort_keys=True, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    arguments = argparse.ArgumentParser(description=__doc__)
    sub = arguments.add_subparsers(dest="operation", required=True)
    controller = sub.add_parser("run")
    controller.add_argument("output", type=Path)
    controller.add_argument("compiled", type=Path)
    peer = sub.add_parser("replace")
    peer.add_argument("variant", choices=("file", "directory"))
    peer.add_argument("root", type=Path)
    peer.add_argument("replacement", type=Path)
    args = arguments.parse_args()
    if args.operation == "replace":
        replace_peer(args.variant, args.root, args.replacement)
    else:
        main(args.output, args.compiled)
