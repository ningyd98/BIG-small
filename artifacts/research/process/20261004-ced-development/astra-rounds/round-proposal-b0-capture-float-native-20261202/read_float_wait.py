"""Cold-read one isolated B0 native run without assuming the old timing outcome."""

import hashlib
import json
import runpy
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
PRIVATE = ROOT / "cache/research/proposal-all-tests-sol62-20261130/b0-capture-float-native-01"
TRIAL = PRIVATE / "native"
RAW = TRIAL / "case/raw_episode_v3"
BACKEND = "src/cloud_edge_robot_arm/simulation/mujoco/backend.py"
HELPER = HERE.parent / "round-proposal-b0-native-monitor-floor-20261202/read_native_monitor.py"


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def check_source_gate():
    roles, gates = [], []
    manifests = read(PRIVATE / "source-manifests.json")
    for arm, manifest in zip(("baseline", "candidate"), manifests, strict=True):
        assert (PRIVATE / f"{arm}.execute.exit").read_text() == "0\n"
        assert (PRIVATE / f"{arm}.role.exit").read_text() == "0\n"
        el = ElementTree.parse(PRIVATE / f"{arm}.xml").find("testsuite")
        assert [el.get(name) for name in ("tests", "failures", "errors", "skipped")] == [
            "185",
            "0",
            "0",
            "0",
        ]
        roles.append(read(PRIVATE / f"{arm}.role.json"))
        gates.append(read(PRIVATE / f"{arm}.execute.source.json"))
        tree = PRIVATE / arm
        assert all(sha(tree / name) == value for name, value in manifest.items())
        assert all(manifest[path] == value for path, value in roles[-1]["inventory"].items())
    a, b = roles
    assert len(a["inventory"]) == len(b["inventory"]) == 53
    assert a["inventory"].keys() == b["inventory"].keys()
    assert [name for name in a["inventory"] if a["inventory"][name] != b["inventory"][name]] == [
        BACKEND
    ]
    assert gates[0]["nodes"] == gates[1]["nodes"] and len(gates[0]["nodes"]) == 185
    assert read(TRIAL / "actual-worker-sources.json") == b["inventory"]
    loaded = read(TRIAL / "imported-project.json")
    assert all(manifests[1][path] == value for path, value in loaded.items())
    assert loaded[BACKEND] == b["backend_sha256"]
    return len(loaded), b["backend_sha256"]


def rebuild_wait(timing, raw):
    helper = runpy.run_path(str(HELPER), run_name="readonly_native_monitor_helpers")
    ledger = read(raw / "allocation-ledger.json")
    operations = ledger["backend_operation_allocations"]
    events = ledger["backend_operation_ledger"]
    assert ledger["actual_observed_reset"] and ledger["observer_failures"] == []
    all_pairs = helper["operations_by_begin"](events, operations)
    first, last = timing["setup"]["physics_step"], timing["physical_step_at_return"]
    assert (first, last) == (120, 128) and timing["observer_steps"] == list(range(121, 129))
    pairs = helper["wait_operations"](events, first, last)
    assert len(pairs) == 17 and all(pair in all_pairs for pair in pairs)
    captures = [pair for pair in all_pairs if pair[0]["kind"] == "CAPTURE"]
    assert captures[-1] == pairs[-1]
    measured = timing["measurement"]
    spans = measured["spans"]
    assert measured["other_threads"] == []
    children, own = helper["exclusive"](spans, measured["owner_thread"])
    [root] = children[None]
    assert root["label"] == "original _advance_wait_steps"
    [step] = [
        child for child in children[root["index"]] if child["label"] == "MuJoCoPhysicsBackend.step"
    ]
    step_children = children[step["index"]]
    [update] = [child for child in step_children if child["label"] == helper["CACHE_UPDATE"]]
    step_notices = sorted(
        (child for child in step_children if child["label"] == helper["EMIT"]),
        key=lambda row: row["start_wall_ns"],
    )
    capture_notices = sorted(
        (child for child in children[update["index"]] if child["label"] == helper["EMIT"]),
        key=lambda row: row["start_wall_ns"],
    )
    marks = sorted(
        (
            child
            for child in step_children
            if child["label"].endswith("._capture_completed_physics_step")
        ),
        key=lambda row: row["start_wall_ns"],
    )
    monitors = sorted(
        (
            child
            for child in step_children
            if child["label"] == "_VisualEpisode.monitor_physics_state"
        ),
        key=lambda row: row["start_wall_ns"],
    )
    assert (
        len(marks) == len(monitors) == 8 and len(step_notices) == 32 and len(capture_notices) == 2
    )
    for index, (monitor, mark) in enumerate(zip(monitors, marks, strict=True)):
        assert step_notices[index * 4 + 3]["end_wall_ns"] <= monitor["start_wall_ns"]
        assert monitor["end_wall_ns"] <= mark["start_wall_ns"]
    assert marks[-1]["end_wall_ns"] <= update["start_wall_ns"]
    assert len([span for span in spans if span["label"] == helper["EMIT"]]) == 34
    capture = capture_notices[-1]
    assert not children[capture["index"]]
    groups = Counter()
    for span in spans:
        groups[span["group"]] += own[span["index"]]["wall"]
    assert dict(groups) == measured["owner_self_wall_ns_by_group"]
    assert sum(groups.values()) == root["inclusive_wall_ns"] == measured["owner_wall_ns"]
    assert [row["physics_step"] for row in measured["intervals"]] == [None, *range(121, 129), None]
    assert sum(row["wall_ns"] for row in measured["intervals"]) == measured["owner_wall_ns"]
    registration = read(TRIAL / "registration.json")
    camera = registration["scene"]["scene_parameters"]["camera"]
    frame = helper["frame_receipts"](raw, ledger, captures, camera, 1 / 240)
    return {
        "groups": dict(groups),
        "notices_in_wait": len(step_notices) + len(capture_notices),
        "interval_physics_steps": timing["observer_steps"],
        "owner_wall_ns": measured["owner_wall_ns"],
        "owner_cpu_ns": measured["owner_cpu_ns"],
        "capture_operation": pairs[-1][1]["operation_id"],
        "capture_end": own[capture["index"]],
        "capture_update_wall_ns": update["inclusive_wall_ns"],
        "calls": dict(Counter(span["label"] for span in spans)),
        "frame": frame,
    }


