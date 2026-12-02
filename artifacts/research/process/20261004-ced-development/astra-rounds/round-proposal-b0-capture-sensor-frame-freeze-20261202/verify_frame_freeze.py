"""Verify and time a SensorFrame change only in equal-depth private source trees."""

import argparse
import importlib
import json
import os
import runpy
import struct
import subprocess
import sys
import threading
import tracemalloc
from dataclasses import replace
from pathlib import Path
from types import MappingProxyType
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
RUN = CACHE / "b0-capture-sensor-frame-freeze-01"
CALLBACK = HERE.parent / "round-proposal-b0-final-capture-end-cost-20261202"
PARENT = runpy.run_path(str(CALLBACK / "measure_capture_callback.py"))
SOURCE = "src/cloud_edge_robot_arm/simulation/mujoco/backend.py"
read, sha = PARENT["read"], PARENT["sha"]


def verify_plan():
    plan = read(HERE / "plan.json")
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    assert head == plan["root_head"] and Path(sys.executable) == Path(plan["python"])
    for path, digest in plan["input_sha256"].items():
        assert sha(ROOT / path) == digest, path
    return Path(plan["baseline"])


def bind(tree):
    baseline = verify_plan()
    original = read(PARENT["TRIAL"] / "actual-worker-sources.json")
    inventory = {name: sha(tree / name) for name in original}
    assert len(inventory) == 53
    assert all(sha(baseline / path) == digest for path, digest in original.items())
    changed = {path for path in original if original[path] != inventory[path]}
    assert changed <= {SOURCE} and (tree.name != "variant-a" or not changed)
    sys.path[:0] = [str(tree / "src"), str(tree)]
    modules = tuple(
        importlib.import_module("cloud_edge_robot_arm." + name)
        for name in (
            "simulation.mujoco.backend",
            "vision.observations",
            "vision.raw_recorder_v3",
            "simulation.models",
        )
    )
    assert all(Path(module.__file__).is_relative_to(tree / "src") for module in modules)
    old = runpy.run_path(str(PARENT["LEGACY"]))
    frame, frozen, parameters, result = old["load_scene"](PARENT["RAW"], modules)
    return tree, inventory, modules, frame, frozen, parameters, result


def normalized(data):
    if isinstance(data, (tuple, list)):
        return [type(data).__name__, [normalized(value) for value in data]]
    if isinstance(data, (dict, MappingProxyType)):
        return [type(data).__name__, [[str(key), normalized(value)] for key, value in data.items()]]
    if isinstance(data, float):
        return [type(data).__name__, struct.pack("<d", data).hex()]
    if isinstance(data, (bytes, bytearray)):
        return [type(data).__name__, data.hex()]
    if hasattr(data, "isoformat"):
        return [type(data).__name__, data.isoformat()]
    return [type(data).__name__, data]


def equivalence(fixture, fast_expected):
    from numpy import float64

    frame = fixture.frame
    fp = float("1.234567890123")
    signed_nan = struct.unpack("<d", bytes.fromhex("420000000000f87f"))[0]
    original = (fp, fp, -0.0, signed_nan)
    backend, models = fixture.backend, fixture.models
    effects = []

    class Detected:
        def __deepcopy__(self, _memo):
            effects.append("detected")
            return {"held": False}

    class Broken:
        def __deepcopy__(self, _memo):
            effects.append("broken")
            raise RuntimeError("known copy error")

    class DepthSubclass(tuple):
        pass

    class FrameSubclass(models.SensorFrame):
        pass

    class FpSubclass(float):
        pass

    class BytesSubclass(bytes):
        pass

    meta = [{"nested": [fp, fp]}]
    cyclic = []
    cyclic.append(cyclic)
    small = replace(frame, depth=original)
    cases = {
        "normal": small,
        "no_depth": replace(small, depth=()),
        "bad_depth_type": replace(small, depth=(FpSubclass(1.0),)),
        "numpy_leaf": replace(small, depth=(float64(1.0),)),
        "tuple_subclass": replace(small, depth=DepthSubclass(original)),
        "bytes_subclass": replace(small, rgb=BytesSubclass(b"abc")),
        "bytearray": replace(small, rgb=bytearray(b"abc")),
        "memoryview": replace(small, rgb=memoryview(b"abc")),
        "nested_metadata": replace(small, object_detections=meta),
        "cyclic_metadata": replace(small, object_detections=cyclic),
        "custom_deepcopy": replace(small, object_detections=[Detected(), Broken()]),
        "frame_subclass": FrameSubclass(**vars(small)),
    }

    def boundary(value):
        return fixture.boundary("END", fixture.result | {"sensor_frame": value}).result[
            "sensor_frame"
        ]

    identity = {}
    for label, sample in cases.items():
        effects.clear()
        volumes = []
        prior_asdict = backend.asdict

        def count(value, observed=volumes, asdict=prior_asdict):
            if isinstance(value, models.SensorFrame):
                observed.append(len(value.depth))
            return asdict(value)

        with patch.object(backend, "asdict", count):
            try:
                one = boundary(sample)
                two = boundary(sample)
                representation = normalized(one)
                assert representation == normalized(two)
                assert isinstance(one, MappingProxyType)
                identity[label] = {
                    "payload": representation,
                    "source_depth_alias": one["depth"] is sample.depth,
                    "between_event_depth_alias": one["depth"] is two["depth"],
                    "rgb_source_alias": one["rgb"] is sample.rgb,
                    "float_source_identity": [
                        a is b for a, b in zip(one["depth"], sample.depth, strict=True)
                    ],
                    "metadata_detached": one["object_detections"] is not sample.object_detections,
                }
            except (TypeError, RuntimeError, RecursionError, ValueError) as error:
                identity[label] = {"exception": type(error).__name__, "message": str(error)}
        identity[label]["effects"] = list(effects)
        if label == "normal" and fast_expected:
            assert volumes == [0, 0], volumes
        elif label != "normal":
            assert volumes and volumes[0] == len(sample.depth)
    default = boundary(small)
    assert default["depth"] is not small.depth and all(
        a is b for a, b in zip(default["depth"], small.depth, strict=True)
    )
    assert struct.pack("<d", default["depth"][-1]) == struct.pack("<d", signed_nan)
    persisted = boundary(cases["nested_metadata"])
    meta[0]["nested"].append(20)
    assert persisted["object_detections"][0]["nested"] == (fp, fp)
    try:
        persisted["depth"] = ()
    except TypeError:
        pass
    else:
        raise AssertionError("event mapping can be modified")
    return identity


