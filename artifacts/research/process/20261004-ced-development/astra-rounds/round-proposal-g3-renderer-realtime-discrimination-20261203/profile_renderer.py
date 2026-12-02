"""Profile real zero-step capture primitives outside the motion timing gate."""

import argparse
import os
import resource
import sys
import time
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import renderer_probe as probe  # noqa: E402

data, bridge, passive = probe.data, probe.bridge, probe.passive


def clocks():
    return time.monotonic_ns(), time.thread_time_ns()


class Spans:
    def __init__(self):
        self.current = []
        self.records = []

    def wrap(self, label, call):
        def measured(*args, **kwargs):
            name = label() if callable(label) else label
            start_wall, start_cpu = clocks()
            index = len(self.records)
            parent = self.current[-1] if self.current else None
            self.records.append(None)
            self.current.append(index)
            try:
                return call(*args, **kwargs)
            finally:
                assert self.current.pop() == index
                end_wall, end_cpu = clocks()
                self.records[index] = {
                    "stage": name,
                    "parent": parent,
                    "wall_ns": end_wall - start_wall,
                    "thread_cpu_ns": end_cpu - start_cpu,
                }

        return measured

    def summary(self):
        result = []
        for index, record in enumerate(self.records):
            children = [row for row in self.records if row["parent"] == index]
            exclusive = {
                f"self_{key}": record[key] - sum(row[key] for row in children)
                for key in ("wall_ns", "thread_cpu_ns")
            }
            assert min(exclusive.values()) >= 0
            result.append(record | exclusive)
        return result


def instruments(stack, spans, renderer):
    from mujoco import _render
    from PIL import Image

    from cloud_edge_robot_arm.vision import capture

    def mode():
        if renderer._depth_rendering:
            return "depth"
        if renderer._segmentation_rendering:
            return "instances"
        return "rgb"

    bindings = (
        (renderer, "update_scene", "renderer_update_scene"),
        (renderer, "render", lambda: f"pass_{mode()}"),
        (_render, "mjr_render", lambda: f"mjr_render_{mode()}"),
        (_render, "mjr_readPixels", lambda: f"read_pixels_{mode()}"),
        (capture, "observation_from_sensor_frame", "observation_conversion_and_validation"),
        (Image.Image, "save", "png_encode"),
        (data, "write_blind", "lossless_frame_archive"),
        (bridge, "sha", "raw_file_hash_with_read"),
    )
    for owner, function, label in bindings:
        stack.enter_context(
            patch.object(owner, function, spans.wrap(label, getattr(owner, function)))
        )


def capture_pair(backend, capture, runner, folder, registry, with_probe):
    spans = Spans()
    initial_state = runner.state_hash(backend)
    folder.mkdir(mode=0o700)
    for name in ("blind", "instances"):
        (folder / name).mkdir(mode=0o700)
    frame_end = {}
    with ExitStack() as stack:
        if with_probe:
            instruments(stack, spans, backend._camera._renderer)
        spans.wrap("normal_cached_capture", backend._update_sensor_frame)()
        cached = backend.get_sensor_frame()
        result = spans.wrap("explicit_capture_and_archive", runner.save_frame)(
            folder, capture, backend, 0, registry, {"state_sha256": initial_state}
        )
        frame_end["explicit_capture_wall_ns"] = (
            result["capture_end_ns"] - result["capture_begin_ns"]
        )
    assert backend.total_physics_steps == backend.get_sim_time() == 0
    assert runner.state_hash(backend) == initial_state == result["state_sha256"]
    assert (
        result["pass_state_sha256"] == [initial_state] * 3
        and cached.episode_id == backend._episode_id
    )
    assert not backend.command_records and not backend.fault_records
    events = spans.summary()
    if with_probe:
        low = [row["stage"] for row in events if row["stage"].startswith("read_pixels_")]
        assert low == [
            "read_pixels_rgb",
            "read_pixels_depth",
            "read_pixels_rgb",
            "read_pixels_depth",
            "read_pixels_instances",
        ]
    return {
        "with_instrumentation": with_probe,
        "events": events,
        "markers": frame_end,
        "data_bytes": result["data_bytes"],
        "frame_checksum": result["checksum_sha256"],
    }


def profile(kind, output):
    probe.check_pins()
    registered = bridge.read(probe.RUN / "devices.json")
    probe.selected(kind, registered)
    registry, xml, config, reset = probe.boot()
    runner, _ = probe.prior.modules()
    with ExitStack() as stack:
        probe.acquire_locks(stack)
        output.mkdir(mode=0o700)
        backend = passive.MuJoCoPhysicsBackend()
        stack.callback(backend.shutdown)
        backend.initialize(config, model_xml=xml)
        backend.reset(reset)
        capture = stack.enter_context(probe.MuJoCoCaptureSession(config, backend=backend))
        fingerprint = probe.current_fingerprint(kind, registered)
        samples = [
            capture_pair(
                backend, capture, runner, output / f"sample-{number}", registry, instrumented
            )
            for number, instrumented in enumerate((False, True, True, False))
        ]
        bridge.write(
            output / "profiling.json",
            {
                "renderer": fingerprint,
                "scope": "ZERO_STEP_PARTITION_PROBE",
                "physical_steps": backend.total_physics_steps,
                "cloud_requests": 0,
                "samples": samples,
            },
        )


if __name__ == "__main__":
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", required=True, choices=("software", "hardware"))
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    profile(args.device, args.out)
