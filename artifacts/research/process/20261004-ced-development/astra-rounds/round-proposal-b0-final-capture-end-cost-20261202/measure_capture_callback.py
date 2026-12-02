"""Rebuild one frozen B0 frame and measure the original synchronous recorder."""

import argparse
import hashlib
import importlib
import json
import os
import runpy
import statistics
import subprocess
import sys
import time
from collections import Counter
from contextlib import ExitStack
from dataclasses import replace
from functools import wraps
from importlib.metadata import version
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
TRIAL = CACHE / "b0-vector-depth-worker-admission-01"
RESULT = CACHE / "b0-final-capture-end-cost-01"
RAW = TRIAL / "case/raw_episode_v3"
ORIGINAL = RAW / "frames/acquisition-5"
FRAME_ID = "acquisition-5"
LEGACY = (
    HERE.parent / "round-proposal-b0-raw-capture-transform-cost-20261202/measure_capture_end.py"
)


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bindings():
    plan = read(HERE / "plan.json")
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    assert head == plan["root_head"] and Path(sys.executable) == Path(plan["python"])
    assert all(sha(ROOT / name) == digest for name, digest in plan["input_sha256"].items())
    source = Path(plan["candidate"])
    inventory = read(TRIAL / "actual-worker-sources.json")
    assert len(inventory) == 53 and all(
        sha(source / name) == pin for name, pin in inventory.items()
    )
    sys.path[:0] = [str(source / "src"), str(source)]
    modules = tuple(
        importlib.import_module("cloud_edge_robot_arm." + name)
        for name in (
            "simulation.mujoco.backend",
            "vision.observations",
            "vision.raw_recorder_v3",
            "simulation.models",
        )
    )
    assert all(Path(module.__file__).is_relative_to(source / "src") for module in modules)
    helper = runpy.run_path(str(LEGACY))
    frame, frozen_observation, parameters, result = helper["load_scene"](RAW, modules)
    return source, inventory, modules, frame, frozen_observation, parameters, result


