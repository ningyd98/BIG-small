"""Software source/compiler checks, with no fake actual owner or physical success."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from importlib import import_module

import pytest

from cloud_edge_robot_arm.contracts import SkillName
from cloud_edge_robot_arm.simulation_runtime.models import RuntimeJobStatus
from cloud_edge_robot_arm.simulation_runtime.sqlite_repository import SQLiteSimulationJobRepository
from tests.test_visual_owner_registration import values


def api():
    return import_module("cloud_edge_robot_arm.vision.worker_owner")


@pytest.fixture
def running(tmp_path):
    repo = SQLiteSimulationJobRepository(tmp_path / "jobs.db")
    job = repo.create_job(
        run_id="source-run",
        batch_id="",
        backend="MUJOCO",
        scenario_id="S01_NORMAL_STATIC",
        control_mode="CLOUD",
        seed=0,
        manifest_id="source-manifest",
        reproducibility_hash="a" * 64,
        draft={},
        timeout_seconds=120,
        max_attempts=2,
        artifact_root="software-attempt",
        source_commit="software-only",
        source_tree_hash="b" * 64,
    )
    repo.update_status_cas(
        job.job_id,
        expected=RuntimeJobStatus.CREATED,
        next_status=RuntimeJobStatus.QUEUED,
        reason_code="software",
        worker_id="",
        lease_id="",
    )
    lease = repo.acquire_lease(worker_id="source-worker", backend="MUJOCO", lease_ttl_seconds=60)
    assert lease is not None
    stale = repo.get_job(job.job_id)
    attempt = repo.start_attempt(job.job_id, worker_id="source-worker")
    for old, new in [
        (RuntimeJobStatus.LEASED, RuntimeJobStatus.STARTING),
        (RuntimeJobStatus.STARTING, RuntimeJobStatus.RUNNING),
    ]:
        assert repo.update_status_cas(
            job.job_id,
            expected=old,
            next_status=new,
            reason_code="software",
            worker_id="source-worker",
            lease_id=lease.lease_id,
            expected_lease_id=lease.lease_id,
        )
    return repo, stale, lease, attempt


def read(running, **changes):
    repo, job, lease, _ = running
    args = dict(
        job_id=job.job_id, run_id=job.run_id, worker_id=lease.worker_id, lease_id=lease.lease_id
    )
    args.update(changes)
    return api().read_visual_worker_lease(repo, **args)


def test_actual_repository_reread_joins_new_attempt_instead_of_old_job(running):
    _, old, _, attempt = running
    assert old.attempt == 0
    source = read(running)
    assert source.attempt == attempt.attempt == 1
    assert source.scope == "WORKER_LEASE_SOURCE_ONLY"
    assert not hasattr(source, "execution_admitted")
    assert source.digest() == source.digest()
    detached = source.to_payload()
    detached["attempt"] = 99
    assert source.attempt == 1


@pytest.mark.parametrize("field", ["run_id", "worker_id", "lease_id"])
def test_foreign_source_identity_cannot_attach(running, field):
    with pytest.raises(ValueError):
        read(running, **{field: "foreign"})


@pytest.mark.parametrize("kind", ["released", "cancelled", "expired", "ended", "two_open"])
def test_missing_live_lease_or_unique_open_attempt_rejects(running, kind):
    repo, job, lease, attempt = running
    if kind == "released":
        repo.release_lease(lease.lease_id)
    elif kind == "cancelled":
        repo.request_cancel(job.job_id)
    elif kind == "ended":
        repo.finish_attempt(
            job.job_id,
            attempt=attempt.attempt,
            result="FAILED",
            error="software",
            artifact_paths={},
        )
    elif kind == "two_open":
        repo.start_attempt(job.job_id, worker_id=lease.worker_id)
    with pytest.raises(ValueError):
        read(running, **({"now": lease.expires_at} if kind == "expired" else {}))


def test_rewritten_repository_subclass_is_not_a_source_provider(running):
    repo, job, lease, _ = running

    class ForgedRepository(SQLiteSimulationJobRepository):
        pass

    forged = ForgedRepository(repo.database_path)
    with pytest.raises(TypeError):
        api().read_visual_worker_lease(
            forged,
            job_id=job.job_id,
            run_id=job.run_id,
            worker_id=lease.worker_id,
            lease_id=lease.lease_id,
        )


def compilation(running):
    source = read(running)
    data = values()
    before = data["original"]
    now = datetime.now(UTC)
    observation = data["online"].observation.model_validate(
        {
            **data["online"].observation.model_dump(),
            "captured_at": now,
            "checksum_sha256": "",
        }
    )
    contract = before.contract.model_copy(
        update={"issued_at": now, "valid_until": now + timedelta(seconds=60)}, deep=True
    )
    identity = source.identity(
        episode_id=observation.episode_id,
        task_id=contract.task_id,
        plan_id="source-plan",
        robot_id="simulator-instance",
    )
    sources = {name: "a" * 64 for name in api().REQUIRED_COMPILER_SOURCES}
    return dict(
        lease_source=source,
        identity=identity,
        contract=contract,
        observation=observation,
        proposal_hash="b" * 64,
        role_bundle_hash="c" * 64,
        source_hashes=sources,
        registered_at=now,
        task_deadline_at=now + timedelta(seconds=55),
        verification_deadline_at=now + timedelta(seconds=40),
    )


def test_compile_preserves_original_and_adds_full_local_canonical_requirements(running):
    data = compilation(running)
    original = api().compile_worker_original_plan(**data)
    assert original.contract.model_dump(mode="json") == data["contract"].model_dump(mode="json")
    requirement = original.requirements["move"]
    assert {c.name for c in requirement.preconditions} >= {
        "target_visible",
        "target_reachable",
        "gripper_open",
    }
    assert "tcp_above_target" in {c.name for c in requirement.postconditions}
    target = next(c for c in requirement.postconditions if c.name == "tcp_at_resolved_target")
    assert target.tolerances["max_distance_m"] == 0.02
    assert target.tolerances["target_reference"] == "grounded_step.parameters.target_pose"
    assert requirement.allowed_error_m == 0.01 and requirement.ordinary_ttl_s == 5.0
    assert requirement.sensor_requirements == ("rgbd",)
    assert requirement.original_step.retry_limit == data["contract"].steps[0].retry_limit
    assert original.effective_deadline_at == data["verification_deadline_at"]
    data["contract"].steps[0].parameters["object_id"] = "changed"
    assert original.contract.steps[0].parameters["object_id"] != "changed"


@pytest.mark.parametrize(
    "kind",
    [
        "foreign_attempt",
        "foreign_frame",
        "missing_calibration",
        "missing_source",
        "empty_source",
        "expired",
    ],
)
def test_complete_registered_identity_frame_sources_and_deadlines_required(running, kind):
    data = compilation(running)
    if kind == "foreign_attempt":
        data["identity"] = replace(data["identity"], attempt=2)
    elif kind == "foreign_frame":
        data["observation"] = data["observation"].model_copy(
            update={"episode_id": "foreign"}, deep=True
        )
    elif kind == "missing_calibration":
        data["observation"] = data["observation"].model_copy(
            update={"calibration_version": None}, deep=True
        )
    elif kind == "missing_source":
        data["source_hashes"].pop(next(iter(api().REQUIRED_COMPILER_SOURCES)))
    elif kind == "empty_source":
        data["source_hashes"] = {}
    elif kind == "expired":
        data["task_deadline_at"] = data["registered_at"]
    with pytest.raises(ValueError):
        api().compile_worker_original_plan(**data)


def test_unsupported_skill_has_no_invented_requirements(running):
    data = compilation(running)
    contract = data["contract"]
    contract.steps[0] = contract.steps[0].model_copy(update={"skill": SkillName.HOME}, deep=True)
    with pytest.raises(ValueError):
        api().compile_worker_original_plan(**data)


def test_source_reader_rejects_lexical_root_symlinks_and_changed_bytes(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    target = root / "source.py"
    target.write_text("SOURCE = 1\n")
    import hashlib

    expected = {"source.py": hashlib.sha256(target.read_bytes()).hexdigest()}
    result = api().pin_worker_source_inventory(root, expected, required_paths={"source.py"})
    assert dict(result) == expected
    alias = tmp_path / "alias"
    alias.symlink_to(root, target_is_directory=True)
    with pytest.raises(ValueError):
        api().pin_worker_source_inventory(alias, expected, required_paths={"source.py"})
    target.write_text("SOURCE = 2\n")
    with pytest.raises(ValueError):
        api().pin_worker_source_inventory(root, expected, required_paths={"source.py"})


def effect_values(running):
    from tests.test_visual_owner_registration import bind

    data = compilation(running)
    original = api().compile_worker_original_plan(**data)
    grounding = replace(
        bind(),
        original_plan_hash=original.digest(),
        current_identity=original.identity,
        original_requirements=original.requirements["move"],
        plan_version=original.contract.plan_version,
        command_seq=original.contract.command_seq,
        grounding_source_hashes=original.source_hashes,
        created_at=data["registered_at"],
        valid_until=data["registered_at"] + timedelta(seconds=2),
    )
    return original, grounding


def test_effect_coordinates_come_only_from_bound_step_and_original_template_is_preserved(running):
    original, grounding = effect_values(running)
    original_hash = original.digest()
    conditions = api().grounded_worker_effect_conditions(original, grounding)
    target = next(c for c in conditions if c.name == "tcp_at_resolved_target")
    assert {axis: target.tolerances[f"target_{axis}"] for axis in "xyz"} == {
        "x": 0.2,
        "y": 0.1,
        "z": 0.16,
    }
    template = next(
        c for c in original.requirements["move"].postconditions if c.name == target.name
    )
    assert all(target.tolerances[key] == value for key, value in template.tolerances.items())
    assert not any(f"target_{axis}" in template.tolerances for axis in "xyz")
    assert [c.name for c in conditions] == [
        c.name for c in original.requirements["move"].postconditions
    ]
    assert original.digest() == original_hash
    with pytest.raises(TypeError):
        target.tolerances["target_x"] = 99


@pytest.mark.parametrize(
    "kind",
    [
        "foreign_hash",
        "foreign_identity",
        "foreign_version",
        "foreign_requirement",
        "foreign_source",
        "missing_pose",
        "bool_coordinate",
    ],
)
def test_effect_instantiation_requires_original_binding_and_strict_pose(running, kind):
    import json

    original, grounding = effect_values(running)
    if kind == "foreign_hash":
        grounding = replace(grounding, original_plan_hash="f" * 64)
    elif kind == "foreign_identity":
        grounding = replace(grounding, current_identity=replace(original.identity, attempt=2))
    elif kind == "foreign_version":
        grounding = replace(grounding, command_seq=grounding.command_seq + 1)
    elif kind == "foreign_requirement":
        grounding = replace(
            grounding, original_requirements=values()["original"].requirements["move"]
        )
    elif kind == "foreign_source":
        grounding = replace(grounding, grounding_source_hashes={"foreign.py": "a" * 64})
    else:
        step = grounding.grounded_step
        if kind == "missing_pose":
            step.parameters.pop("target_pose")
        else:
            step.parameters["target_pose"]["x"] = True
        grounding = replace(grounding, _grounded_step_json=json.dumps(step.model_dump(mode="json")))
    with pytest.raises(ValueError):
        api().grounded_worker_effect_conditions(original, grounding)


def test_original_minimum_safe_height_is_never_replaced_by_fixed_local_default(running):
    data = compilation(running)
    safety = data["contract"].safety_constraints.model_copy(update={"minimum_safe_height": 0.21})
    data["contract"] = data["contract"].model_copy(update={"safety_constraints": safety}, deep=True)
    original = api().compile_worker_original_plan(**data)
    assert all(
        c.tolerances["minimum_safe_height"] == 0.21
        for r in original.requirements.values()
        for c in (*r.preconditions, *r.postconditions)
    )


@pytest.mark.parametrize(
    "skill,pre,post",
    [
        (
            SkillName.MOVE_ABOVE,
            {"target_visible", "target_reachable", "gripper_open"},
            {"tcp_at_resolved_target"},
        ),
        (
            SkillName.APPROACH,
            {"target_visible", "target_reachable", "gripper_open"},
            {"tcp_at_resolved_target"},
        ),
        (
            SkillName.GRASP,
            {"target_visible", "target_reachable", "gripper_open"},
            {"gripper_holding"},
        ),
        (
            SkillName.LIFT,
            {"gripper_holding"},
            {
                "gripper_holding",
                "tcp_at_resolved_target",
                "object_held",
                "object_lifted",
                "object_stable",
            },
        ),
        (
            SkillName.MOVE_TO_REGION,
            {"gripper_holding"},
            {"gripper_holding", "tcp_at_resolved_target"},
        ),
        (SkillName.PLACE, {"gripper_holding"}, {"gripper_holding", "tcp_at_resolved_target"}),
        (
            SkillName.RELEASE,
            {"object_inside_target_region", "gripper_holding"},
            {"gripper_released"},
        ),
        (SkillName.RETREAT, {"gripper_released"}, {"gripper_released", "tcp_at_resolved_target"}),
    ],
)
def test_full_skill_policy_requires_real_effects_and_preserves_original_attempt_limits(
    running, skill, pre, post
):
    data = compilation(running)
    step = (
        data["contract"]
        .steps[0]
        .model_copy(
            update={
                "skill": skill,
                "preconditions": [],
                "success_conditions": [],
                "timeout_ms": 17000,
                "retry_limit": 2,
            },
            deep=True,
        )
    )
    data["contract"] = data["contract"].model_copy(update={"steps": [step]}, deep=True)
    original = api().compile_worker_original_plan(**data)
    requirement = original.requirements["move"]
    assert {c.name for c in requirement.preconditions} == pre
    assert {c.name for c in requirement.postconditions} == (
        post | set(data["contract"].completion_criteria)
    )
    assert requirement.expected_duration_s >= 17
    assert (
        requirement.original_step.timeout_ms == 17000 and requirement.original_step.retry_limit == 2
    )
    assert all(
        c.target_id == data["contract"].task_target.object_id for c in requirement.preconditions
    )
    assert original.dependencies[0].completed is False


def test_unknown_original_semantics_reject_instead_of_removing_original_names(running):
    data = compilation(running)
    data["contract"].steps[0].preconditions.append("unregistered_custom_condition")
    with pytest.raises(ValueError):
        api().compile_worker_original_plan(**data)


@pytest.mark.parametrize("relative", [False, True])
def test_lexical_symlink_followed_by_parent_cannot_disappear_before_root_guard(
    tmp_path, monkeypatch, relative
):
    import hashlib
    from pathlib import Path

    real = tmp_path / "realroot"
    real.mkdir()
    source = real / "source.py"
    source.write_text("SOURCE = 'software-only'\n")
    alias = tmp_path / "alias"
    alias.symlink_to(real, target_is_directory=True)
    expected = {"source.py": hashlib.sha256(source.read_bytes()).hexdigest()}
    supplied = alias / ".." / "realroot"
    if relative:
        monkeypatch.chdir(tmp_path)
        supplied = Path("alias/../realroot")
    with pytest.raises(ValueError):
        api().pin_worker_source_inventory(supplied, expected, required_paths={"source.py"})


def test_regular_parent_navigation_remains_valid_without_a_lexical_alias(tmp_path):
    import hashlib

    real = tmp_path / "realroot"
    real.mkdir()
    source = real / "source.py"
    source.write_text("SOURCE = 'software-only'\n")
    ordinary = tmp_path / "ordinary"
    ordinary.mkdir()
    expected = {"source.py": hashlib.sha256(source.read_bytes()).hexdigest()}
    assert (
        dict(
            api().pin_worker_source_inventory(
                ordinary / ".." / "realroot", expected, required_paths={"source.py"}
            )
        )
        == expected
    )


class PermissiveSourceString(str):
    def __eq__(self, other):
        return True

    def __ne__(self, other):
        return False

    __hash__ = str.__hash__


@pytest.mark.parametrize("kind", ["digest", "filename", "required_path"])
def test_source_inventory_rejects_str_subclasses_before_comparison(tmp_path, kind):
    import hashlib

    (tmp_path / "source.py").write_text("VALUE=1\n")
    actual = hashlib.sha256((tmp_path / "source.py").read_bytes()).hexdigest()
    name = PermissiveSourceString("source.py") if kind == "filename" else "source.py"
    digest = PermissiveSourceString("f" * 64) if kind == "digest" else actual
    required = {PermissiveSourceString("source.py")} if kind == "required_path" else {"source.py"}
    with pytest.raises(ValueError, match="plain source"):
        api().pin_worker_source_inventory(tmp_path, {name: digest}, required_paths=required)


def test_original_compiler_rejects_subclass_source_registration(running):
    data = compilation(running)
    sources = dict(data["source_hashes"])
    key = next(iter(sources))
    sources[key] = PermissiveSourceString(sources[key])
    with pytest.raises(ValueError, match="plain source"):
        api().compile_worker_original_plan(**{**data, "source_hashes": sources})


@pytest.mark.parametrize(
    "skill,defaults",
    [
        (SkillName.MOVE_ABOVE, {"registered_object_pose_available", "gripper_open"}),
        (SkillName.APPROACH, {"registered_object_pose_available", "gripper_open"}),
        (SkillName.GRASP, {"registered_object_pose_available", "gripper_open"}),
        (SkillName.LIFT, {"gripper_holding"}),
        (SkillName.MOVE_TO_REGION, {"gripper_holding"}),
        (SkillName.PLACE, {"gripper_holding"}),
        (SkillName.RELEASE, {"object_inside_target_region", "gripper_holding"}),
        (SkillName.RETREAT, {"gripper_released"}),
    ],
)
@pytest.mark.parametrize("explicit", ["none", "pre", "post", "completion", "overlap"])
def test_v2_defaults_preserve_explicit_requirements(running, skill, defaults, explicit):
    data = compilation(running)
    contract = data["contract"]
    pre = ["target_visible", "target_reachable"] if explicit == "pre" else []
    if explicit == "overlap":
        pre = ["registered_region_model_available"]
    post = ["object_stable"] if explicit == "post" else []
    completion = ["placement_stable"] if explicit == "completion" else ["gripper_released"]
    step = contract.steps[0].model_copy(
        update={"skill": skill, "preconditions": pre, "success_conditions": post}, deep=True
    )
    data["contract"] = contract.model_copy(
        update={"steps": [step], "completion_criteria": completion}, deep=True
    )
    before = data["contract"].model_dump(mode="json")
    compiler = getattr(api(), "compile_worker_original_plan_v2", None)
    assert callable(compiler), "explicit v2 compiler missing"
    result = compiler(**data)
    requirement = result.requirements[step.step_id]
    actual_pre = {c.name: c for c in requirement.preconditions}
    actual_post = {c.name: c for c in requirement.postconditions}
    assert set(actual_pre) == defaults | {"registered_region_model_available"} | set(pre)
    assert set(post + completion) <= set(actual_post)
    assert result.contract.model_dump(mode="json") == before
    assert result.effective_deadline_at == data["verification_deadline_at"]
    for name in pre:
        assert actual_pre[name].tolerances["requirement_origin"] == "EXPLICIT_PRECONDITION"
    for name in post:
        assert actual_post[name].tolerances["requirement_origin"] == "EXPLICIT_SUCCESS"
    for name in completion:
        assert actual_post[name].tolerances["requirement_origin"] == "EXPLICIT_COMPLETION"
    for condition in (*requirement.preconditions, *requirement.postconditions):
        assert condition.tolerances["condition_registry_version"] == "registered-model-condition-v2"
    if explicit != "overlap":
        legacy = api().compile_worker_original_plan(**data)
        if skill in {SkillName.MOVE_ABOVE, SkillName.APPROACH, SkillName.GRASP}:
            assert {"target_visible", "target_reachable"} <= {
                c.name for c in legacy.requirements[step.step_id].preconditions
            }


@pytest.mark.parametrize(
    "name",
    ["target_visible", "registered_object_pose_available", "registered_region_model_available"],
)
def test_v2_condition_dispatch_preserves_legacy_unknown(name):
    from cloud_edge_robot_arm.edge.evidence import conditions

    snapshot = replace(values()["online"], visual_facts={})
    spec = conditions.ConditionSpec(
        name, "object", {"condition_registry_version": "registered-model-condition-v2"}
    )
    evaluate = getattr(conditions, "evaluate_registered_conditions_v2", None)
    assert callable(evaluate), "v2 typed condition dispatcher missing"
    verdict = evaluate(
        [spec], snapshot, grounding_inputs={"value": True}, now=snapshot.observation.captured_at
    )[0]
    assert verdict.status.value == "UNKNOWN"
    assert verdict.condition_name == name
    assert (
        conditions.evaluate_conditions([spec], snapshot, now=snapshot.observation.captured_at)[
            0
        ].status.value
        == "UNKNOWN"
    )


@pytest.mark.parametrize(
    "name", ["registered_object_pose_available", "registered_region_model_available"]
)
@pytest.mark.parametrize("position", ["preconditions", "postconditions"])
@pytest.mark.parametrize(
    "origin",
    [
        "DEFAULT_PRECONDITION",
        "EXPLICIT_PRECONDITION",
        "DEFAULT_POSTCONDITION",
        "EXPLICIT_SUCCESS",
        "EXPLICIT_COMPLETION",
    ],
)
def test_v2_canonical_requirement_constructor(name, position, origin):
    from cloud_edge_robot_arm.edge.evidence.conditions import ConditionSpec

    base = values()["original"].requirements["move"]
    condition = ConditionSpec(
        name,
        "object",
        {
            "condition_registry_version": "registered-model-condition-v2",
            "requirement_origin": origin,
        },
    )
    result = replace(base, **{position: (*getattr(base, position), condition)})
    admitted = getattr(result, position)[-1]
    assert admitted.name == name
    assert admitted.tolerances["requirement_origin"] == origin
    with pytest.raises(TypeError):
        admitted.tolerances["requirement_origin"] = "changed"


@pytest.mark.parametrize(
    "name", ["registered_object_pose_available", "registered_region_model_available"]
)
@pytest.mark.parametrize("position", ["preconditions", "postconditions"])
@pytest.mark.parametrize(
    "problem",
    [
        "missing_version",
        "old_version",
        "unknown_version",
        "version_bool",
        "version_subclass",
        "missing_origin",
        "unknown_origin",
        "origin_bool",
        "origin_subclass",
        "tolerance_list",
        "tolerance_none",
        "name_subclass",
        "unknown_name",
    ],
)
def test_v2_canonical_requirement_rejects_metadata(name, position, problem):
    from cloud_edge_robot_arm.edge.evidence.conditions import ConditionSpec

    base = values()["original"].requirements["move"]
    tolerances = {
        "condition_registry_version": "registered-model-condition-v2",
        "requirement_origin": "DEFAULT_PRECONDITION",
    }
    valid = ConditionSpec(name, "object", dict(tolerances))
    if problem == "missing_version":
        tolerances.pop("condition_registry_version")
    elif problem in {"old_version", "unknown_version", "version_bool", "version_subclass"}:
        tolerances["condition_registry_version"] = {
            "old_version": "registered-model-condition-v1",
            "unknown_version": "unknown",
            "version_bool": True,
            "version_subclass": PermissiveSourceString("spoof"),
        }[problem]
    elif problem == "missing_origin":
        tolerances.pop("requirement_origin")
    elif problem in {"unknown_origin", "origin_bool", "origin_subclass"}:
        tolerances["requirement_origin"] = {
            "unknown_origin": "CLAIMED_AUTHORITY",
            "origin_bool": True,
            "origin_subclass": PermissiveSourceString("spoof"),
        }[problem]
    elif problem == "tolerance_list":
        tolerances = []
    elif problem == "tolerance_none":
        tolerances = None
    elif problem == "name_subclass":
        name = PermissiveSourceString(name)
    elif problem == "unknown_name":
        name = "unregistered_model_claim"
    invalid = ConditionSpec(name, "object", tolerances)
    with pytest.raises(ValueError, match="canonical declared condition"):
        replace(base, **{position: (*getattr(base, position), valid, invalid)})


@pytest.mark.parametrize("kind", ["directory", "fifo", "missing", "file_alias", "parent_alias"])
def test_source_reader_requires_real_regular_file(tmp_path, kind):
    import hashlib
    import os

    directory = tmp_path / "real"
    directory.mkdir()
    source = directory / "file"
    name = "real/file"
    if kind == "directory":
        source.mkdir()
    elif kind == "fifo":
        if not hasattr(os, "mkfifo"):
            pytest.skip("FIFO unavailable")
        os.mkfifo(source)
    elif kind in {"file_alias", "parent_alias"}:
        source.write_bytes(b"ok")
        if kind == "file_alias":
            (directory / "alias").symlink_to(source)
            name = "real/alias"
        else:
            (tmp_path / "alias").symlink_to(directory, target_is_directory=True)
            name = "alias/file"
    expected = {name: hashlib.sha256(b"ok").hexdigest()}
    with pytest.raises(ValueError):
        api().pin_worker_source_inventory(tmp_path, expected, required_paths={name})


def test_worker_lease_snapshot_matches_original_and_nested_reads(running, monkeypatch):
    repo, _, _, _ = running
    now = datetime.now(UTC)
    with monkeypatch.context() as original:
        original.setattr(SQLiteSimulationJobRepository, "_visual_worker_lease_read",
                         SQLiteSimulationJobRepository.publication_guard)
        expected = read(running, now=now)
    assert read(running, now=now) == expected
    with repo._teacher_checkpoint_read(repo._teacher_checkpoint_database()):
        assert read(running, now=now) == expected
    initialize = repo._initialize
    inside_writer = []

    def observe_writer():
        if not inside_writer and getattr(repo._transactions, "connection", None) is not None:
            inside_writer.append(True)
            assert read(running, now=now) == expected
        initialize()

    monkeypatch.setattr(repo, "_initialize", observe_writer)
    repo.heartbeat_lease(running[2].lease_id, lease_ttl_seconds=60)
    assert inside_writer == [True]


def test_next_lease_snapshot_observes_external_cancel_then_missing_database(running):
    repo, job, _, _ = running
    read(running)
    peer = SQLiteSimulationJobRepository(repo.database_path)
    peer.request_cancel(job.job_id)
    with pytest.raises(ValueError, match="job identity/status/lease"):
        read(running)
    repo.database_path.unlink()
    with pytest.raises(ValueError, match="worker job source missing"):
        read(running)
    assert repo.database_path.is_file()


@pytest.mark.parametrize("damage", ["index", "table", "migration", "journal"])
def test_ordinary_lease_read_repairs_initialized_schema(running, damage, monkeypatch):
    import sqlite3
    from unittest.mock import Mock
    from cloud_edge_robot_arm.simulation_runtime.sqlite_repository import SCHEMA_VERSION, _WORKER_LEASE_SCHEMA

    repo, _, _, _ = running
    now = datetime.now(UTC)
    original = read(running, now=now)
    initialize = Mock(wraps=repo._initialize)
    monkeypatch.setattr(repo, "_initialize", initialize)
    with sqlite3.connect(repo.database_path) as peer:
        current = {tuple(row) for row in peer.execute("SELECT type,name FROM sqlite_schema")
                   if not row[1].startswith("sqlite_")}
        assert current == _WORKER_LEASE_SCHEMA
        if damage == "index":
            peer.execute("DROP INDEX idx_sim_jobs_status_backend")
        elif damage == "table":
            peer.execute("DROP TABLE simulation_metrics")
        elif damage == "migration":
            peer.execute("DELETE FROM schema_migrations WHERE version=?", (SCHEMA_VERSION,))
        else:
            assert peer.execute("PRAGMA journal_mode=delete").fetchone()[0] == "delete"
    assert read(running, now=now) == original
    assert initialize.call_count == 1
    assert read(running, now=now) == original
    assert initialize.call_count == 1


def test_worker_inventory_reads_changed_bytes_even_with_same_metadata(tmp_path):
    import hashlib
    import os

    source = tmp_path / "checked.py"
    source.write_bytes(b"old")
    pinned = {"checked.py": hashlib.sha256(b"old").hexdigest()}
    def verify(expected):
        return dict(api().pin_worker_source_inventory(tmp_path, expected, required_paths=pinned.keys()))
    assert verify(pinned) == pinned
    saved = source.stat()
    source.write_bytes(b"new")
    os.utime(source, ns=(saved.st_atime_ns, saved.st_mtime_ns))
    with pytest.raises(ValueError):
        verify(pinned)
    other = {"checked.py": hashlib.sha256(b"new").hexdigest()}
    assert verify(other) == other
    source.write_bytes(b"old")
    with pytest.raises(ValueError):
        verify(other)
    assert verify(pinned) == pinned


def test_worker_source_layout_and_bytes_do_not_cross_authorize_roots(tmp_path):
    import hashlib
    from concurrent.futures import ThreadPoolExecutor

    roots = [tmp_path / name for name in ("left", "right")]
    inventories = []
    for root in roots:
        root.mkdir()
        (root / "worker.py").write_bytes(root.name.encode())
        inventories.append({"worker.py": hashlib.sha256(root.name.encode()).hexdigest()})
    def check(i):
        expected = inventories[i]
        for _ in range(12):
            assert dict(api().pin_worker_source_inventory(
                roots[i], expected, required_paths=expected.keys())) == expected
            with pytest.raises(ValueError):
                api().pin_worker_source_inventory(roots[1-i], expected, required_paths=expected.keys())
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(check, range(2)))


def test_descriptor_walk_rejects_replaced_root_during_file_read(tmp_path, monkeypatch):
    import hashlib
    import os

    if not (os.open in os.supports_dir_fd and os.stat in os.supports_dir_fd
            and os.stat in os.supports_follow_symlinks and hasattr(os, "O_NOFOLLOW")
            and hasattr(os, "O_DIRECTORY") and hasattr(os, "O_NONBLOCK")):
        pytest.skip("descriptor-relative walk unavailable")
    root = tmp_path / "root"
    root.mkdir()
    (root / "worker.py").write_bytes(b"registered")
    inventory = {"worker.py": hashlib.sha256(b"registered").hexdigest()}
    open_file = os.fdopen

    def replace_root(fd, *args, **kwargs):
        root.rename(tmp_path / "original")
        root.mkdir()
        (root / "worker.py").write_bytes(b"replacement")
        return open_file(fd, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(os, "fdopen", replace_root)
        with pytest.raises(ValueError, match="source directory changed"):
            api().pin_worker_source_inventory(root, inventory, required_paths=inventory.keys())
    with pytest.raises(ValueError, match="current source bytes differ"):
        api().pin_worker_source_inventory(root, inventory, required_paths=inventory.keys())
