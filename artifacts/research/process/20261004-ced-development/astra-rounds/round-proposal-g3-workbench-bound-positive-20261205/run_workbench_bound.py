"""One fixed-scene development run through the real Workbench and SQLite worker."""

import argparse
import fcntl
import hashlib
import json
import math
import os
import sqlite3
import subprocess
import sys
import threading
import time
from contextlib import ExitStack, closing
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
ROLE_ROOT = (
    ROOT / "cache/research/proposal-all-tests-sol62-20261130" / "plan-wait-sol62-worker-984583"
)
ROLE_TOOLS = HERE.parent / "round-proposal-plan-wait-live-sol62-role-20261205"
VECTOR = HERE.parent / "round-proposal-b0-vector-depth-role-requalification-20261202"
MAX_FRAME_AGE_S = 10.0
COMMIT = "fe46c8925a94808d13d1fe02d6b3f09fca366053"
SEEDS = {"queue-dry-02": 2026120503, "paid-once": 2026120502}


def read(path):
    return json.loads(path.read_bytes())


def save(path, payload):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(payload, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def prohibit_network(event, args):
    if event == "socket.getaddrinfo" or (
        event in {"socket.connect", "socket.sendto"} and args[0].family in {2, 10}
    ):
        raise PermissionError("internet restricted to the independently admitted paid phase")


class FrameWindow:
    """A narrower diagnostic transport admission tied to the actual live request's frame."""

    def __init__(self, error, clock=time.monotonic, utc_now=lambda: datetime.now(UTC)):
        self._error, self._clock, self._utc_now = error, clock, utc_now
        self._local = threading.local()
        self.events = []

    def plan_wrapper(self, original):
        def plan(request):
            observation = request.observation
            captured = observation.captured_at
            if captured.tzinfo is None:
                raise self._error("frame has no unambiguous UTC timestamp")
            initial_age = (self._utc_now() - captured).total_seconds()
            self._local.active = (observation, initial_age, self._clock())
            try:
                self.check("PLAN_BEFORE")
                draft = original(request)
                self.check("PLAN_AFTER")
                return draft
            finally:
                del self._local.active

        return plan

    def check(self, stage):
        context = getattr(self._local, "active", None)
        if context is None:
            raise self._error("only this live visual PLAN may reserve a request")
        observation, initial_age, initial_mono = context
        elapsed = self._clock() - initial_mono
        wall_age = (self._utc_now() - observation.captured_at).total_seconds()
        bound = max(wall_age, initial_age + elapsed)
        if (
            not all(
                math.isfinite(value) and value >= 0
                for value in (initial_age, elapsed, wall_age, bound)
            )
            or bound > MAX_FRAME_AGE_S
            or abs(wall_age - (initial_age + elapsed)) > 0.25
        ):
            raise self._error("visual PLAN exceeded the registered frame age or clock bound")
        self.events.append(
            {
                "stage": stage,
                "frame_sha256": observation.checksum_sha256,
                "captured_at": observation.captured_at.isoformat(),
                "age_s": bound,
            }
        )


def setup(runtime):
    sys.path[:0] = [str(runtime / "src"), str(runtime), str(ROLE_TOOLS), str(VECTOR)]
    from scripts import probe_rgbd_roles

    active_path = list(sys.path)
    import run_vector_nominal as previous

    sys.path[:] = active_path
    assert previous.probe is probe_rgbd_roles and previous.probe.ROOT == runtime
    assert subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip() == COMMIT
    manifest = read(ROLE_ROOT / "runtime-manifest.json")
    for name, row in manifest["files"].items():
        assert digest(runtime / name) == row["sha256"], name
    inputs = read(HERE / "plan.json")["inputs_sha256"]
    for name, expected in inputs.items():
        assert digest(ROOT / name) == expected, name
    original = ROLE_ROOT / "nominal/probe"
    verified = previous.freeze_evidence.verify_role_probe_evidence(original)
    assert verified["available"] and verified["scope"] == "NOMINAL_PROBE_ONLY"
    role = verified["report"]
    assert role["bundle_hash"] == read(ROLE_ROOT / "cold-a.json")["bundle_hash"]
    return previous, role


def options(stage, output, previous, role):
    from run_live_role import make_binding

    from cloud_edge_robot_arm.vision.model_resolver import (
        ModelConfigSnapshot,
        resolve_visual_planner,
    )

    settings = role["request_settings"]
    cloud = previous.RoleProviderSnapshot(**role["bundle"]["cloud_snapshot"])
    assert settings["model"] == previous.transport.MODEL
    if stage in {"vault", "paid-once"}:
        original = ROOT / "data/model_control.db"
        target = output / "profile.snapshot.sqlite"
        with (
            closing(sqlite3.connect(original.as_uri() + "?mode=ro", uri=True)) as source,
            closing(sqlite3.connect(target)) as dest,
        ):
            source.backup(dest)
        repository = previous.SQLiteModelProfileRepository(target)
        service = previous.ModelControlService(
            repository=repository, secret_store=previous.create_secret_store(original)
        )
        profile_id = repository.get_active_profile_id()
        assert profile_id
        profile = service.get_profile(profile_id)
        assert (
            profile.enabled
            and profile.secret_present
            and profile.model_name == previous.transport.MODEL
        )
        config = previous.probe.read_role_config(Path.cwd() / "configs/research/ced_roles.yaml")[
            "cloud"
        ]
        assert config["profile_id"] in (None, profile_id)
        planner, actual = previous.resolve_cloud_role(
            service,
            profile_id,
            source_hashes=cloud.source_hashes,
            allow_paid=True,
            image_size=tuple(config["image_size"]),
            coordinate_system=config["coordinate_system"],
            grasp_profile=config["grasp_profile"],
            available_model_ids=config["available_model_ids"],
            expected_model_family=config["model_family"],
        )
        assert actual.evidence() == cloud.evidence()
    else:
        model = ModelConfigSnapshot(
            provider=settings["provider"],
            model=settings["model"],
            endpoint=previous.transport.BASE_URL,
            weight_digest=settings["weight_digest"],
            quantization=settings["quantization"],
            image_size=tuple(settings["image_size"]),
            generation_parameters=settings["generation_parameters"],
            timeout_s=settings["timeout_s"],
            coordinate_system=settings["coordinate_system"],
            grasp_profile=settings["grasp_profile"],
        )
        planner = resolve_visual_planner(model, chat_path=settings["chat_path"], allow_paid=True)
        planner.role_config_version = settings["config_version"]
        planner.role_snapshot = cloud
    assert previous.cloud_request_settings(planner) == settings
    binding = make_binding(
        planner,
        cloud,
        previous.RoleProviderSnapshot(**role["edge_snapshot"]),
        role["device_source_hashes"],
        role["edge_policy"],
        Path.cwd(),
    )
    assert binding.bundle.digest() == role["bundle_hash"]
    return planner, binding


def one_request_budget(previous, window):
    class SinglePlanBudget(previous.NominalBudget):
        def _reserve(self, adapter, path, body):
            window.check("RESERVE_POST")
            images = [
                part
                for message in body.get("messages", [])
                if isinstance(message.get("content"), list)
                for part in message["content"]
                if part.get("type") == "image_url"
            ]
            if len(images) != 2:
                self._reject("PLAN_REQUIRES_TWO_IMAGES")
            return super()._reserve(adapter, path, body)

    return SinglePlanBudget(time.monotonic() + 125)


def verify_enqueued_manifest(validated, enqueued, original_draft, actual_draft, bounds):
    from cloud_edge_robot_arm.simulation_workbench.models import ExperimentManifest
    from cloud_edge_robot_arm.simulation_workbench.service import stable_hash

    canonical = lambda value: json.dumps(value, sort_keys=True, allow_nan=False)  # noqa: E731
    assert set(validated) == set(enqueued) == set(ExperimentManifest.model_fields)
    assert canonical(original_draft) == canonical(actual_draft)
    assert canonical({k: v for k, v in validated.items() if k != "created_at"}) == canonical(
        {k: v for k, v in enqueued.items() if k != "created_at"}
    )
    first = datetime.fromisoformat(validated["created_at"])
    second = datetime.fromisoformat(enqueued["created_at"])
    assert first.utcoffset() == second.utcoffset() == UTC.utcoffset(None)
    assert bounds[0] <= first <= bounds[1] <= bounds[2] <= second <= bounds[3]
    reproduction = stable_hash(
        {
            name: enqueued[name]
            for name in (
                "normalized_config",
                "source_commit",
                "source_tree_hash",
            )
        }
    )
    assert enqueued["reproducibility_hash"] == reproduction
    assert enqueued["manifest_id"] == "manifest-" + reproduction[:12]


def run_worker(stage, directory, previous, planner, binding):
    from run_live_role import select_software_egl
    from scripts.run_rgbd_pilot import _PilotWireCollector

    from cloud_edge_robot_arm.repositories.event_autonomy.sqlite import (
        SQLiteEventAutonomyRepository,
    )
    from cloud_edge_robot_arm.research.network import NetworkInjector, NetworkSchedule
    from cloud_edge_robot_arm.simulation_runtime.worker import SimulationWorker
    from cloud_edge_robot_arm.simulation_workbench.models import ExperimentDraft
    from cloud_edge_robot_arm.simulation_workbench.service import SimulationWorkbenchService
    from cloud_edge_robot_arm.vision.planner import RGBDModelCallFailed

    output = directory / "simulation"
    output.mkdir()
    os.environ["SIMULATION_RUNTIME_DB"] = str(output / "jobs.sqlite")
    wire_dir = directory / "wire-evidence"
    wire_dir.mkdir()
    collector = _PilotWireCollector(wire_dir, secret=planner._api_key)
    window = FrameWindow(RGBDModelCallFailed)
    planner.plan = window.plan_wrapper(planner.plan)

    def observe(phase, path, body):
        collector.observe(phase, path, body)
        window.check(phase)

    planner.raw_transport_observer = observe
    planner.cost_ledger = collector.ledger
    seed = SEEDS[stage]
    if stage == "queue-dry-02":
        planner.network_injector = NetworkInjector(
            NetworkSchedule(schedule_id="offline-dry-loss", rtt_ms=0, loss_rate=1.0, seed=seed)
        )
    draft = ExperimentDraft(
        backend="MUJOCO",
        run_type="SINGLE",
        input_mode="RGBD",
        execution_scope="VISION_CLOSED_LOOP",
        scenarios=["S01_NORMAL_STATIC"],
        control_modes=["PCSC"],
        seeds=[seed],
        user_instruction="Move the blue block to the green region.",
        parameter_overrides={"advance_physics_during_wait": False, "timeout_seconds": 120},
        tags=["source-consistency-development", "fixed-S01-repeat"],
    )
    service = SimulationWorkbenchService(artifact_root=output)
    service.runtime.start()
    dispatcher = service.runtime.dispatcher
    dispatcher.stop()
    assert dispatcher._thread is not None and not dispatcher._thread.is_alive()
    repository = service.runtime.repository
    assert not repository.list_jobs()
    time_bounds = [datetime.now(UTC)]
    mono_bounds = [time.monotonic_ns()]
    receipt = service.validate(draft)
    time_bounds.append(datetime.now(UTC))
    mono_bounds.append(time.monotonic_ns())
    assert receipt.valid and not receipt.blockers and receipt.run_count == 1
    assert receipt.manifest.source_commit == COMMIT
    time_bounds.append(datetime.now(UTC))
    mono_bounds.append(time.monotonic_ns())
    registered = service.create_run(draft)
    time_bounds.append(datetime.now(UTC))
    mono_bounds.append(time.monotonic_ns())
    assert not dispatcher._thread.is_alive()
    [job] = repository.list_jobs()
    assert job.status.value == "QUEUED" and not job.lease_id and job.attempt == 0
    before = receipt.manifest.model_dump(mode="json")
    intended = draft.model_dump(mode="json")
    verify_enqueued_manifest(before, job.manifest, intended, job.draft, time_bounds)
    assert job.manifest_id == job.manifest["manifest_id"]
    assert job.reproducibility_hash == job.manifest["reproducibility_hash"]
    assert job.run_id == registered.run_id
    controls = {
        "changed_source": (job.manifest | {"source_commit": "0" * 40}, job.draft),
        "changed_nested_configuration": (job.manifest | {"normalized_config": {}}, job.draft),
        "changed_draft": (job.manifest, job.draft | {"user_instruction": "wrong task"}),
        "missing_field": ({k: v for k, v in job.manifest.items() if k != "run_count"}, job.draft),
        "naive_creation_time": (job.manifest | {"created_at": "2026-12-05T00:00:00"}, job.draft),
        "creation_time_outside_window": (
            job.manifest | {"created_at": time_bounds[0].isoformat()},
            job.draft,
        ),
    }
    rejected = []
    for name, (changed_manifest, changed_draft) in controls.items():
        try:
            verify_enqueued_manifest(before, changed_manifest, intended, changed_draft, time_bounds)
        except (AssertionError, ValueError):
            rejected.append(name)
        else:
            raise AssertionError(f"manifest negative control accepted: {name}")
    save(
        directory / "queued.json",
        {
            "draft": job.draft,
            "manifest": job.manifest,
            "validation_manifest": before,
            "utc_call_bounds": [stamp.isoformat() for stamp in time_bounds],
            "monotonic_call_bounds_ns": mono_bounds,
            "manifest_negative_controls": rejected,
            "job_id": job.job_id,
            "run_id": registered.run_id,
            "queued": True,
        },
    )
    event_store = SQLiteEventAutonomyRepository(output / "events.sqlite")

    transport = one_request_budget(previous, window)
    worker = SimulationWorker(
        worker_id=f"g3-source-workbench-{seed}",
        backend="MUJOCO",
        repository=repository,
        artifact_root=output,
        planner_factory=lambda: planner,
        visual_role_binding=binding,
        visual_event_repository=event_store,
        visual_robot_id=f"g3-sim-{seed}",
        operational_time_mode="UTC_LEGACY_VETO",
    )
    try:
        with ExitStack() as locks:
            for path in previous.LOCKS:
                fcntl.flock(locks.enter_context(path.open("rb")), fcntl.LOCK_EX | fcntl.LOCK_NB)
            select_software_egl(previous)
            with patch.object(previous.BASE, "MAX_REQUESTS", 1), transport.installed():
                assert worker.poll_once()
    finally:
        event_store.close()
        save(directory / "transport.json", transport.report())
        save(directory / "frame-age.json", window.events)
        save(wire_dir / "costs.json", collector.ledger.export())
    current = repository.get_job(job.job_id)
    [attempt] = repository.list_attempts(job.run_id)
    assert not dispatcher._thread.is_alive()
    save(
        directory / "outcome.json",
        {
            "job_id": job.job_id,
            "run_id": job.run_id,
            "seed": seed,
            "status": current.status.value,
            "attempt": attempt.attempt,
            "worker_id": attempt.worker_id,
            "artifact_root": job.artifact_root,
            "attempt_result": attempt.result,
            "ordinary_native_gates_used": True,
        },
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("vault", "queue-dry-02", "paid-once"))
    parser.add_argument("output", type=Path)
    parser.add_argument("parent_network_namespace")
    args = parser.parse_args()
    os.umask(0o077)
    if args.stage != "paid-once":
        assert str(Path("/proc/self/ns/net").readlink()) != args.parent_network_namespace
        sys.addaudithook(prohibit_network)
    else:
        # Check the independent dry run before consuming the paid launch claim.
        dry = args.output / "queue-dry-02"
        finished = read(dry / "outcome.json")
        assert finished["attempt"] == 1 and finished["status"] == "FAILED"
        control = read(dry / "transport.json")
        assert control["reserved_requests"] == 1 and control["http_request_entries"] == 0
        assert read(args.output / "vault/credential.json")["valid"]
        assert read(args.output / "offline-controls.json")["valid"]
    previous, role = setup(Path.cwd())
    directory = args.output / args.stage
    directory.mkdir(mode=0o700)
    planner, binding = options(args.stage, directory, previous, role)
    if args.stage == "vault":
        save(directory / "credential.json", {"valid": True, "bundle": binding.bundle.digest()})
        return
    run_worker(args.stage, directory, previous, planner, binding)


if __name__ == "__main__":
    main()
