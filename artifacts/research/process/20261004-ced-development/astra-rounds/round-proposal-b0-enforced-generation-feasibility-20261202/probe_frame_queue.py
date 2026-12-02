"""Replay two real frame byte streams through a bounded durable software queue."""

import base64
import hashlib
import json
import multiprocessing
import os
import queue
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
OUTPUT = CACHE / "b0-enforced-generation-feasibility-01"
PHASE_NS = round(8 / 240 * 1e9)
INPUTS = ("b0-native-wait-eight-step-profile-01", "b0-bootstrap-exact-row-native-01")
MEDIA = (
    ("rgb.png", "rgb_png_base64"),
    ("depth.f32", "depth_float32_base64"),
    ("mask.u8", "valid_mask_base64"),
)

sys.path.insert(0, str(CACHE / "b0-capture-float-native-01/candidate/src"))
from cloud_edge_robot_arm.vision.observations import RGBDObservation  # noqa: E402


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def raw_frame(name):
    archived = CACHE / name / "case/raw_episode_v3"
    raw = archived / "frames/acquisition-5"
    files = {p.name: p.read_bytes() for p in raw.iterdir()}
    checksums = json.loads((archived / "raw-artifacts.json").read_bytes())["file_hashes"]
    assert all(
        sha(blob) == checksums[f"frames/acquisition-5/{name}"] for name, blob in files.items()
    )
    return files


def frame_check(files):
    source = json.loads(files["source-frame.json"])["observation"]
    original = RGBDObservation.model_validate(source)
    assert original.model_dump(mode="json") == source
    for name, label in MEDIA:
        assert base64.b64decode(source[label], validate=True) == files[name]
    return original.observation_id


def write_file(path, content):
    with path.open("xb") as stream:
        stream.write(content)
        stream.flush()
        os.fsync(stream.fileno())


def fsync_directory(directory):
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def sink(channel, ack, directory, start_after=None, crash=False, reject_unacked=False):
    if start_after is not None:
        assert start_after.wait(timeout=5)
    if reject_unacked:
        only = directory / "0000"
        assert only.is_dir() and not (only / "ack.json").exists()
        ack.send({"rejected_unacknowledged_prior_write": True})
        return
    next_sequence = 0
    while (item := channel.get(timeout=10)) is not None:
        seq, sent, source, files, expected = item
        received = time.monotonic_ns()
        assert seq == next_sequence
        assert {name: sha(blob) for name, blob in files.items()} == expected
        observation = frame_check(files)
        current = directory / f"{seq:04d}"
        current.mkdir()
        for name, blob in files.items():
            write_file(current / name, blob)
        fsync_directory(current)
        fsync_directory(directory)
        if crash:
            os._exit(17)
        durable = time.monotonic_ns()
        receipt = {
            "seq": seq,
            "source": source,
            "source_sha256": expected,
            "observation_id": observation,
            "enqueue_start_ns": sent,
            "decode_start_ns": received,
            "files_durable_ns": durable,
        }
        write_file(current / "ack.json", json.dumps(receipt, sort_keys=True).encode())
        fsync_directory(current)
        ack.send(receipt | {"ack_sent_ns": time.monotonic_ns()})
        next_sequence += 1
    ack.send({"finished": next_sequence})


def item(index, files):
    return (
        index,
        time.monotonic_ns(),
        index % 2,
        files,
        {name: sha(value) for name, value in files.items()},
    )


