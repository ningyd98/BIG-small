"""CPU controls for promoting a frozen prepare-only recovery lineage."""

import json
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from threading import Barrier

import pytest
from tests.test_protocol_generation_sources import api, wall_v3_namespaces


@pytest.fixture
def prepared_parent(tmp_path):
    origin, _, _, _, v3, registration = wall_v3_namespaces(tmp_path)
    v4 = tmp_path / "registered-v4"
    reviewed = api().prepare_successor_generation(
        v3, v4, expected_predecessor_hash=registration["protocol_hash"]
    )
    return origin, v4, reviewed["protocol_hash"]


def register(tmp_path, parent, name="executable"):
    _, v4, digest = parent
    path = tmp_path / name
    reviewed = api().prepare_successor_generation(v4, path, expected_predecessor_hash=digest)
    return path, reviewed["protocol_hash"]


def test_v5_keeps_parent_and_allows_its_own_append(tmp_path, prepared_parent, monkeypatch):
    gen = api()
    origin, v4, h4 = prepared_parent
    parent_bytes = (v4 / "generation.json").read_bytes()
    immutable = gen._read(v4 / "generation.json")["predecessor_evidence_hashes"]
    v5, h5 = register(tmp_path, prepared_parent)
    header_bytes = (v5 / "generation.json").read_bytes()
    plan = gen.preflight_generation(v5, "recovery-0002")
    assert plan["execution_enabled"] is True and plan["attempted"] == 1
    assert plan["payload_hashes"] == gen._read(v4 / "generation.json")["payload_hashes"]
    assert plan["wall_contract"] == gen._V3_WALL_CONTRACT
    assert plan["allocation_directory"] == str(origin / "allocations")
    calls = []
    lease = object()

    @contextmanager
    def renderer(path):
        assert path == origin.parent / "renderer.lock"
        yield lease

    def collection(actual, output, *, wall_lease):
        assert wall_lease is lease and actual == plan
        assert output == tmp_path / "output"
        calls.append(actual["protocol_hash"])
        raise RuntimeError("CPU control: no physics collected")

    monkeypatch.setattr(gen, "renderer_exclusive", renderer)
    monkeypatch.setattr(gen, "_run_physical", collection)
    with pytest.raises(ValueError, match="prepare-only"):
        gen.execute_recovery_once(
            v4, "recovery-0002", tmp_path / "forbidden", expected_protocol_hash=h4
        )
    result = gen.execute_recovery_once(
        v5, "recovery-0002", tmp_path / "output", expected_protocol_hash=h5
    )
    assert calls == [h5] and result["status"] == "FAILED"
    assert result["schema_version"] == "ced.recovery-generation-result.v3"
    assert result["attempted"] == 2 and result["g4_measured"] is False
    next_plan = gen.preflight_generation(v5, "recovery-0003")
    assert next_plan["protocol_hash"] == h5 and next_plan["attempted"] == 2
    with pytest.raises(ValueError, match="already consumed"):
        gen.preflight_generation(v5, "recovery-0002")
    assert (v4 / "generation.json").read_bytes() == parent_bytes
    assert (v5 / "generation.json").read_bytes() == header_bytes
    assert all(gen._hash(gen.Path(path)) == digest for path, digest in immutable.items())


def test_v5_rejects_sha_alias_and_historical_change(tmp_path, prepared_parent):
    gen = api()
    origin, v4, _ = prepared_parent
    with pytest.raises(ValueError):
        gen.prepare_successor_generation(
            v4, tmp_path / "wrong-parent", expected_predecessor_hash="a" * 64
        )
    assert not (tmp_path / "wrong-parent").exists()
    v5, h5 = register(tmp_path, prepared_parent)
    assert not (origin / "allocations/recovery-0002-attempt-1.json").exists()
    with pytest.raises(ValueError, match="review protocol hash"):
        gen.execute_recovery_once(
            v5, "recovery-0002", tmp_path / "wrong", expected_protocol_hash="a" * 64
        )
    with pytest.raises(ValueError):
        gen.execute_recovery_once(
            v5, "recovery-0002", origin / "raw-alias", expected_protocol_hash=h5
        )
    assert not (origin / "allocations/recovery-0002-attempt-1.json").exists()
    header = gen._read(v4 / "generation.json")
    original = gen.Path(next(iter(header["predecessor_evidence_hashes"])))
    original.write_bytes(original.read_bytes() + b"\n")
    with pytest.raises(ValueError):
        gen.preflight_generation(v5, "recovery-0002")


@pytest.mark.parametrize("lineage", ("v4", "sibling", "outsider"))
def test_v5_refuses_allocations_without_executable_lineage(tmp_path, prepared_parent, lineage):
    gen = api()
    origin, _, h4 = prepared_parent
    v5, _ = register(tmp_path, prepared_parent)
    _, sibling = register(tmp_path, prepared_parent, "sibling")
    foreign = {"v4": h4, "sibling": sibling, "outsider": "a" * 64}[lineage]
    record = {
        "assignment_id": "recovery-0002",
        "attempt": 1,
        "state": "ALLOCATED",
        "protocol_hash": foreign,
        "output": str(tmp_path / "foreign-out"),
    }
    (origin / "allocations/recovery-0002-attempt-1.json").write_text(json.dumps(record))
    with pytest.raises(ValueError, match="identity/version mismatch"):
        gen.preflight_generation(v5, "recovery-0003")


def test_v5_allocation_is_exclusive_under_concurrent_preflights(
    tmp_path, prepared_parent, monkeypatch
):
    gen = api()
    v5, h5 = register(tmp_path, prepared_parent)
    preflight = gen.preflight_generation
    barrier = Barrier(2, timeout=10)

    def synchronized(*args, **kwargs):
        ready = preflight(*args, **kwargs)
        barrier.wait()
        return ready

    def no_physics(*_args, **_kwargs):
        raise RuntimeError("CPU control: no physics collected")

    monkeypatch.setattr(gen, "_collect_registered_recovery", no_physics)
    monkeypatch.setattr(gen, "preflight_generation", synchronized)

    def allocate(index):
        try:
            return gen.execute_recovery_once(
                v5, "recovery-0002", tmp_path / f"out-{index}", expected_protocol_hash=h5
            )["status"]
        except FileExistsError:
            return "ALLOCATION_ALREADY_WRITTEN"

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(allocate, range(2))) == ["ALLOCATION_ALREADY_WRITTEN", "FAILED"]