def main():
    for round_path in (HERE, HERE.parent / "round-proposal-b0-float-catalog-seed-20261202"):
        manifest = read(round_path / "plan.json")["input_sha256"]
        assert all(sha(ROOT / name) == expected for name, expected in manifest.items())
    actual_imports, backend = check_source_gate()
    registration = read(TRIAL / "registration.json")
    catalog = read(TRIAL / "reference-ledger.json")
    assert registration["references_compared"] == catalog["current_references"]
    assert (
        registration["nearest_reference"]["axis_gap_m"]
        > registration["geometry_radius_limit_m"]
        == 0.002
    )
    assert len(catalog["g4_allocations"]) == 11 and len(catalog["g4_reset_rows"]) == 11
    assert catalog["g4_reset_rows"][-1]["scene_seed"] == 2026103278
    assert catalog["g4_reset_rows"][-1]["protocol_generation_seed"] == 2026100507
    worker = read(TRIAL / "worker-source.json")
    assert worker["compiled_scene_sha256"] == registration["scene_xml_sha256"]
    assert (
        worker["status"] == worker["attempt_result"]
        and worker["research_acceptance"] == "NOT_ACCEPTED"
    )
    timing = read(TRIAL / "native-timing.json")
    assert timing["cloud_requests"] == timing["commands"] == timing["formal_credited"] == 0
    assert read(TRIAL / "case/commands.json") == read(TRIAL / "case/fault-events.json") == []
    assert len([row for row in read(TRIAL / "physical.json")["safety_events"]]) == 0
    assert (PRIVATE / "native-run.exit").read_text() == "0\n"
    native = rebuild_wait(timing, RAW)
    budget = registration["maximum_batch_wall_s"]
    assert budget == 8 / 240
    renderer = read(TRIAL / "egl.json")
    assert "llvmpipe" in renderer["renderer"].lower()
    largest = max(native["groups"], key=native["groups"].get)
    print(
        json.dumps(
            {
                "seed": registration["scene"]["seed"],
                "references": registration["references_compared"],
                "nearest_axis_gap_m": registration["nearest_reference"]["axis_gap_m"],
                "worker_status": worker["status"],
                "worker_sources_verified": 53,
                "imported_project_files": actual_imports,
                "backend_sha256": backend,
                "runtime": renderer,
                "budget_s": budget,
                "native_real_time_pass": native["owner_wall_ns"] <= budget * 1e9,
                "native": native,
                "largest_remaining_component": largest,
                "wall_with_install_ns": timing["claim_window_wall_ns_with_installation"],
                "evidence_input_sha256": {
                    path.name: sha(path)
                    for path in (
                        TRIAL / "native-timing.json",
                        RAW / "allocation-ledger.json",
                        RAW / "raw-artifacts.json",
                        TRIAL / "actual-worker-sources.json",
                        TRIAL / "reference-ledger.json",
                        TRIAL / "worker-source.json",
                    )
                },
                "formal_b0_added": 0,
                "cloud_calls": 0,
                "commands": 0,
            },
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
