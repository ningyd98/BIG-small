"""Hold one delivered intent until the original cloud-frame gate rejects it."""

import hashlib
import json
import os
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
ORIGINAL = HERE.parent / "round-proposal-g4-sol62-grasp-prefix-20261202"
PRIVATE = ROOT / "cache/research/proposal-all-tests-sol62-20261130/g4-sol62-expired-refusal-01"
PLAN = HERE / "plan.json"
TTL_REFUSAL = "CLOUD_REPAIR_EXPIRED"
TTL_SECONDS = 10.0
AGE_TARGET_SECONDS = 10.5

sys.path.insert(0, str(ORIGINAL))
import run_prefix as original  # noqa: E402

assert Path(original.__file__) == ORIGINAL / "run_prefix.py"


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write(path, value):
    with path.open("x") as file:
        json.dump(value, file, indent=2, sort_keys=True)
        file.write("\n")


def frozen_inputs():
    expected = read(PLAN)["inputs_sha256"]
    for name, digest in expected.items():
        assert sha(ROOT / name) == digest, name


def clock():
    return {"utc": datetime.now(UTC).isoformat(), "monotonic_ns": time.monotonic_ns()}


def wait_for_expiry(captured_at, *, now=None):
    if now is None:
        now = datetime.now(UTC)
    age = (now - captured_at).total_seconds()
    original.check(age >= 0.0, "DEVELOPMENT_CAPTURE_CLOCK_IN_FUTURE")
    seconds = AGE_TARGET_SECONDS - age if age <= TTL_SECONDS else 0.0
    return age, seconds


def preserve_delivery(path, frame, binding, intent, transport_done):
    original.parse_proposals(intent, binding)
    start = clock()
    age, seconds = wait_for_expiry(frame.captured_at, now=datetime.fromisoformat(start["utc"]))
    if seconds > 0.0:
        time.sleep(seconds)
    done = clock()
    write(
        path,
        {
            "binding_hash": binding,
            "source_frame_sha256": frame.checksum_sha256,
            "transport_done": transport_done,
            "queued": start,
            "delivered": done,
            "age_at_queue_s": age,
            "requested_wait_s": seconds,
            "actual_wait_ns": done["monotonic_ns"] - start["monotonic_ns"],
        },
    )


def assert_new_path(path):
    assert path == path.resolve()
    assert not any(part.is_symlink() for part in (path, *path.parents))
    assert not os.path.lexists(path)


def prove_paid_admission(renderer):
    a, b = (PRIVATE / f"free-{name}.json" for name in ("a", "b"))
    assert all(path == path.resolve() and path.is_file() for path in (a, b))
    assert a.read_bytes() == b.read_bytes()
    receipt = read(a)
    assert (
        receipt["preflight_refusal_verified"] and not receipt["live"] and receipt["requests"] == 0
    )
    assert receipt["egl_fingerprint"] == renderer
    assert receipt["plan_sha256"] == sha(PLAN)
    assert receipt["runner_sha256"] == sha(Path(__file__))
    assert receipt["reader_sha256"] == sha(HERE / "read_expired.py")
    raw = PRIVATE / "free/raw"
    files = {
        path.relative_to(raw).as_posix(): sha(path) for path in raw.rglob("*") if path.is_file()
    }
    assert files == receipt["raw_sha256"] and files
    assert_new_path(PRIVATE / "paid.claim")


def exercise(raw, planner, renderer):
    cloud_request = original.cloud_request
    fixture_intent = original.fixture_intent
    orig_boundary = original.check_age
    request_json = original.pair._request_visual_json

    def fixture(frame, binding, region):
        value = fixture_intent(frame, binding, region)
        preserve_delivery(raw / "delivery.json", frame, binding, value, None)
        return value

    def request_transport(authorized_planner, messages, schema):
        underlying = authorized_planner.raw_transport_observer
        assert callable(underlying)
        timings = {}

        def observe(phase, http_path, body):
            assert phase not in timings
            timings[phase] = clock()
            timings[phase]["body_sha256"] = original.pair.sha(body)
            underlying(phase, http_path, body)

        try:
            authorized_planner.raw_transport_observer = observe
            return request_json(authorized_planner, messages, schema)
        finally:
            authorized_planner.raw_transport_observer = underlying
            write(raw / "transport-clocks.json", timings)

    def request(authorized_planner, ledger, frame, binding, directory):
        assert directory == raw and planner is authorized_planner
        with patch.object(original.pair, "_request_visual_json", request_transport):
            returned = cloud_request(authorized_planner, ledger, frame, binding, raw)
        preserve_delivery(raw / "delivery.json", frame, binding, returned[0], clock())
        return returned

    def boundary(cloud, local, now):
        record = {
            "cloud_captured_at": cloud.isoformat(),
            "local_captured_at": local.isoformat(),
            "decision_utc": now.isoformat(),
            "decision_monotonic_ns": time.monotonic_ns(),
            "cloud_age_s": (now - cloud).total_seconds(),
            "local_age_s": (now - local).total_seconds(),
        }
        assert_new_path(raw / "gate.json")
        try:
            orig_boundary(cloud, local, now)
        except original.PairRefusal as refusal:
            write(raw / "gate.json", record | {"refusal": str(refusal)})
            raise
        write(raw / "gate.json", record | {"refusal": None})
        raise original.PairRefusal("DEVELOPMENT_EXPECTED_REFUSAL_NOT_OBSERVED")

    with (
        patch.object(original, "PRIVATE", PRIVATE),
        patch.object(original, "cloud_request", request),
        patch.object(original, "fixture_intent", fixture),
        patch.object(original, "check_age", boundary),
    ):
        return original.run(raw, planner, renderer)


def forbid_network(event, arguments):
    if event.startswith("socket."):
        raise RuntimeError(f"unpermitted network operation in offline preflight: {event}")


def main(mode):
    assert Path.cwd() == ROOT and sys.flags.isolated and sys.dont_write_bytecode
    assert mode in {"free", "paid"}
    frozen_inputs()
    raw = PRIVATE / mode / "raw"
    assert_new_path(raw)
    assert raw.parent.is_dir() and PRIVATE.is_dir()
    renderer_path = PRIVATE / "egl-diagnostic/escalated-context.json"
    if mode == "free":
        assert_new_path(PRIVATE / "paid.claim")
        sys.addaudithook(forbid_network)
    renderer = original.egl_probe.minimal_context()
    if mode == "free":
        write(renderer_path, renderer)
        planner = None
    else:
        assert renderer == read(renderer_path)
        prove_paid_admission(renderer)
        planner = original.pair.base.load_planner()
    result = exercise(raw, planner, renderer)
    gate = read(raw / "gate.json") if (raw / "gate.json").is_file() else {}
    acceptable = (
        result["refusal"] == gate.get("refusal") == TTL_REFUSAL
        and gate["cloud_age_s"] > 10
        and 0.0 <= gate["local_age_s"] <= 5
        and not result["physical"]["success"]
    )
    print(
        json.dumps(
            {
                "live": result["live"],
                "refusal": result["refusal"],
                "requests": len(result["requests"]),
                "expired_gate_observed": acceptable,
            }
        )
    )
    return 0 if acceptable else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
