"""Read-only source checks. A positive diagnostic does not issue an original or an action."""
import json
from pathlib import Path

from cloud_edge_robot_arm.research import native_collection_application as collection
from cloud_edge_robot_arm.research.native_full_horizon_recorder import NativeFullHorizonRecorder
from cloud_edge_robot_arm.research.raw_episode_v3 import _camera_hash
from cloud_edge_robot_arm.research.sol_molmo_components import check_component_lease
from scripts.graduation.g1_training_borrowed_owner import _verify_resources


def verify_camera_encoders(frame, observation, physics):
    """Check the same arm/finger state equality used by the native raw-episode reader."""
    camera = frame["camera_state_payload"]
    digest = _camera_hash(camera)
    if (len(frame["pass_state_hashes"]) < 2 or set(frame["pass_state_hashes"]) != {digest}
            or camera["sim_time_s"] != observation.sim_time_s
            or camera["sim_time_s"] != physics.sim_time_s
            or list(camera["qpos"][:9]) != [*physics.joint_positions_rad, *physics.finger_positions_m]
            or list(camera["qvel"][:9]) != [*physics.joint_velocities_rad_s, *physics.finger_velocities_m_s]
            or observation.episode_id != physics.episode_id
            or frame["observation_payload"]["checksum_sha256"] != observation.checksum_sha256
            or frame["observation_payload"]["observation_id"] != observation.observation_id):
        raise ValueError("RGB-D exposure and arm/finger encoders differ")
    return digest


def verify_native_source(prepared, app):
    live = collection._live(app)
    collection.NativeCollectionApplication.check_active(app)
    if not Path(collection.__file__).resolve().is_relative_to(prepared.handoff.runtime_root):
        raise ValueError("collection application from another runtime")
    protocol = json.loads(prepared.protocol_bytes)
    allocation = json.loads(prepared.handoff.allocation_bytes)
    fixed = protocol["fixed"]
    job = live.repository.get_job(live.job_id)
    prepared.verify_job(job)
    lease = check_component_lease(live.worker, job, live.worker_origin[1], expected_attempt=1)
    _verify_resources(live, allocation["case"], protocol["allocation_sha256"], lease, job,
                      allocation["geometry"])
    scenario = live.backend._scenario
    pose = scenario.object_pose
    if ([pose.x, pose.y, pose.z] != fixed["reset_fixture_center_m"]
            or scenario.object_yaw_rad != fixed["yaw_rad"]
            or scenario.object_mass_kg != fixed["physical_object_mass_kg"]
            or live.original is not None):
        raise ValueError("fixed training placement or compiler phase differs")
    recorder = live.recorder
    if (type(recorder) is not NativeFullHorizonRecorder or recorder.application is not app
            or recorder.backend is not live.backend or recorder.owner is not live.owner
            or recorder.executor is not live.executor or recorder.capture_session is not live.capture
            or recorder._reset_count != 1 or recorder.failures or recorder._audit_failures
            or recorder._reset_result["physics_state"]["episode_id"] != live.backend._episode_id):
        raise ValueError("bootstrap recorder or RESET owner differs")
    observation = recorder.last_captured_frame.observation
    feedback = recorder.captured_feedback()
    acquisition = recorder.acquisition_source()
    frame, = (row for row in recorder._frames if row["acquisition_id"] == acquisition["acquisition_id"])
    physics = live.backend.current_physics_observation()
    if (observation.scene_id != fixed["scene_id"] or observation.episode_id != live.backend._episode_id
            or feedback["physics_step"] != physics.physics_step):
        raise ValueError("registered scene, RESET episode or feedback clock differs")
    encoder_digest = verify_camera_encoders(frame, observation, physics)
    if (recorder.current_capture()[0] != acquisition["acquisition_id"]
            or live.backend.total_physics_steps != physics.physics_step):
        raise ValueError("compiler acquisition advanced during source check")
    # Check the exact fields selected by the native signing caller, before accepting its source.
    from cloud_edge_robot_arm.research.training_contract_digests import bind_commitments
    commitments = bind_commitments(prepared.job_protocol_bytes, job.manifest_id,
                                   prepared.handoff.allocation_bytes, app.protocol)
    if (live.startup_resources is None or live.startup_resources.training_protocol != protocol
            or live.startup_resources.task_id != fixed["task_id"] or live.startup_resources.plan_id != fixed["plan_id"]
            or live.startup_resources.commitments != commitments):
        raise ValueError("native compiler task, plan, role or proposal differs from fixed protocol")
    from datetime import timedelta
    from cloud_edge_robot_arm.research.native_calibration_collection import action_horizons
    from cloud_edge_robot_arm.research.native_collection_task_parameters import collection_task_parameters_v2
    from cloud_edge_robot_arm.contracts import TaskContract

    expires = live.issued_at + timedelta(seconds=app.policy["task_timeout_s"])
    native = TaskContract(task_id=live.startup_resources.task_id, timestamp=live.issued_at, issued_at=live.issued_at,
        valid_until=expires, **collection_task_parameters_v2(action_horizons(use_v2=True),
            use_physics_timeout=app.protocol.get("timeout_basis") == "physics_steps"))
    if prepared.measurement_sha256 is not None:
        from cloud_edge_robot_arm.research.training_measurement_contract import compile_measurement
        if app.policy.get("training_measurement_sha256") != prepared.measurement_sha256:
            raise ValueError("foreign training measurement signing source")
        native = compile_measurement(native, prepared.protocol_bytes, prepared.measurement_sha256)
    if native != prepared.compile_task(live.issued_at, expires):
        raise ValueError("fixed task contract differs")
    return dict(acquisition=acquisition, camera_state_sha256=encoder_digest, job_id=job.job_id,
                attempt=lease.attempt, scope="SOURCE_CHECK_ONLY")
