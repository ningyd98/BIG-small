"""Run one preregistered hardware-rendered motion slot and cold-read its timings."""

import argparse
import hashlib
import os
import resource
import sys
import types
from itertools import pairwise
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import renderer_probe as probe  # noqa: E402
import score_key_successor  # noqa: E402

prior, data, bridge = probe.prior, probe.data, probe.bridge
RUN = probe.RUN
SESSION = RUN / "session"
SEED = 24120303
ENV_CHECK = 'assert os.environ["MUJOCO_GL"] == "egl" and os.environ["LIBGL_ALWAYS_SOFTWARE"] == "1"'
EDITS = (
    (prior.ACTUATOR_OLD, prior.ACTUATOR_NEW),
    (ENV_CHECK, 'environment("hardware")'),
    ("egl = passive.read_egl()", "egl = hardware_probe()"),
    ("egl.selected_software()", "egl.selected()"),
)


class HardwareDisplay:
    def __init__(self):
        self.registered = bridge.read(RUN / "devices.json")

    def selected(self):
        return probe.selected("hardware", self.registered)

    def current_fingerprint(self):
        observed = probe.current_fingerprint("hardware", self.registered)
        expected = bridge.read(RUN / "hw-zero/result.json")["renderer"]
        for name in ("device", "gl_vendor", "renderer", "gl_version", "egl_vendor", "egl_version"):
            if observed[name] != expected[name]:
                raise ValueError(
                    f"new motion context differs from the qualified hardware context: {name}"
                )
        return observed


def prerequisites():
    probe.check_pins()
    assert all(bridge.read(RUN / "controls.json").values())
    for name in ("sw", "hw", "compare"):
        assert (RUN / f"{name}.exit").read_text().strip() == "0"
    assert bridge.read(RUN / "zero-comparison.json") == probe.compare(
        RUN / "sw-zero", RUN / "hw-zero"
    )
    return bridge.sha(RUN / "zero-comparison.json")


def register_runner():
    qualification_sha = prerequisites()
    predecessor, _ = prior.modules()
    original = prior.PARENT / "target_motion.py"
    content = original.read_text()
    for before, after in EDITS:
        assert content.count(before) == 1 and after not in content
        content = content.replace(before, after, 1)
    base_sha = bridge.sha(original)
    restored = content
    for before, after in reversed(EDITS):
        assert restored.count(after) == 1
        restored = restored.replace(after, before, 1)
    assert hashlib.sha256(restored.encode()).hexdigest() == base_sha
    actual_sha = hashlib.sha256(content.encode()).hexdigest()
    runner = types.ModuleType("g3_hardware_renderer_collector")
    runner.__file__ = str(original)
    runner.environment = probe.environment
    runner.hardware_probe = HardwareDisplay
    exec(compile(content, str(probe.HERE / "hardware:target_motion.py"), "exec"), runner.__dict__)
    data.SEED = SEED

    def registration():
        record, xml = predecessor.registration()
        record["assignment"] = "g3-r593-renderer-hardware-24120303"
        record["group"] = "g3-r593-renderer-hardware-development-24120303"
        record["scenario"]["scenario_id"] = "G3_R593_TARGET_MOTION_HARDWARE_EGL_24120303"
        record["excluded_ancestors"].append("g3-r593-target-motion-24120302")
        record["scope"] = "DEVELOPMENT_NATIVE_HARDWARE_RENDERER"
        record["renderer_mode"] = "hardware"
        record["renderer_plan_sha256"] = bridge.sha(probe.HERE / "plan.json")
        record["device_inventory_sha256"] = bridge.sha(RUN / "devices.json")
        record["renderer_qualification_sha256"] = qualification_sha
        record["sources"].update(
            {
                "renderer_motion.py": bridge.sha(Path(__file__)),
                "renderer_probe.py": bridge.sha(probe.HERE / "renderer_probe.py"),
                "hardware_collector_sha256": actual_sha,
            }
        )
        assert record["scenario"]["seed"] == SEED and record["expected_steps"] == 600
        return record, xml

    runner.registration = registration
    return runner