def threaded_controls(fixture):
    base = replace(fixture.frame, object_detections=[])
    first_thread, second_thread = threading.Barrier(2), threading.Event()
    copied = []
    current = fixture.backend.asdict

    def at_metadata(sample):
        if (
            type(sample) is fixture.models.SensorFrame
            and sample.object_detections is base.object_detections
        ):
            first_thread.wait(timeout=3)
            assert second_thread.wait(timeout=3)
        return current(sample)

    def capture(frame):
        return fixture.boundary("END", fixture.result | {"sensor_frame": frame}).result[
            "sensor_frame"
        ]

    def edit():
        first_thread.wait(timeout=3)
        base.object_detections.append({"observed": True})
        second_thread.set()

    writer = threading.Thread(target=edit)
    with patch.object(fixture.backend, "asdict", at_metadata):
        writer.start()
        observed = capture(base)
        writer.join(timeout=3)
    assert not writer.is_alive()
    assert observed["object_detections"][0]["observed"] is True
    base.object_detections[0]["observed"] = False
    assert observed["object_detections"][0]["observed"] is True
    plain = replace(fixture.frame, object_detections=[])
    thread = threading.Thread(target=lambda: copied.append(capture(plain)))
    thread.start()
    current_copy = capture(plain)
    thread.join(timeout=3)
    assert not thread.is_alive()
    [escaping] = copied
    assert (
        current_copy["depth"] is not escaping["depth"]
        and current_copy["depth"] == escaping["depth"]
    )
    return {"concurrent_observation_detached": True, "separate_threads_depth_detached": True}


def run(label, variant, cpu, fast_expected):
    assert os.sched_getaffinity(0) == {cpu}
    out = RUN / label
    out.mkdir(mode=0o700)
    saved = out / "saved"
    saved.mkdir(mode=0o700)
    tree = RUN / f"variant-{variant}"
    fixture_class = PARENT["Fixture"]
    with patch.dict(fixture_class.__init__.__globals__, {"bindings": lambda: bind(tree)}):
        fixture = fixture_class(saved)
    if label.startswith("QC-"):
        controls = threaded_controls(fixture)
        tracemalloc.start()
        frozen = fixture.boundary("END", fixture.result)
        retained, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        assert frozen.result["sensor_frame"]["depth"] is not fixture.frame.depth
        controls.update(temporary_allocation_peak=peak, allocated_at_return=retained)
        (out / "result.json").write_text(json.dumps(controls, indent=2, sort_keys=True) + "\n")
        return
    cases = equivalence(fixture, fast_expected)
    control = fixture.controls()
    timing = {}
    for workload in ("full", "frozen_event", "callback"):
        first = fixture.one(workload)
        for _ in range(3):
            fixture.one(workload)
        samples = [fixture.one(workload) for _ in range(24)]
        timing[workload] = {"cold": first, "stats": PARENT["stats"](samples), "samples": samples}
    evidence = {
        "cpu": cpu,
        "variant": variant,
        "label": label,
        "controls": control,
        "timings": timing,
        "noncanonical_identity": cases,
        "backend_sha256": sha(tree / SOURCE),
        "cloud_requests": 0,
        "native_steps": 0,
        "formal_credited": 0,
    }
    (out / "result.json").write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("label", choices=("RED", "AB-a", "AB-b", "BA-a", "BA-b", "QC-a", "QC-b"))
    cli.add_argument("variant", choices=("a", "b"))
    cli.add_argument("cpu", type=int)
    cli.add_argument("--fast-expected", action="store_true")
    args = cli.parse_args()
    run(args.label, args.variant, args.cpu, args.fast_expected)