def run(mode):
    directory = OUTPUT / f"queue-{mode}"
    directory.mkdir()
    context = multiprocessing.get_context("fork")
    file_sets = [raw_frame(name) for name in INPUTS]
    capacity = 2
    normal = directory / "normal"
    normal.mkdir()
    transfer = context.Queue(capacity)
    source, target = context.Pipe()
    consumer = context.Process(target=sink, args=(transfer, target, normal))
    consumer.start()
    sequence = 24
    submitted, observed, maximum = [], [], 0
    start = time.monotonic_ns()
    for index in range(sequence):
        target_ns = start + PHASE_NS * index
        remaining = target_ns - time.monotonic_ns()
        if remaining > 0:
            time.sleep(remaining / 1e9)
        while source.poll():
            observed.append(source.recv())
        sample = item(index, file_sets[index % 2])
        transfer.put(sample, timeout=2)
        submitted.append(
            {
                "sequence": index,
                "scheduled_ns": target_ns,
                "enqueue_return_ns": time.monotonic_ns(),
                "enqueue_start_ns": sample[1],
            }
        )
        maximum = max(maximum, transfer.qsize())
    transfer.put(None, timeout=2)
    while len(observed) <= sequence:
        assert source.poll(5)
        observed.append(source.recv())
    consumer.join(timeout=5)
    assert consumer.exitcode == 0 and observed[-1] == {"finished": sequence}
    assert [ack["seq"] for ack in observed[:-1]] == list(range(sequence))
    assert maximum <= capacity

    blocked = directory / "backpressure"
    blocked.mkdir()
    queue_two = context.Queue(capacity)
    release = context.Event()
    p_src, p_dst = context.Pipe()
    gated = context.Process(target=sink, args=(queue_two, p_dst, blocked, release))
    gated.start()
    for index in range(capacity):
        queue_two.put(item(index, file_sets[index]), timeout=2)
    before_pressure = time.monotonic_ns()
    try:
        queue_two.put(item(capacity, file_sets[0]), timeout=0.035)
    except queue.Full:
        pressure_ns = time.monotonic_ns() - before_pressure
    else:
        raise AssertionError("accepted past the declared frame capacity")
    release.set()
    queue_two.put(item(2, file_sets[0]), timeout=2)
    queue_two.put(None, timeout=2)
    pressure_acks = []
    for _ in range(4):
        assert p_src.poll(5)
        pressure_acks.append(p_src.recv())
    gated.join(timeout=5)
    assert gated.exitcode == 0 and pressure_acks[-1] == {"finished": 3}

    abandoned = directory / "no-ack"
    abandoned.mkdir()
    queue_fail = context.Queue(capacity)
    failed_src, failed_dst = context.Pipe()
    failed = context.Process(target=sink, args=(queue_fail, failed_dst, abandoned, None, True))
    failed.start()
    queue_fail.put(item(0, file_sets[0]), timeout=2)
    failed.join(timeout=5)
    assert failed.exitcode == 17 and not failed_src.poll(0.05)
    assert (abandoned / "0000/source-frame.json").exists()
    restarted = context.Process(
        target=sink, args=(queue_fail, failed_dst, abandoned, None, False, True)
    )
    restarted.start()
    assert failed_src.poll(5) and failed_src.recv() == {"rejected_unacknowledged_prior_write": True}
    restarted.join(timeout=5)
    assert restarted.exitcode == 0
    damaged = dict(file_sets[0])
    damaged["rgb.png"] = damaged["rgb.png"][:-1]
    try:
        frame_check(damaged)
    except AssertionError:
        pass
    else:
        raise AssertionError("truncated frame bytes were accepted")
    result = {
        "queue_capacity": capacity,
        "maximum_observed_backlog": maximum,
        "phase_ns": PHASE_NS,
        "first_production_ns": start,
        "submitted": submitted,
        "received": observed[:-1],
        "delayed_consumer_backpressure_ns": pressure_ns,
        "delayed_consumer_ack_sequence": [row["seq"] for row in pressure_acks[:-1]],
        "consumer_failed_after_write_before_ack": failed.exitcode,
        "restart_rejected_reusing_unacknowledged_files": True,
        "truncated_frame_rejected": True,
        "native_steps": 0,
        "cloud_calls": 0,
    }
    write_file(directory / "result.json", json.dumps(result, indent=2, sort_keys=True).encode())
    print(json.dumps({"run": mode, "acks": sequence, "bounded": True, "lost_ack_rejected": True}))


if __name__ == "__main__":
    assert sys.flags.isolated and sys.dont_write_bytecode
    selected = sys.argv[1]
    assert selected in {"A", "B"}
    run(selected)
