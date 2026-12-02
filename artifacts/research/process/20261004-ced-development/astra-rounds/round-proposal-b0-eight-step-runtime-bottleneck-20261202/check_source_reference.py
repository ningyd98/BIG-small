"""Compare fresh path checks and between-read mutations in isolated B0 source trees."""

import argparse
import hashlib
import importlib.util
import json
import os
import sys
import tempfile
import threading
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = (
    ROOT / "cache/research/proposal-all-tests-sol62-20261130/b0-eight-step-runtime-bottleneck-01"
)
OWNER = "src/cloud_edge_robot_arm/vision/worker_owner.py"
SOURCE = "first.py"
LATER = "folder/second.py"
GOOD = b"original source\n"
BAD = b"replaced source\n"
assert len(GOOD) == len(BAD)


def load(tree, suffix):
    spec = importlib.util.spec_from_file_location(f"isolated_worker_owner_{suffix}", tree / OWNER)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.pin_worker_source_inventory


def traced(action, root, *, at_read=None):
    history, hashes = [], []
    with ExitStack() as hooks:
        for name in ("is_symlink", "is_dir", "is_file", "resolve", "read_bytes"):
            previous = getattr(Path, name)

            def wrap(original, method):
                def call(path, *args, **kwargs):
                    path_code = str(path).replace(str(root), "<root>")
                    history.append((method, path_code))
                    if method == "read_bytes" and at_read:
                        at_read(path)
                    return original(path, *args, **kwargs)

                return call

            hooks.enter_context(patch.object(Path, name, wrap(previous, name)))
        digest = hashlib.sha256

        def record_digest(content):
            hashes.append(len(content))
            return digest(content)

        hooks.enter_context(patch.object(hashlib, "sha256", record_digest))
        try:
            result = list(action().items())
        except (ValueError, OSError) as error:
            result = {"error": type(error).__name__, "message": str(error)}
    return {"decision": result, "path_checks": history, "hash_byte_lengths": hashes}


def check(tree):
    case = Path(tempfile.mkdtemp(prefix="path-check-", dir=CACHE))
    source = case / SOURCE
    later = case / LATER
    source.write_bytes(GOOD)
    later.parent.mkdir()
    later.write_bytes(GOOD)
    digest = hashlib.sha256(GOOD).hexdigest()
    pins = {SOURCE: digest, LATER: digest}
    pin = load(tree, tree.name.replace("-", "_"))

    def action():
        return pin(case, pins, required_paths={SOURCE, LATER})

    original_stat = source.stat()
    results = {
        "cold": traced(action, case),
        "warm": traced(action, case),
    }
    (case / "replace").write_bytes(GOOD)
    os.replace(case / "replace", source)
    results["same_byte_replacement"] = traced(action, case)
    (case / "replace").write_bytes(BAD)
    os.utime(case / "replace", ns=(original_stat.st_atime_ns, original_stat.st_mtime_ns))
    os.replace(case / "replace", source)
    results["same_length_mtime_change"] = traced(action, case)
    source.write_bytes(GOOD)
    results["recovered"] = traced(action, case)

    begin, finished = threading.Event(), threading.Event()

    def change():
        assert begin.wait(3)
        source.write_bytes(BAD)
        finished.set()

    def change_before_read(path):
        if path == source:
            begin.set()
            assert finished.wait(3)

    mutator = threading.Thread(target=change)
    mutator.start()
    results["external_change_before_fresh_read"] = traced(action, case, at_read=change_before_read)
    mutator.join(timeout=3)
    assert finished.is_set() and not mutator.is_alive()
    source.write_bytes(GOOD)
    results["restored_after_mutation"] = traced(action, case)
    source.rename(case / "real-source")
    source.symlink_to("real-source")
    results["link_detected_before_open"] = traced(action, case)
    source.unlink()
    (case / "real-source").rename(source)
    results["real_file_after_link"] = traced(action, case)

    # The previous thread has a warm reference. A different thread must verify cold.
    in_other_thread = []
    thread = threading.Thread(target=lambda: in_other_thread.append(traced(action, case)))
    thread.start()
    thread.join(timeout=3)
    assert not thread.is_alive()
    [results["other_thread_is_cold"]] = in_other_thread
    return results


def main(expect_cache):
    sys.path.insert(0, str(CACHE / "variant-a/src"))
    observed = {name: check(CACHE / name) for name in ("variant-a", "variant-b")}
    before, after = observed["variant-a"], observed["variant-b"]
    for category in before:
        assert before[category]["decision"] == after[category]["decision"], category
        assert before[category]["path_checks"] == after[category]["path_checks"], category
    assert after["link_detected_before_open"]["hash_byte_lengths"] == []
    assert after["other_thread_is_cold"]["hash_byte_lengths"] == [len(GOOD), len(GOOD)]
    for category in ("same_length_mtime_change", "external_change_before_fresh_read"):
        assert after[category]["decision"]["error"] == "ValueError"
        assert after[category]["hash_byte_lengths"] == [len(GOOD)]
    print(json.dumps(observed, sort_keys=True, indent=2))
    if expect_cache:
        for category in ("warm", "same_byte_replacement"):
            assert not after[category]["hash_byte_lengths"], category


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expect-cache", action="store_true")
    args = parser.parse_args()
    main(args.expect_cache)