class Fixture:
    def __init__(self, path):
        source, inventory, modules, frame, observation, parameters, result = bindings()
        self.backend, self.observations, self.recorder, self.models = modules
        self.root, self.inventory, self.frame, self.observation = (
            source,
            inventory,
            frame,
            observation,
        )
        self.parameters, self.result, self.output = parameters, result, path
        cfg = importlib.import_module("cloud_edge_robot_arm.simulation.config").SimulatorConfig
        session = importlib.import_module(
            "cloud_edge_robot_arm.vision.capture"
        ).MuJoCoCaptureSession
        robot = importlib.import_module("cloud_edge_robot_arm.simulation.mujoco.skill_robot")
        executor = importlib.import_module("cloud_edge_robot_arm.edge.runtime.skill_executor")
        registry = importlib.import_module("cloud_edge_robot_arm.edge.runtime.skill_registry")
        self.local = self.backend.MuJoCoPhysicsBackend()
        self.local._total_physics_steps = 128
        self.local._model = SimpleNamespace()
        self.local._data = SimpleNamespace(time=frame.sim_time_s)
        self.capture = session(cfg(), backend=self.local)
        self.executor = executor.SkillExecutor(
            robot=robot.MuJoCoSkillRobot(self.local), registry=registry.SkillRegistry.default()
        )
        self.pins = {name: inventory[name] for name in self.recorder.RECORDER_SOURCE_PATHS}

    def boundary(self, phase, payload=None, parameters=None):
        return self.backend.BackendOperationBoundary(
            261,
            "CAPTURE",
            phase,
            self.frame.episode_id,
            128,
            self.frame.sim_time_s,
            self.parameters if parameters is None else parameters,
            payload,
            None,
            None,
        )

    def ready(self):
        owner = self.recorder.VisualRawRecorderV3(
            self.local,
            self.capture,
            self.executor,
            directory=self.output,
            source_root=self.root,
            source_hashes=self.pins,
        )
        owner._allocated_frames.extend(f"acquisition-{i}" for i in range(1, 5))
        owner._on_boundary(self.boundary("BEGIN"))
        return owner

    def observed(self, owner):
        [row] = owner._frames
        assert row["observation_payload"] == self.observation
        assert row["acquisition_id"] == FRAME_ID and row["input_role"] == "SOURCE"
        assert row["pass_state_hashes"] == self.result["pass_state_hashes"]
        assert (
            len(row["pass_state_hashes"]) == 2
            and row["pass_state_hashes"][0] == row["pass_state_hashes"][1]
        )
        assert owner._frame_aux[FRAME_ID] == {"instance_ids": (), "instance_labels": {}}
        assert owner._intervals[0]["disposition"] == "COMPLETE"
        assert owner._last_online_id is None and not owner._joins and not owner._audit_failures
        return row

    def one(self, kind, probe=None):
        owner = self.ready()
        prepared = self.boundary("END", self.result) if kind == "callback" else None
        start, thread = time.perf_counter_ns(), time.thread_time_ns()
        if probe:
            probe.call(
                "full",
                lambda: owner._on_boundary(self.boundary("END", self.result)),
            )
        else:
            event = prepared if kind == "callback" else self.boundary("END", self.result)
            if kind != "frozen_event":
                owner._on_boundary(event)
        sample = {
            "wall_ns": time.perf_counter_ns() - start,
            "thread_ns": time.thread_time_ns() - thread,
        }
        if kind != "frozen_event":
            self.observed(owner)
        assert self.local._mujoco is None and self.local._camera is None
        return sample

    def controls(self):
        paths = {file.name: sha(file) for file in ORIGINAL.iterdir()}
        owner = self.ready()
        parameters = self.parameters | {"camera_state": dict(self.parameters["camera_state"])}
        outcome = self.boundary("END", self.result, parameters)
        parameters["camera_state"]["act"] = ["changed after boundary"]
        owner._on_boundary(outcome)
        observed = self.observed(owner)
        assert (
            observed["camera_state_payload"] == read(ORIGINAL / "source-frame.json")["camera_state"]
        )
        assert self.output.exists() and not list(self.output.iterdir())
        save_start = time.perf_counter_ns()
        actual = owner._save_frames()
        save_ns = time.perf_counter_ns() - save_start
        assert {Path(name).name: digest for name, digest in actual.items()} == paths
        for name in paths:
            assert (self.output / "frames" / FRAME_ID / name).read_bytes() == (
                ORIGINAL / name
            ).read_bytes()
        failures = {}
        for label, corrupt in {
            "depth": replace(self.frame, depth=()),
            "mask": replace(self.frame, valid_mask=self.frame.valid_mask[:-1]),
            "dimensions": replace(self.frame, width=self.frame.width - 1),
        }.items():
            invalid = self.ready()
            invalid._on_boundary(self.boundary("END", self.result | {"sensor_frame": corrupt}))
            [row] = invalid._intervals
            assert row["disposition"] == "ABORTED"
            assert invalid._frames[0]["observation_payload"] is None
            failures[label] = row["error"]
        return {
            "saved_files": paths,
            "save_wall_ns": save_ns,
            "bad_inputs": failures,
            "pass_hashes": self.result["pass_state_hashes"],
            "resolution": [self.frame.width, self.frame.height],
            "capture_clock": self.frame.captured_at.isoformat(),
            "frame_checksum": self.observation["checksum_sha256"],
            "known_nonfrozen": [
                "latency_ms",
                "object_detections",
                "complete_physics_state",
                "CLOCK_PAIRS",
            ],
        }


class Probe:
    def __init__(self):
        self.stack = []
        self.calls, self.inclusive, self.exclusive = Counter(), Counter(), Counter()
        self.inclusive_cpu, self.exclusive_cpu = Counter(), Counter()

    def call(self, name, method, *args, **kwargs):
        start, start_cpu = time.perf_counter_ns(), time.thread_time_ns()
        self.stack.append((0, 0))
        try:
            return method(*args, **kwargs)
        finally:
            elapsed = time.perf_counter_ns() - start
            cpu = time.thread_time_ns() - start_cpu
            nested, nested_cpu = self.stack.pop()
            self.calls[name] += 1
            self.inclusive[name] += elapsed
            self.exclusive[name] += elapsed - nested
            self.inclusive_cpu[name] += cpu
            self.exclusive_cpu[name] += cpu - nested_cpu
            if self.stack:
                parent, parent_cpu = self.stack[-1]
                self.stack[-1] = parent + elapsed, parent_cpu + cpu

    def instrument(self, stack, module, attr, name, delay=0):
        method = getattr(module, attr)

        @wraps(method)
        def inner(*args, **kwargs):
            def execute():
                if delay:
                    time.sleep(delay)
                return method(*args, **kwargs)

            return self.call(name, execute)

        stack.enter_context(patch.object(module, attr, inner))


