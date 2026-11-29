"""CPU-only ordinary supervision codec comparison. Run from the worktree root."""
import base64
import hashlib
import io
import json
import sqlite3
import struct
import tempfile
import time
import tracemalloc
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from tests import test_visual_supervision_repository as fixtures

api = fixtures.api()
Request = api.VisualSupervisionTransitionInput
baseline = Request.from_json.__func__
here = Path(__file__).resolve().parent


def candidate(cls, raw):
    body = api._load(raw)
    if cls is not Request or body.get("schema_version") != "visual.supervision.transition.v1":
        return cls.from_payload(body)
    try:
        cls._validate(body)
    except Exception:
        # Restore baseline error ordering for unordered, multiply-invalid source data.
        return cls.from_payload(body)
    result = object.__new__(cls)
    object.__setattr__(result, "_json", api.canonical(body))
    return result


def file_hash(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def archive():
    pins = json.loads((here / "plan.json").read_bytes())["inputs_sha256"]
    for name, pin in pins.items():
        assert file_hash(Path(name)) == pin, name
    db = next(Path(p) for p in pins if p.endswith("/events.sqlite"))
    raw = db.parents[2]
    manifest = raw / "raw_episode_v3/raw-artifacts.json"
    old = here.parent / "round-b0-hover-critical-budget-20261130/plan.json"
    assert file_hash(manifest) == json.loads(old.read_bytes())["inputs_sha256"][str(manifest)]
    hashes = json.loads(manifest.read_bytes())["file_hashes"]
    for name, sha in hashes.items():
        assert file_hash(manifest.parent / name) == sha
    assert Path(str(db) + "-wal").stat().st_size == 0
    with sqlite3.connect(db.resolve().as_uri() + "?mode=ro&immutable=1", uri=True) as conn:
        row, = conn.execute("SELECT task_id, revision, definition_hash, record_hash, payload_json FROM visual_supervision")
    record = api.VisualSupervisionRecord.from_json(row[4])
    assert row == (record.definition.task_id, record.revision, record.definition.digest(), record.digest(), record.to_json())
    assert record.revision == 6
    raws = [api.canonical(e["request"]) for e in record.to_payload()["history"]]
    assert [json.loads(raw)["kind"] for raw in raws] == ["RESERVE_CAPTURE", "COMPLETE_CAPTURE", "RESERVE_PLAN"] * 2
    assert [len(raw.encode()) for raw in raws[1::3]] == [647598, 640591]
    return raws, len(hashes)


def duration(fn):
    start_cpu = time.process_time_ns()
    start = time.perf_counter_ns()
    value = fn()
    return value, {"wall_ns": time.perf_counter_ns()-start, "cpu_ns": time.process_time_ns()-start_cpu}


def parse(raws):
    samples = []
    for seq, raw in enumerate(raws, 1):
        item = {"seq": seq, "kind": json.loads(raw)["kind"], "bytes": len(raw.encode()),
                "sha256": hashlib.sha256(raw.encode()).hexdigest(), "timings": []}
        for arm in "ABBAAB":
            fn = baseline if arm == "A" else candidate
            obj, timing = duration(lambda: fn(Request, raw))
            assert obj.to_json() == raw and obj.digest() == item["sha256"]
            item["timings"].append({"arm": arm, **timing})
        item["allocations"] = {}
        for arm, fn in [("A", baseline), ("B", candidate)]:
            tracemalloc.start()
            obj = fn(Request, raw)
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            with patch.object(api, "_load", wraps=api._load) as dec, patch.object(api, "canonical", wraps=api.canonical) as enc:
                fn(Request, raw)
                item["allocations"][arm] = {"peak_bytes": peak, "module_load_calls": dec.call_count, "module_canonical_calls": enc.call_count}
        samples.append(item)
    return samples


def outcome(fn, raw):
    try:
        return ("ok", fn(Request, raw).to_json())
    except Exception as error:
        return ("error", type(error).__name__, str(error))


def controls(raw):
    body = json.loads(raw)
    fixtures = {"duplicate_nested": '{"a":{"b":0,"b":0}}', "overflow": '{"a":9223372036854775808}',
                "nonfinite": '{"a":1e999}', "nan": '{"a":NaN}', "wrong_envelope": "[]",
                "foreign_scope": json.dumps({**body, "scope":"INVALID"}),
                "incomplete_local": '{"schema_version":"visual.supervision.transition.local.v1"}',
                "whitespace_order_unicode": json.dumps({**dict(reversed(body.items())), "event_key":"软件"}, ensure_ascii=False, indent=1)}
    statuses = {}
    for key, value in fixtures.items():
        a, b = outcome(baseline, value), outcome(candidate, value)
        assert a == b
        statuses[key] = a[0]
    class Child(Request):
        pass
    assert type(candidate(Child, raw)) is Child
    result = candidate(Request, raw)
    result.to_payload()["original"].clear()
    assert result.to_json() == raw and result.to_payload()["original"]
    return statuses


def software_frame(data):
    observation, context = fixtures.frame(data)
    png = io.BytesIO()
    Image.new("RGB", (320, 240), (28, 92, 44)).save(png, format="PNG")
    body = observation.model_dump(mode="json")
    body.update(width=320, height=240, rgb_png_base64=base64.b64encode(png.getvalue()).decode(),
                depth_float32_base64=base64.b64encode(struct.pack("<f", 0.8)*76800).decode(),
                valid_mask_base64=None, checksum_sha256="")
    return fixtures.RGBDObservation.model_validate(body), context


def public_arm(engine, arm, directory):
    repo = (fixtures.InMemoryEventAutonomyRepository() if engine == "memory" else
            fixtures.SQLiteEventAutonomyRepository(directory / "events.sqlite"))
    try:
        data = fixtures.initialize(repo)
        data["record"] = repo.initialize_visual_supervision_if_absent(fixtures.definition(data))
        results = {}
        def invoke(label, request, expected):
            with patch.object(Request, "from_json", classmethod(baseline if arm == "A" else candidate)):
                result, timing = duration(lambda: repo.transition_visual_supervision_if_current(request=request))
            actual = result.write_disposition if result else None
            assert actual == expected, (label, actual)
            results[label] = {**timing, "input_bytes":len(request.to_json().encode()), "result":actual}
            return result
        reserve = invoke("small_new", fixtures.request_for(data), "NEW_COMMIT")
        data["record"] = reserve.record
        observation, context = software_frame(data)
        fields = dict(claim_id=reserve.claim_id, observation=observation, context=context)
        bad = fixtures.request_for(data, "COMPLETE_CAPTURE", **{**fields, "context":context.model_copy(update={"next_step_id":"wrong"})})
        invoke("large_reject", bad, None)
        assert repo.get_visual_supervision(data["original"].identity.task_id).digest() == reserve.record.digest()
        req = fixtures.request_for(data, "COMPLETE_CAPTURE", **fields)
        stored = invoke("large_new", req, "NEW_COMMIT")
        duplicate = invoke("large_duplicate", req, "HISTORICAL_DUPLICATE")
        assert stored.record.digest() == duplicate.record.digest()
        return {"engine": engine, "arm": arm, "paths": results}
    finally:
        repo.close()


def main():
    raws, count = archive()
    data = {"manifest_members": count, "archive": parse(raws), "controls": controls(raws[0]), "public": []}
    for engine in ("sqlite", "memory"):
        for arm in "ABBAAB":
            with tempfile.TemporaryDirectory() as directory:
                data["public"].append(public_arm(engine, arm, Path(directory)))
    print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