def stats(values):
    return [float(x) for x in probe.np.percentile(values, [50, 95, 100])]


def exclusive_timing(session):
    physical = data.lines(session / "physics.jsonl")
    frames = data.lines(session / "frames.jsonl")
    terminal = bridge.read(session / "terminal.json")
    assert len(physical) == len(frames) == terminal["frames"] == 601
    assert (
        [row["physics_step"] for row in physical]
        == [row["step"] for row in frames]
        == list(range(601))
    )
    segments = {
        "step_begin_to_observed": [],
        "observed_to_capture_begin": [],
        "explicit_capture": [],
        "capture_end_to_next_step_begin": [],
    }
    for step in range(1, 600):
        row, frame = physical[step], frames[step]
        bounds = (
            row["begin_ns"],
            row["observed_ns"],
            frame["capture_begin_ns"],
            frame["capture_end_ns"],
            physical[step + 1]["begin_ns"],
        )
        for key, (start, end) in zip(segments, pairwise(bounds), strict=True):
            assert start <= end
            segments[key].append(end - start)
    head = physical[1]["begin_ns"] - terminal["started_monotonic_ns"]
    tail = terminal["finished_monotonic_ns"] - physical[-1]["begin_ns"]
    total = terminal["finished_monotonic_ns"] - terminal["started_monotonic_ns"]
    assert min(head, tail, total) >= 0
    assert head + tail + sum(sum(rows) for rows in segments.values()) == total
    starts = [row["capture_begin_ns"] for row in frames]
    return {
        "interior_steps": len(segments["explicit_capture"]),
        "total_wall_ns": total,
        "uncovered_start_wall_ns": head,
        "uncovered_end_wall_ns": tail,
        "camera_wall_gap_p50_p95_max_ns": stats([end - start for start, end in pairwise(starts)]),
        "stages": {
            key: {"p50_p95_max_ns": stats(values), "wall_ns": sum(values)}
            for key, values in segments.items()
        },
    }


def score():
    prerequisites()
    registered = bridge.read(RUN / "registration.json")
    assert registered["scenario"]["seed"] == SEED
    actual = bridge.read(SESSION / "egl.json")
    assert (
        actual["same_egl_device"]
        and actual["device"] == bridge.read(RUN / "hw-zero/result.json")["renderer"]["device"]
    )
    probe.vendor_checks("hardware", actual)
    scorer, fingerprint = score_key_successor.actual_scorer()
    result = scorer.score(SESSION, RUN / "registration.json", RUN / "blind-open-cv.json")
    timing = exclusive_timing(SESSION)
    baseline = exclusive_timing(probe.PRIOR_RUN / "session")
    return result | {
        "assignment": registered["assignment"],
        "renderer": actual,
        "score_source": fingerprint,
        "baseline_timing": baseline,
        "hardware_timing": timing,
        "observed_end_to_end_speedup": baseline["total_wall_ns"] / timing["total_wall_ns"],
        "paired_zero_sha256": bridge.sha(RUN / "zero-comparison.json"),
    }


def main():
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("register", "run", "decode", "score", "baseline"))
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.stage in ("register", "run"):
        runner = register_runner()
        if args.stage == "register":
            assert not SESSION.exists()
            bridge.write(RUN / "registration.json", runner.registration()[0])
        else:
            runner.execute(SESSION, RUN / "registration.json")
    elif args.stage == "decode":
        prerequisites()
        scorer, _ = score_key_successor.actual_scorer()
        registered = bridge.read(RUN / "registration.json")
        bridge.write(
            RUN / "blind-open-cv.json", scorer.blind_decode(SESSION / "blind", registered["marker"])
        )
    elif args.stage == "score":
        bridge.write(args.out, score())
    else:
        probe.check_pins()
        bridge.write(args.out, exclusive_timing(probe.PRIOR_RUN / "session"))


if __name__ == "__main__":
    main()