def probe(fixture, *, delay):
    from PIL import Image, PngImagePlugin

    numpy = importlib.import_module("numpy")
    measurements = Probe()
    with ExitStack() as stack:
        backend, recorder, observations = fixture.backend, fixture.recorder, fixture.observations
        bindings_to_time = (
            (backend.BackendOperationBoundary, "__post_init__", "event_detach"),
            (backend, "asdict", "event_dataclass_asdict"),
            (recorder.VisualRawRecorderV3, "_on_boundary", "callback"),
            (recorder.VisualRawRecorderV3, "_record_frame", "frame_assembly"),
            (recorder.VisualRawRecorderV3, "_close_interval", "close_interval"),
            (recorder, "_sensor_frame", "sensor_frame"),
            (recorder, "observation_from_sensor_frame", "observation_conversion"),
            (recorder, "_digest", "physics_join_digest"),
            (observations.RGBDObservation, "model_validate", "observation_validation"),
            (observations.RGBDObservation, "model_dump", "observation_dump"),
            (Image, "frombytes", "pixel_decode"),
            (Image.Image, "save", "png_encode"),
            (PngImagePlugin.PngImageFile, "verify", "png_verify"),
            (observations.struct, "pack", "struct_pack"),
            (observations.base64, "b64encode", "base64_encode"),
            (observations.base64, "b64decode", "base64_decode"),
            (numpy, "frombuffer", "depth_frombuffer"),
            (numpy, "any", "depth_invalid_reduction"),
            (numpy, "asarray", "mask_array"),
            (observations.hashlib, "sha256", "sha256"),
        )
        # Prepare BEGIN before activating the nested timer.
        original_ready = fixture.ready
        owner = original_ready()
        stack.enter_context(patch.object(fixture, "ready", lambda: owner))
        for module, attribute, name in bindings_to_time:
            measurements.instrument(
                stack, module, attribute, name, delay if name == "png_encode" else 0
            )
        assert fixture.one("full", measurements)["wall_ns"] >= measurements.inclusive["full"]
    assert measurements.calls["full"] == 1
    assert measurements.inclusive["full"] <= sum(measurements.exclusive.values())
    assert all(
        measurements.calls[name] == 1
        for name in ("depth_frombuffer", "depth_invalid_reduction", "mask_array")
    )
    return {
        "calls": dict(measurements.calls),
        "inclusive_ns": dict(measurements.inclusive),
        "exclusive_ns": dict(measurements.exclusive),
        "inclusive_cpu_ns": dict(measurements.inclusive_cpu),
        "exclusive_cpu_ns": dict(measurements.exclusive_cpu),
    }


def stats(samples):
    results = {}
    for metric in ("wall_ns", "thread_ns"):
        ordered = sorted(row[metric] for row in samples)
        results[metric] = {"median_ns": statistics.median(ordered), "p90_ns": ordered[21]}
    return results


def main(order, cpu):
    assert os.sched_getaffinity(0) == {cpu}
    out = RESULT / order
    out.mkdir(mode=0o700)
    saved = out / "saved"
    saved.mkdir(mode=0o700)
    fixture = Fixture(saved)
    controls = fixture.controls()
    result = {
        "mode": order,
        "cpu": cpu,
        "controls": controls,
        "versions": {name: version(name) for name in ("Pillow", "numpy", "pydantic")},
        "python": sys.version.split()[0],
        "formal_credit": 0,
        "native_steps": 0,
        "cloud_requests": 0,
    }
    if order.startswith("probe-"):
        numpy = importlib.import_module("numpy")
        result["numpy_probe_identity"] = {
            "path": str(Path(numpy.__file__).resolve().relative_to(ROOT)),
            "callables": {
                name: (getattr(numpy, name).__module__, getattr(numpy, name).__name__)
                for name in ("frombuffer", "any", "asarray")
            },
        }
        empty = Probe()
        empty.call("outer", lambda: empty.call("inner", lambda: None))
        assert sum(empty.exclusive.values()) == empty.inclusive["outer"]
        result["nested_control"] = {
            "empty_ns": empty.inclusive["outer"],
            "calls": dict(empty.calls),
        }
        sequence = (("plain_probe", 0), ("delay_probe", 0.001))
        for key, delay in sequence if order == "probe-retry" else tuple(reversed(sequence)):
            result[key] = [probe(fixture, delay=delay) for _ in range(12)]
    else:
        kinds = ("full", "frozen_event", "callback")
        collected = {}
        for kind in kinds if order == "AB" else tuple(reversed(kinds)):
            cold = fixture.one(kind)
            for _ in range(3):
                fixture.one(kind)
            values = [fixture.one(kind) for _ in range(24)]
            collected[kind] = {"first": cold, "stats": stats(values), "samples": values}
        result["measurements"] = collected
    (out / "result.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("order", choices=("AB", "BA", "probe-retry", "probe-check"))
    cli.add_argument("cpu", type=int)
    args = cli.parse_args()
    main(args.order, args.cpu)
