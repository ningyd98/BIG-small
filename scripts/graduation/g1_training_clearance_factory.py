"""Bind original clearance to an already-owned native training job."""
import ast
import hashlib
import json
from contextlib import contextmanager
from pathlib import Path

from scripts.graduation import dynamic_vision, g1_complete_worker, g1_dual_trials, guarded_clock
from scripts.graduation.g1_complete_cv_clearance import LocalClearance
from scripts.graduation.g1_complete_cv_optical_identity import bind_allocation
from scripts.graduation.g1_training_live_session import attach_optical_episode, require
from scripts.graduation.perception_io import pinned, sha


def clearance_sources(tree, allocation_bytes, allocation_sha):
    """Pure byte-level preparation before any device construction or initialization."""
    tree = Path(tree).resolve()
    require(hashlib.sha256(allocation_bytes).hexdigest() == allocation_sha, "optical allocation bytes differ")
    doc = json.loads(allocation_bytes)
    generation = sha(tree / "runtime-build.json")
    require(generation == tree.parent.name, "actual optical build identity differs")
    lock = pinned(tree / "runtime-build.json", generation)
    geometry = doc["geometry"]
    asset = tree / geometry["asset_path"]
    calibration = tree / doc["calibration_directory"]
    require(asset.resolve().is_relative_to(tree) and calibration.resolve().is_relative_to(tree)
            and sha(asset) == doc["case"]["asset_sha256"] == doc["asset_sha256"]
            and sha(calibration / "manifest.json") == doc["calibration_sha256"],
            "optical asset or calibration differs")
    catalog = json.loads((calibration / "manifest.json").read_bytes())
    require(catalog["asset_sha256"] == doc["asset_sha256"] and catalog["primary_camera"] == geometry["camera"],
            "registered optical camera differs")
    relative = "scripts/graduation/dynamic_vision.py"
    program = tree / relative
    require(sha(program) == lock["runtime_files_sha256"][relative], "optical source differs")
    constructors = [node for fn in ast.walk(ast.parse(program.read_bytes()))
                    if isinstance(fn, ast.FunctionDef) and fn.name in ("execute", "optical_action_session")
                    for node in ast.walk(fn) if isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Name) and node.func.id == "OpenCVServoFeedback"]
    families = [ast.unparse(arg.value) for call in constructors for arg in call.keywords if arg.arg=="marker_family_id"]
    require(families == ["self.registration.marker_family_id"], "mounted marker family source differs")
    require(generation == doc["runtime_build_sha256"], "issued optical allocation does not bind actual runtime generation")
    return generation, asset, calibration


@contextmanager
def borrow_clearance(app, prepared, live, observation, shield, measured):
    """Adopt current signed resources. Only the original clearance owns its private renderer."""
    from scripts.graduation import g1_training_live_session as route
    from scripts.graduation.g1_training_verified_owner import verify_owner_runtime
    from cloud_edge_robot_arm.vision.native_calibration import NativeGeometryRegistration

    handoff = prepared.handoff
    tree = handoff.runtime_root.resolve()
    doc = json.loads(handoff.allocation_bytes)
    checksum = sha(handoff.allocation_path)
    generation, asset, calibration = clearance_sources(tree, handoff.allocation_bytes, checksum)
    verify_owner_runtime(prepared)
    require(route.collection._live(app) is live and type(live.backend) is g1_dual_trials.RegisteredAssemblyBackend
            and live.backend.directory.resolve() == live.output.resolve() and live.backend.view=="nominal"
            and not live.backend._config.domain_randomization and Path(live.backend._config.model_path).resolve()==asset
            and Path(dynamic_vision.__file__).resolve()==tree/"scripts/graduation/dynamic_vision.py"
            and Path(g1_complete_worker.__file__).resolve()==tree/"scripts/graduation/g1_complete_worker.py",
            "clearance factory owner or mounted source differs")
    recorder = live.recorder
    receipt = getattr(recorder, "_training_clean_reset", None)
    require(receipt == (live.backend._episode_id, live.backend._scenario.scenario_id, doc["asset_sha256"])
            and doc["case"]["scene_id"] == receipt[1], "original clean RESET or scene differs")
    scene, episode_id = g1_complete_worker.native_reset_ids(
        json.loads((live.backend.directory/"reset-observed.json").read_bytes()), receipt[1], receipt[0])
    frame, _, start = recorder.current_training_exposure()
    require(frame is observation and frame.episode_id == episode_id and frame.scene_id == scene
            and live.tracker._reference is frame, "registration handoff or current original tracker differs")
    ident = bind_allocation(handoff.allocation_bytes, allocation_sha256=checksum, generation_sha256=generation,
                            calibration_sha256=sha(calibration/"manifest.json"),asset_sha256=sha(asset),
                            reset_scene_id=scene,reset_episode_id=episode_id)
    with prepared.borrow_owner(app,issuer_template=tree/"training/issuance/intent-template.json",
                               placement_registration=tree/"training/issuance/placement.json") as owner:
        e = object.__new__(g1_complete_worker.ClearanceEpisode)
        e.raw, e.alloc, e.alloc_sha, e.case = live.output, doc, checksum, doc["case"]
        e.geometry, e.owner, e.original, e.registered = doc["geometry"], owner, live.original, live.registered_tracker
        e.backend, e.robot, e.shield = live.backend, live.robot, shield
        e.executor = guarded_clock.RecordedExecutor(e, live.executor)
        e.registration = NativeGeometryRegistration(e.geometry)
        require(e.registration.marker_family_id == ident.marker_family, "borrowed registration marker differs")
        e.color, e.evidence = live.tracker, live.grounding_evidence
        e.roles, e.context_rows, e.audit, e.events, e.payload_samples = [], [], [], [], []
        e.report = dict(actions=[dict(skill=s.skill.value,status="NOT_RUN") for s in live.original.contract.steps],
                        frame_roles=e.roles,action_clock_contexts=e.context_rows,grounding_contracts=[])
        e.frames=[(live.backend.total_physics_steps,"bootstrap",frame)]
        e.current=(live.backend.total_physics_steps,frame)
        e.measurements,e.asset_path,e.calibration,e.calibration_hash=measured,asset,calibration,ident.calibration_sha256
        e.clock_starts={frame.frame_id:start}
        e.last_handoff=None
        e.phase="GROUNDING"
        e.action=e.pending_binding=e.action_clock=e.pending_dispatch=e.feedback_started=None
        e.last_gripper_command=e.entry_command=None
        e.observed_command_count=0
        e.preflight=e.approach_diagnostic=False
        e.certificate=LocalClearance(e.geometry, asset, calibration, calibration_sha256=ident.calibration_sha256,
                                     isolated_scene=True,optical_identity=ident)
        certificate = e.certificate
        e._borrowed_certificate = (certificate, ident)
        try:
            with attach_optical_episode(app,prepared,e):
                evidence = {**e.evidence, "grounded_destination":
                            frame.world_point(e.evidence["original_pixel_destination"]).model_dump()}
                preview = dynamic_vision.resolved_step(e.original.contract.steps[0], e.robot, evidence)
                e.check_current(frame, "MOVE_ABOVE", preview.parameters["target_pose"], "STATIC_SELECTION")
                yield e
        finally:
            try:
                recorder._write_original("training-optical-actions.json", dict(actions=e.report,events=e.events,audit=e.audit))
            finally:
                certificate.close()


