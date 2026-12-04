"""回归已登记 75 mm 标记的零动作采集入口。"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pytest
from pydantic import ValidationError

from cloud_edge_robot_arm.simulation_runtime import worker
from cloud_edge_robot_arm.simulation_runtime.models import SimulationJobRecord
from cloud_edge_robot_arm.simulation_workbench.models import ExperimentDraft
from cloud_edge_robot_arm.vision import capture

RECIPE_PARAMETER = "r593_reset_recipe"
RECIPE = "teacher.reset.recipe.r593.v1"


def draft_payload(**changes: Any) -> dict[str, Any]:
    return {
        "backend": "MUJOCO",
        "scenarios": ["S01_NORMAL_STATIC"],
        "control_modes": ["PCSC"],
        "seeds": [7103842],
        "execution_scope": "CAPTURE_ONLY",
        "parameter_overrides": {RECIPE_PARAMETER: RECIPE, "timeout_seconds": 120},
        **changes,
    }


@pytest.mark.parametrize(
    "changes",
    [
        {"execution_scope": "VISUAL_PLANNING"},
        {"execution_scope": "VISION_CLOSED_LOOP"},
        {"backend": "ISAAC_SIM"},
        {"seeds": [32, 33]},
        {"domain_randomization": {"enabled": True}},
        {"parameter_overrides": {RECIPE_PARAMETER: "assets/foreign.xml", "timeout_seconds": 120}},
        {
            "parameter_overrides": {
                RECIPE_PARAMETER: RECIPE,
                "model_path": "foreign.xml",
                "timeout_seconds": 120,
            }
        },
        {"parameter_overrides": {RECIPE_PARAMETER: RECIPE, "timeout_seconds": 121}},
    ],
)
def test_r593_recipe_rejects_wrong_scope_or_user_overrides(changes: dict[str, Any]) -> None:
    with pytest.raises(ValidationError, match="r593 reset"):
        ExperimentDraft.model_validate(draft_payload(**changes))


@pytest.mark.parametrize("registered_on", ["draft", "manifest"])
def test_r593_one_sided_registration_is_rejected_before_camera(
    registered_on: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    marked = ExperimentDraft.model_validate(draft_payload())
    unmarked = ExperimentDraft.model_validate(draft_payload(parameter_overrides={}))
    persisted = SimpleNamespace(
        draft=(marked if registered_on == "draft" else unmarked).model_dump(mode="json"),
        manifest={
            "normalized_config": (marked if registered_on == "manifest" else unmarked).model_dump(
                mode="json"
            )
        },
        backend="MUJOCO",
        scenario_id="S01_NORMAL_STATIC",
        seed=7103842,
    )
    job = cast(SimulationJobRecord, persisted)
    subject = cast(
        worker.SimulationWorker,
        SimpleNamespace(_rgbd_work_dir=lambda _: tmp_path, repository=None, worker_id="test"),
    )

    def forbidden(**_: Any) -> object:
        pytest.fail("one-sided registration reached the simulator camera")

    monkeypatch.setattr(capture, "capture_simulated_observation", forbidden)
    if hasattr(worker.SimulationWorker, "_run_r593_reset"):
        subject._run_r593_reset = worker.SimulationWorker._run_r593_reset.__get__(subject)
    with pytest.raises(ValueError, match="r593 reset"):
        worker.SimulationWorker._run_rgbd(
            subject, job, marked if registered_on == "draft" else unmarked, start_monotonic=0.0
        )


def test_r593_simulation_reset_preserves_registered_orientation() -> None:
    pytest.importorskip("mujoco")
    from cloud_edge_robot_arm.simulation.config import SimulatorConfig
    from cloud_edge_robot_arm.simulation.models import PhysicalScenarioConfig
    from cloud_edge_robot_arm.simulation.mujoco.backend import MuJoCoPhysicsBackend

    initial = (0.9984878812375985, 0.0, 0.0, 0.05497227502706773)
    path = Path("assets/robots/franka_panda/scene.xml")
    xml = path.read_text().replace(
        '<body name="object" pos="0.45 0 0.035">',
        '<body name="object" pos="0.45 0 0.035" quat="' + " ".join(map(str, initial)) + '">',
    )
    backend = MuJoCoPhysicsBackend()
    try:
        backend.initialize(SimulatorConfig(domain_randomization=False), model_xml=xml)
        assert backend._model is not None and backend._data is not None
        addr = int(backend._model.joint("object_free").qposadr[0])
        assert backend._data.qpos[addr + 3 : addr + 7] == pytest.approx(initial)
        scenario = PhysicalScenarioConfig.scenario("S01_NORMAL_STATIC", seed=7103842)
        if hasattr(scenario, "object_quaternion_wxyz"):
            scenario = replace(scenario, object_quaternion_wxyz=initial)
        backend.reset(scenario)
        assert backend._data.qpos[addr + 3 : addr + 7] == pytest.approx(initial)
        assert backend.total_physics_steps == 0 and backend.command_records == []
        backend.reset(PhysicalScenarioConfig.scenario("S01_NORMAL_STATIC", seed=7103842))
        assert backend._data.qpos[addr + 3 : addr + 7] == pytest.approx((1, 0, 0, 0))
    finally:
        backend.shutdown()


@pytest.mark.parametrize(
    "orientation", [(1.0, 0.0, 0.0), (2.0, 0.0, 0.0, 0.0), (float("nan"), 0, 0, 1)]
)
def test_r593_reset_rejects_invalid_orientation(orientation: tuple[float, ...]) -> None:
    from cloud_edge_robot_arm.simulation.models import PhysicalScenarioConfig

    with pytest.raises(ValueError, match="finite unit quaternion"):
        replace(
            PhysicalScenarioConfig.scenario("S01_NORMAL_STATIC", seed=7),
            object_quaternion_wxyz=cast(tuple[float, float, float, float], orientation),
        )


def test_r593_recipe_reuses_original_75mm_asset(monkeypatch: pytest.MonkeyPatch) -> None:
    from cloud_edge_robot_arm.research import r593_reset_recipe as registration

    recipe = registration.load_r593_reset_recipe()
    assert recipe.marker.marker_id == 7
    assert recipe.marker.marker_size_m == pytest.approx(0.075)
    assert recipe.marker_center_in_object_m == pytest.approx([0, 0.1000, 0.03505])
    assert recipe.camera["calibration_version"] == "11612b15350b3a41"
    assert recipe.scenario(7).object_quaternion_wxyz == recipe.object_quaternion_wxyz
    read_original = registration._read_source

    def change_asset(path: Path) -> bytes:
        data = read_original(path)
        return data + b"\n" if path == recipe.model_path else data

    monkeypatch.setattr(registration, "_read_source", change_asset)
    with pytest.raises(ValueError, match="asset bytes changed"):
        registration.load_r593_reset_recipe()


@pytest.mark.parametrize("conflict", [None, "old_lease", "two_leases", "wrong_worker", "draft"])
def test_r593_recipe_requires_the_registered_active_job(
    conflict: str | None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from datetime import UTC, datetime, timedelta

    from cloud_edge_robot_arm.experiments.reproducibility import stable_hash
    from cloud_edge_robot_arm.research import r593_reset_recipe as registration
    from cloud_edge_robot_arm.simulation_runtime.models import (
        RuntimeJobStatus,
        SimulationJobAttempt,
        SimulationJobLease,
    )
    from cloud_edge_robot_arm.simulation_runtime.repository import SimulationJobRepository

    commit, tree = "1" * 40, "2" * 64
    monkeypatch.setattr(registration, "git_sha", lambda: commit)
    monkeypatch.setattr(registration, "current_source_tree_hash", lambda: tree)
    draft = ExperimentDraft.model_validate(draft_payload())
    normalized = draft.model_dump(mode="json")
    manifest = {"normalized_config": normalized, "source_commit": commit, "source_tree_hash": tree}
    fingerprint = stable_hash(manifest)
    manifest_id = "manifest-" + fingerprint[:12]
    job = SimulationJobRecord(
        job_id="job",
        run_id="run",
        batch_id="",
        backend="MUJOCO",
        control_mode="PCSC",
        scenario_id="S01_NORMAL_STATIC",
        seed=draft.seeds[0],
        manifest_id=manifest_id,
        reproducibility_hash=fingerprint,
        status=RuntimeJobStatus.RUNNING,
        draft=normalized,
        manifest={
            **manifest,
            "reproducibility_hash": fingerprint,
            "manifest_id": manifest_id,
            "schema_version": "phase11.simulation.v1",
            "run_count": 1,
        },
        attempt=1,
        timeout_seconds=120,
        worker_id="worker",
        lease_id="lease",
        source_commit=commit,
        source_tree_hash=tree,
    )
    now = datetime.now(UTC)
    lease = SimulationJobLease("lease", "job", "worker", now, now + timedelta(seconds=15), now)
    leases = [lease, replace(lease, lease_id="other")] if conflict == "two_leases" else [lease]
    if conflict == "old_lease":
        leases = [replace(lease, expires_at=now - timedelta(seconds=1))]
    active = replace(job, worker_id="foreign") if conflict == "wrong_worker" else job
    if conflict == "draft":
        active = replace(job, draft={**job.draft, "seeds": [71]})
    attempt = SimulationJobAttempt("job", "run", 1, "worker", now, None, "", "", {})
    repository = cast(
        SimulationJobRepository,
        SimpleNamespace(
            get_job=lambda _: active,
            list_leases=lambda _: leases,
            list_attempts=lambda _: [attempt],
        ),
    )
    if conflict:
        with pytest.raises(ValueError, match="first live Workbench owner and lease"):
            registration.check_r593_reset_job(repository, job, draft, worker_id="worker")
    else:
        leased_snapshot = replace(job, status=RuntimeJobStatus.LEASED, attempt=0)
        owned_attempt = registration.check_r593_reset_job(
            repository, leased_snapshot, draft, worker_id="worker"
        )
        assert owned_attempt == attempt and owned_attempt.attempt == 1
