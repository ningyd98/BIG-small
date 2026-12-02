"""Verify exact reconstructed media and nested wall/CPU accounting."""

import hashlib
import json
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
DATA = CACHE / "b0-final-capture-end-cost-01"
ORIGINAL = CACHE / "b0-vector-depth-worker-admission-01/case/raw_episode_v3/frames/acquisition-5"
FOLLOWUP = HERE.parent / "round-proposal-b0-capture-probe-local-numpy-20261202"
INPUTS = ("AB", "BA", "probe-retry", "probe-check")
STEP_GATE_NS = 4_167_000


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_inputs():
    former = read(HERE / "plan.json")["input_sha256"]
    repair = read(FOLLOWUP / "plan.json")["input_sha256"]
    for path, digest in (former | repair).items():
        file = ROOT / path
        if file == HERE / "measure_capture_callback.py":
            file = DATA / "measure_capture_callback-original.py"
        assert sha(file) == digest, file
    assert (DATA / "probe.exit").read_text().strip() == "1"
    assert (DATA / "probe-retry.exit").read_text().strip() == "0"
    assert (DATA / "probe-check.exit").read_text().strip() == "0"


def verify_media(label, receipt):
    controls = receipt["controls"]
    exact = {path.name: sha(path) for path in ORIGINAL.iterdir()}
    assert set(exact) == {"rgb.png", "depth.f32", "mask.u8", "instances.i32", "source-frame.json"}
    assert exact == controls["saved_files"]
    saved = DATA / label / "saved/frames/acquisition-5"
    for name in exact:
        assert (saved / name).read_bytes() == (ORIGINAL / name).read_bytes()
    metadata = read(ORIGINAL / "source-frame.json")
    assert list(controls["pass_hashes"]) == metadata["pass_state_hashes"]
    assert controls["frame_checksum"] == metadata["observation"]["checksum_sha256"]
    assert controls["resolution"] == [320, 240]
    assert set(controls["bad_inputs"]) == {"depth", "dimensions", "mask"}
    assert receipt["formal_credit"] == receipt["native_steps"] == receipt["cloud_requests"] == 0
    return controls


def verify_direct(receipt):
    answer = {}
    for mode, value in receipt["measurements"].items():
        sample = value["samples"]
        assert len(sample) == 24
        metrics = {}
        for timebase in ("wall_ns", "thread_ns"):
            observed = sorted(row[timebase] for row in sample)
            metrics[timebase] = {"median_ns": statistics.median(observed), "p90_ns": observed[21]}
        assert metrics == value["stats"]
        answer[mode] = metrics
    assert set(answer) == {"full", "frozen_event", "callback"}
    return answer


def verify_probe(receipt):
    assert receipt["nested_control"]["calls"] == {"outer": 1, "inner": 1}
    out = {}
    for sample_kind in ("plain_probe", "delay_probe"):
        samples = receipt[sample_kind]
        assert len(samples) == 12
        for row in samples:
            assert row["calls"]["png_encode"] == row["calls"]["event_dataclass_asdict"] == 1
            assert all(
                row["calls"][key] == 1
                for key in ("depth_frombuffer", "depth_invalid_reduction", "mask_array")
            )
            for suffix in ("ns", "cpu_ns"):
                assert (
                    sum(row[f"exclusive_{suffix}"].values()) == row[f"inclusive_{suffix}"]["full"]
                )
        out[sample_kind] = {
            column: {
                name: statistics.median(row[column][name] for row in samples)
                for name in samples[0][column]
            }
            for column in ("inclusive_ns", "exclusive_ns", "inclusive_cpu_ns", "exclusive_cpu_ns")
        }
    a, b = out["plain_probe"]["exclusive_ns"], out["delay_probe"]["exclusive_ns"]
    assert b["png_encode"] - a["png_encode"] >= 800_000
    assert a["event_dataclass_asdict"] >= STEP_GATE_NS
    out["positive_control_png_self_delta_ns"] = b["png_encode"] - a["png_encode"]
    return out


def evidence():
    validate_inputs()
    sample_data = {}
    for label in INPUTS:
        path = DATA / label / "result.json"
        source = read(path)
        assert source["mode"] == label and source["cpu"] == 15
        pairing = verify_direct(source) if label in ("AB", "BA") else verify_probe(source)
        media = verify_media(label, source)
        sample_data[label] = {
            "receipt_sha256": sha(path),
            "timings": pairing,
            "original_save_wall_ns": media["save_wall_ns"],
        }
    return {
        "operation_id": 261,
        "physics_step": 128,
        "acquisition_id": "acquisition-5",
        "resolution": [320, 240],
        "scope": "FROZEN_MEDIA_SYNCHRONOUS_SOFTWARE_RECONSTRUCTION",
        "media_file_sha256": {file.name: sha(file) for file in ORIGINAL.iterdir()},
        "ordinary_original_capture_end_ns": 16_395_778,
        "direct_and_probe_receipts": sample_data,
        "same_stage_crossed_step_analysis_threshold": "event_dataclass_asdict",
        "minimum_stage_ns": STEP_GATE_NS,
        "unfrozen_in_memory_fields": [
            "complete_physics_state",
            "latency_ms",
            "object_detections",
            "absolute_clock_pairs",
        ],
        "new_native_or_research_credit": 0,
    }


if __name__ == "__main__":
    print(json.dumps(evidence(), ensure_ascii=False, indent=2, sort_keys=True))