def check_certificate(episode, frame):
    certificate, identity = episode._borrowed_certificate
    require(episode.certificate is certificate and certificate.optical_identity is identity
            and identity.scene_id == frame.scene_id and identity.episode_id == frame.episode_id
            and identity.allocation_sha256 == episode.alloc_sha
            and identity.calibration_sha256 == episode.calibration_hash,
            "borrowed certificate, exposure or optical identity differs")


def adopt_registered_handoff(episode, live, observation):
    frame, _, started = live.recorder.current_training_exposure()
    check_certificate(episode, frame)
    step, previous = episode.current
    require(frame is observation and previous.frame_id != frame.frame_id
            and previous.episode_id == frame.episode_id and previous.sim_time_s == frame.sim_time_s
            and live.tracker._reference is frame and live.registered_tracker is not None
            and step == live.backend.total_physics_steps and episode.last_handoff is None
            and episode.certificate is not None and episode.events
            and episode.events[-1]["phase"] == "STATIC_SELECTION" and episode.events[-1]["status"] == "CLEAR"
            and episode.events[-1]["frame_id"] == previous.frame_id, "missing original optical selection or fresh handoff")
    episode.current = (step, frame)
    episode.last_handoff = frame
    episode.clock_starts[frame.frame_id] = started
    episode.frames.append((step, "registration-handoff", frame))
    episode.color, episode.evidence, episode.registered = live.tracker, live.grounding_evidence, live.registered_tracker


def finish_move_above(episode, live, contract, step, binding, receipt):
    """Only a successful physical controller return and both original POST gates can advance."""
    from cloud_edge_robot_arm.research.training_measurement_contract import MeasurementReturn
    recorder = live.recorder
    frame, _, started_ns = recorder.current_training_exposure()
    check_certificate(episode, frame)
    tick = live.backend.total_physics_steps
    clock = episode.action_clock
    require(type(receipt) is MeasurementReturn and receipt.skill == step.skill.value == "MOVE_ABOVE"
            and live.next_index == 0 and not live.completed
            and live.registered_execution["receipt"] is receipt
            and recorder.current_capture()[0] == receipt.terminal_acquisition_id
            and episode.certificate is not None and clock is not None and clock.dispatched
            and clock.returned == receipt.controller_return_step == receipt.terminal_step == tick
            and clock.episode == frame.episode_id and clock.binding == binding.digest()
            and episode.action.get("return_evidence",{}).get("success") is True,
            "original MOVE_ABOVE return, POST or certificate differs")
    episode.current = (tick, frame)
    episode.clock_starts[frame.frame_id] = started_ns
    episode.phase = "POST"
    episode.record_role("MOVE_ABOVE/POST", frame, True)
    episode.admission(frame, "POST", contract, step, binding, episode.measurement_started, None)
    episode.action.update(status="PASS",end_step=tick,controller_return_step=tick,
                          controller_result={"success":True})
    episode.pending_dispatch = episode.pending_binding = episode.action_clock = None
