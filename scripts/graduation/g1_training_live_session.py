"""Management-side adapter for a future already-authorized, already-guarded training action.

Load in the verified training interpreter. This module cannot create owners, install a
standalone guard, obtain a camera frame, reserve an attempt or issue a motion command.
"""
import hashlib
import inspect
import json
import threading
from contextlib import contextmanager
from pathlib import Path
from types import CodeType, MethodType

from cloud_edge_robot_arm.research import native_collection_application as collection
from cloud_edge_robot_arm.simulation.mujoco.visual_servo import VisualServoSession
from scripts.graduation import dynamic_vision, g1_complete_worker


def require(value, message):
    if not value:
        raise ValueError(message)


def _installed_guard(backend, app):
    callback=backend._execution_guard
    require(isinstance(callback,MethodType) and callback.__self__ is app and
            callback.__func__ is collection.NativeCollectionApplication._guard,
            "original owner-bound guard required")
    require(backend._execution_guard_thread==threading.get_ident() and
            backend._execution_guard_used and not backend._guard_context_ended and
            backend._guard_brake_state=="READY" and backend._guard_termination_scope is not None,
            "active synchronous guard and original stop scope required")


def _owner(handoff, app, episode):
    live=collection._live(app)
    tree=handoff.runtime_root.resolve()
    require(Path(collection.__file__).resolve()==tree/"src/cloud_edge_robot_arm/research/native_collection_application.py"
            and Path(g1_complete_worker.__file__).resolve()==tree/"scripts/graduation/g1_complete_worker.py",
            "runtime imports differ from verified worker handoff")
    require(type(episode) is g1_complete_worker.ClearanceEpisode and
            live.backend is episode.backend and live.robot is episode.robot and
            live.worker is episode.owner.worker and live.repository is episode.owner.repo,
            "native and optical owners must share the live worker, repository and robot")
    checksum=hashlib.sha256(handoff.allocation_bytes).hexdigest()
    allocation=json.loads(handoff.allocation_bytes)
    require(episode.alloc_sha==checksum and episode.alloc==allocation and
            live.job_id==episode.owner.job.job_id and live.job_id is not None and
            live.recorder is not None and live.worker_origin is not None,"wrong live job or allocation")
    collection.NativeCollectionApplication.check_active(app)
    job=live.repository.get_job(live.job_id)
    case=allocation["case"]
    require(job.run_id==case["run_id"] and job.seed==case["visual_seed"] and
            job.reproducibility_hash==checksum and live.backend._scenario.scenario_id==case["scene_id"]
            and live.backend._episode_id and live.progress.get("guard_entered") and
            not live.progress.get("guard_exited") and not live.progress.get("guard_stop_pending"),
            "active job, backend or guard lifetime differs")
    _installed_guard(live.backend,app)
    return live


def _event(row,phase,step,stamp):
    require(row.get("skill")=="APPROACH" and row.get("phase")==phase and row.get("status")=="CLEAR"
            and row.get("reason") is None and row.get("physics_step")==step and row.get("sim_time_s")==stamp,
            "missing contemporaneous APPROACH clearance")
    robot=row["robot"]
    require(robot["frame_id"]==row["frame_id"] and robot["checksum_sha256"]==row["checksum_sha256"]
            and robot["physics_step"]==step and robot["sim_time_s"]==stamp,"encoder and frame clocks differ")
    return dict(frame_id=row["frame_id"],checksum_sha256=row["checksum_sha256"],physics_step=step,sim_time_s=stamp)


@contextmanager
def attach_optical_episode(app, prepared, episode):
    """Borrow an existing original optical owner; lifetime is exactly this worker context."""
    from scripts.graduation.g1_training_verified_owner import _RegisteredOwner
    live = _owner(prepared.handoff, app, episode)
    prepared.verify_job(live.repository.get_job(live.job_id))
    require(type(episode.owner) is _RegisteredOwner and episode.owner._prepared is prepared
            and episode.owner._borrowed._app is app and episode.original is live.original
            and episode.executor.executor is live.executor and prepared.measurement_sha256
            and getattr(live.recorder, "_optical_episode", None) is None, "foreign or nested optical episode")
    live.recorder._optical_episode = episode
    try:
        yield
    finally:
        live.recorder._optical_episode = None


def invoke_optical_measurement(recorder, contract, step, attempt, binding):
    """Called after the native recorder consumes its single PRE token, before the sole executor."""
    import time
    episode = getattr(recorder, "_optical_episode", None)
    require(type(episode) is g1_complete_worker.ClearanceEpisode, "original optical owner not attached")
    app, prepared = recorder.executor._robot._training_approach_context
    live = _owner(prepared.handoff, app, episode)
    execution = live.registered_execution
    require(live.recorder is recorder and recorder._action_stack and attempt == 1
            and live.registered_dispatch is None and live.next_index == execution["index"]
            and (live.next_index, step.skill.value) in ((0,"MOVE_ABOVE"),(1,"APPROACH"))
            and episode.original is live.original and episode.executor.executor is recorder.executor
            and contract.metadata.get("measurement_sha256") == prepared.measurement_sha256
            and execution["binding_sha256"] == binding.digest()
            and execution["pre_capture"] == recorder.current_capture()
            and execution["dispatch_step"] == live.backend.total_physics_steps,
            "measurement optical dispatch provenance differs")
    sample = recorder.current_training_exposure()
    require(episode.stage_source() is sample[0] and episode.action_clock is None
            and getattr(recorder, "_optical_dispatch_pre", None) is None, "optical PRE handoff differs")
    action = episode.report["actions"][live.next_index]
    require(action["skill"] == step.skill.value and not action.get("dispatched"),
            "optical action already dispatched")
    episode.action = action
    action.update(status="ENTERED", entered_step=execution["dispatch_step"], dispatched=False)
    recorder._optical_dispatch_pre = (execution, sample)
    try:
        episode.measurement_started = time.monotonic() - (time.perf_counter_ns() - sample[2]) / 1e9
        with episode.optical_action_session(live.next_index, current=sample[0], contract=contract, step=step,
                                            binding=binding, started=episode.measurement_started):
            return episode.executor.record_attempt(contract=contract, step=step, attempt=attempt,
                                                    invoke=recorder.executor.execute_attempt)
    finally:
        recorder._optical_dispatch_pre = None


def _dispatch_pre(live):
    retained = getattr(live.recorder, "_optical_dispatch_pre", None)
    if retained is None:
        return live.recorder.current_training_exposure()
    require(retained[0] is live.registered_execution and live.recorder._action_stack
            and live.backend.total_physics_steps == retained[0]["dispatch_step"],
            "optical PRE escaped its original dispatch")
    return retained[1]


def retained_worker_pre(episode, retained):
    """Use the already-retained handoff only if the native recorder still owns its pixels."""
    app, prepared = episode.robot._training_approach_context
    live = _owner(prepared.handoff, app, episode)
    prepared.verify_job(live.repository.get_job(live.job_id))
    lease = episode.owner.current()
    require(episode.owner._prepared is prepared and episode.original is live.original
            and (lease.job_id, lease.lease_id, lease.worker_id, lease.attempt) ==
            (live.job_id, live.repository.get_job(live.job_id).lease_id, live.worker.worker_id, 1),
            "PRE borrowed owner or lease differs")
    frame, _, _ = _dispatch_pre(live)
    require(frame is retained, "retained optical PRE is not the native recorder exposure")
    return frame


def capture_worker_reference(episode):
    app, prepared = episode.robot._training_approach_context
    live = _owner(prepared.handoff, app, episode)
    pre, _, _ = _dispatch_pre(live)
    clock = episode.action_clock
    require(getattr(live.recorder, "_optical_episode", None) is episode
            and live.recorder._optical_dispatch_pre is not None
            and clock is not None and not clock.dispatched and episode.phase == "SERVO_REFERENCE"
            and episode.pending_dispatch is not None and episode.pending_dispatch[0] is pre
            and live.registered_execution["binding_sha256"] == episode.pending_binding,
            "servo reference requires admitted PRE in the same recorder span")
    episode.active()
    ref = live.recorder.capture()
    require(ref is live.recorder.current_training_exposure()[0] and ref.frame_id != pre.frame_id
            and ref.episode_id == pre.episode_id and ref.sim_time_s == pre.sim_time_s,
            "servo reference must be fresh at the same original PRE step")
    return ref


def capture_worker_feedback(episode):
    """One scheduled FEEDBACK acquisition on the collection recorder in the original span."""
    app, prepared = episode.robot._training_approach_context
    live = _owner(prepared.handoff, app, episode)
    job = live.repository.get_job(live.job_id)
    prepared.verify_job(job)
    lease = episode.owner.current()
    require((lease.job_id, lease.lease_id, lease.worker_id, lease.attempt) ==
            (job.job_id, job.lease_id, live.worker.worker_id, 1), "feedback lease differs")
    execution = live.registered_execution
    clock = episode.action_clock
    require(episode.owner._prepared is prepared and live.original is episode.original
            and episode.executor.executor is live.executor and live.recorder._action_stack
            and clock.dispatched and clock.returned is None and episode.phase == "CONTROLLER"
            and live.original.contract.metadata.get("measurement_sha256") == prepared.measurement_sha256
            and execution["index"] in (0,1) and execution["binding_sha256"] == episode.pending_binding
            and execution["dispatch_step"] == clock.origin, "feedback is outside measured action")
    frame = live.recorder.capture()
    current, _, _ = live.recorder.current_training_exposure()
    require(current is frame, "feedback recorder produced a different observation")
    return frame


def _same_exposure(frame, robot, row):
    """Match the gate's input to original pixels, clock and camera/arm kinematics."""
    require((frame.frame_id, frame.checksum_sha256, frame.sim_time_s) ==
            (row["frame_id"], row["checksum_sha256"], row["sim_time_s"]),
            "optical frame or exposure clock differs")
    keys = ("frame_id", "checksum_sha256", "physics_step", "sim_time_s",
            "joint_positions_rad", "joint_velocities_rad_s", "tcp_position_m",
            "tcp_quaternion_wxyz", "finger_positions_m", "finger_velocities_m_s",
            "camera_joint_positions_rad", "camera_finger_positions_m", "camera_encoder_sim_time_s")
    require(all(k in robot and k in row["robot"] and robot[k] == row["robot"][k] for k in keys)
            and robot["physics_step"] == row["physics_step"]
            and robot["camera_encoder_sim_time_s"] == frame.sim_time_s,
            "optical gate saw different exposure encoders")


def _require_recorder_sample(live, episode, row, original_frame=None):
    import time
    frame, robot, started = (_dispatch_pre(live) if original_frame is not None else live.recorder.current_training_exposure())
    require(original_frame is None or original_frame is frame, "PRE must borrow original pixel object")
    require(frame.episode_id == episode.backend._episode_id and frame.scene_id == episode.backend._scenario.scenario_id,
            "optical recorder scene or episode differs")
    require(0 <= time.perf_counter_ns() - started < 100_000_000,
            "training capture through clearance exceeded 100 ms")
    _same_exposure(frame, robot, row)


class _Feedback:
    def __init__(self,episode,app,live,original,clock,pre,refresh):
        self.refresh=refresh
        self.episode,self.app,self.live=episode,app,live
        self.original,self.clock,self.pre=original,clock,pre
        self.count=0
        self.latest=None
        self.seen={pre["frame_id"]}
        self.open=True

    def check(self):
        b=self.live.backend
        require(self.open and self.episode.action_clock is self.clock and self.clock.returned is None
                and self.clock.episode==b._episode_id and self.episode.phase=="CONTROLLER",
                "optical action session closed or changed")
        require(self.refresh() is self.live,"live worker changed during feedback")
        _installed_guard(b,self.app)
        return b

    def sample(self,target):
        meter = getattr(self.live.backend, "_training_slot_meter", None)
        try:
            return self._sample(target)
        except BaseException:
            if meter is not None:
                meter.stop("original training feedback rejected")
            raise

    def _sample(self,target):
        b=self.check()
        step,stamp=b.total_physics_steps,b.get_sim_time()
        require(step==self.clock.origin+self.count*8,"wrong training feedback grid")
        first=len(self.episode.events)
        self.latest=None
        result=self.original(target)
        self.check()
        require(b.total_physics_steps==step and b.get_sim_time()==stamp,"clock advanced during feedback")
        rows=[e for e in self.episode.events[first:] if e.get("phase")=="FEEDBACK" and e.get("skill")=="APPROACH"
              and "gate_ms" in e]
        require(len(rows)==1,"expected one original local clearance receipt")
        receipt=_event(rows[0],"FEEDBACK",step,stamp)
        context = getattr(self.live.robot, "_training_approach_context", None)
        if context and getattr(context[1], "measurement_sha256", None):
            _require_recorder_sample(self.live, self.episode, rows[0])
        require(receipt["frame_id"] not in self.seen and self.clock.last_feedback==step,
                "replayed frame or missing original Shield clock")
        meter = getattr(b, "_training_slot_meter", None)
        if meter is not None:
            from math import dist
            tcp = b.get_tcp_pose()
            position = result.position
            distance = dist((tcp.x, tcp.y, tcp.z), (position.x, position.y, position.z))
            meter.feedback(step, distance)
        self.seen.add(receipt["frame_id"])
        self.latest=dict(receipt,episode_id=b._episode_id)
        self.count+=1
        return result

    def exposure(self):
        b=self.check()
        require(self.latest is not None and self.latest["physics_step"]==b.total_physics_steps and
                self.latest["sim_time_s"]==b.get_sim_time(),"no accepted current optical receipt")
        return dict(self.latest)


@contextmanager
def bind_approach(handoff, app, episode):
    """Borrow the original PRE-admitted servo session only inside RecordedExecutor dispatch."""
    live=_owner(handoff,app,episode)
    require(handoff.allocation_path.read_bytes()==handoff.allocation_bytes,
            "worker preflight allocation changed")
    original=getattr(episode.robot._visual_servo_session,"sample",None)
    require(inspect.isfunction(original) and
            type(inspect.getclosurevars(original).nonlocals.get("provider")) is dynamic_vision.OpenCVServoFeedback,
            "original OpenCV feedback provider required")
    with _borrow(episode,app,live,lambda: _owner(handoff,app,episode)) as binding:
        yield binding


@contextmanager
def _borrow(episode, app, live, refresh):
    session=episode.robot._visual_servo_session
    require(type(session) is VisualServoSession and not session.started and
            session.vertical_clearance is None,"fresh installed native optical session required")
    original=session.sample
    codes=[c for c in dynamic_vision.Episode.optical_action_session.__wrapped__.__code__.co_consts
           if isinstance(c,CodeType) and c.co_name=="sample"]
    require(len(codes)==1 and getattr(original,"__code__",None) is codes[0],
            "original RGB-D feedback closure required")
    captured=inspect.getclosurevars(original).nonlocals
    require(captured["self"] is episode and captured["name"]=="APPROACH" and
            captured["step"].skill.value=="APPROACH" and captured["contract"].task_id==episode.case["task_id"],
            "feedback closure belongs to another action")
    clock=episode.action_clock
    b=live.backend
    require(clock is not None and clock.dispatched and clock.returned is None and clock.episode==b._episode_id
            and clock.origin==b.total_physics_steps,"original PRE and executor dispatch clock required")
    rows=[r for r in episode.events if r.get("phase")=="PRE" and r.get("frame_id")==clock.source_id
          and r.get("skill")=="APPROACH" and "gate_ms" in r]
    require(len(rows)==1,"original PRE evidence missing")
    pre=_event(rows[0],"PRE",clock.origin,b.get_sim_time())
    context = getattr(live.robot, "_training_approach_context", None)
    if context and getattr(context[1], "measurement_sha256", None):
        _require_recorder_sample(live, episode, rows[0], episode.stage_source())
    require(pre["checksum_sha256"]==clock.source_sha256,"PRE source changed")
    bridge=_Feedback(episode,app,live,original,clock,pre,refresh)
    session.sample=bridge.sample
    try:
        yield session,bridge.exposure
    finally:
        bridge.open=False
        bridge.latest=None
        session.sample=original


def run_bound_training_approach(handoff, app, episode, trace):
    """Feed only this owned session and accepted exposure reader to the pinned V2 entry.

    The issued V2 still rejects native dispatch. Installing this management adapter
    neither changes that check nor conveys an attempt, job or lease.
    """
    import entry_v2

    doc=json.loads(handoff.allocation_bytes)
    key=doc["runtime_source_roles"]["training_entry"]
    path=Path(entry_v2.__file__).resolve()
    require(path==handoff.runtime_root/key and
            hashlib.sha256(path.read_bytes()).hexdigest()==doc["sources_sha256"][key],
            "foreign training entry")
    with bind_approach(handoff,app,episode) as (session,read_exposure):
        from datetime import UTC, datetime
        require(episode.pending_dispatch is not None and datetime.now(UTC) < episode.pending_dispatch[1],
                "optical dispatch expired before V2 entry")
        episode.owner.current()
        return entry_v2.run_registered_approach(
            episode.backend,role="train",case=doc["case"]["id"],
            episode_id=episode.backend._episode_id,session=session,trace=trace,
            read_exposure=read_exposure,
        )


def window_observation(meter, trace, episode_id):
    """Count the first window's clocked rows, separately from safety and success."""
    end = meter.receipt()["window_end"]
    if end is None:
        return {"status": "NO_FIRST_WINDOW", "rows": 0}
    rows = [row for row in trace.states if end-8 <= row["physics_step"] <= end]
    complete = (not trace.evidence_errors
                and [row["physics_step"] for row in rows] == list(range(end-8,end+1))
                and all(row["episode_id"] == episode_id for row in rows)
                and all(abs(row["sim_time_s"]-rows[0]["sim_time_s"]-i/240) <= 1e-9
                        for i,row in enumerate(rows)))
    return {"status": "NINE_ROWS_RECORDED" if complete else "INCOMPLETE",
            "start": end-8, "end": end, "rows": len(rows)}


def dispatch_worker_approach(robot, app, prepared, *, object_id, resolved_target,
                             timeout_ms, tcp_velocity, acceleration):
    """Leaf reached through the normal SkillExecutor. A measurement ends the prefix."""
    live = collection._live(app)
    backend = robot._backend
    meter = getattr(backend, "_training_slot_meter", None)
    require(meter is not None and live.robot is robot and live.backend is backend,
            "training meter or live worker robot differs")
    trace = None
    evidence = {"skill": "APPROACH", "slot": meter.slot, "execution_admitted": False}
    try:
        meter.check()
        job = live.repository.get_job(live.job_id)
        prepared.verify_job(job)
        execution = live.registered_execution
        require(live.registered_dispatch is None and isinstance(execution, dict)
                and execution["index"] == 1 and execution["dispatch_step"] == backend.total_physics_steps
                and live.recorder is not None and live.recorder._action_stack,
                "original active collection executor span required")
        if getattr(prepared, "measurement_sha256", None):
            frame, _, _ = _dispatch_pre(live)
            require(getattr(live.recorder, "_optical_dispatch_pre", None) is not None
                    and frame.episode_id == backend._episode_id
                    and live.original.contract.metadata.get("measurement_sha256") == prepared.measurement_sha256,
                    "measurement PRE capture or contract differs")
            evidence["native_pre"] = dict(frame_id=frame.frame_id, checksum_sha256=frame.checksum_sha256,
                acquisition_id=execution["pre_capture"][0], calibration_version=frame.calibration_version,
                episode_id=frame.episode_id, step=execution["dispatch_step"],
                job_id=job.job_id, lease_id=job.lease_id, binding_sha256=execution["binding_sha256"])
        original = getattr(robot._visual_servo_session, "sample", None)
        require(inspect.isfunction(original), "same-action optical PRE and servo session required")
        episode = inspect.getclosurevars(original).nonlocals.get("self")
        require(type(episode) is g1_complete_worker.ClearanceEpisode, "original clearance episode required")
        from scripts.graduation.g1_training_verified_owner import _RegisteredOwner
        require(type(episode.owner) is _RegisteredOwner and episode.owner._prepared is prepared
                and episode.owner._borrowed._app is app, "optical owner belongs to another worker")
        lease = episode.owner.current()
        require((lease.job_id,lease.lease_id,lease.worker_id,lease.attempt) ==
                (job.job_id,job.lease_id,live.worker.worker_id,1), "optical lease fence differs")
        require(episode.executor.executor is live.executor, "optical executor differs")
        frame = episode.stage_source()
        native_frame = (_dispatch_pre(live)[0] if getattr(prepared, "measurement_sha256", None)
                        else live.recorder.last_captured_frame.observation)
        require(episode.pending_dispatch is not None and episode.pending_dispatch[0] is frame
                and execution["binding_sha256"] == episode.pending_binding
                and (getattr(live.recorder, "_optical_dispatch_pre", None) is not None
                     or execution["pre_capture"] == live.recorder.current_capture())
                and (frame.frame_id,frame.checksum_sha256,frame.episode_id) ==
                    (native_frame.frame_id,native_frame.checksum_sha256,backend._episode_id),
                "native and optical dispatch sources differ")
        from datetime import UTC, datetime
        require(datetime.now(UTC) < episode.pending_dispatch[1], "optical dispatch expired")
        import entry_v2
        doc = json.loads(prepared.handoff.allocation_bytes)
        key = doc["runtime_source_roles"]["training_entry"]
        path = Path(entry_v2.__file__).resolve()
        require(path == prepared.handoff.runtime_root/key and
                hashlib.sha256(path.read_bytes()).hexdigest() == doc["sources_sha256"][key],
                "foreign V2 training source")
        seed, endpoint = entry_v2.REGISTRATIONS[meter.slot]
        measurement = getattr(prepared, "measurement_sha256", None)
        outer_ms = 10000
        if measurement is not None:
            require(backend._training_slot_meter._measurement_timeout is not None
                    and live.original.contract.metadata.get("measurement_sha256") == measurement,
                    "training outer deadline or signed measurement source missing")
            outer_ms = 8000
        require(object_id == "object" and resolved_target is not None and
                max(abs(a-b) for a,b in zip((resolved_target.x,resolved_target.y,resolved_target.z),
                                            endpoint,strict=True)) <= 1e-12 and
                (timeout_ms,tcp_velocity,acceleration) == (outer_ms,.15,.5) and
                backend._scenario.seed == seed, "grounded APPROACH differs from registered V2 command")
        trace = entry_v2.TrainingTrace()
        outcome = run_bound_training_approach(prepared.handoff,app,episode,trace)
        evidence["v2_success"] = outcome.success
        evidence["v2_error"] = outcome.error_code
        # This bounded measurement cannot be an eight-skill completion or enter
        # the full-horizon servo padding, even if V2 returned normally.
        meter.reject("bounded training APPROACH returned")
    except BaseException as exc:
        meter.stop(str(exc))
        evidence["first_stop"] = meter.stop_reason
        evidence["exception"] = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        if trace is not None:
            evidence["window"] = window_observation(meter,trace,backend._episode_id)
            evidence["trace"] = dict(identity=trace.identity,states=trace.states,commands=trace.commands,
                                     feedback=trace.feedback,terminal=trace.terminal,errors=trace.evidence_errors)
        live.progress["training_approach_result"] = evidence


def verified_v2_robot(backend, role, case, episode_id, session, read_exposure):
    """A native V2 entry can borrow only this active, released collection session."""
    from scripts.graduation import g1_dual_trials
    from cloud_edge_robot_arm.research.native_collection_resources import NativeResources
    bridge = getattr(read_exposure, "__self__", None)
    require(type(backend) is g1_dual_trials.RegisteredAssemblyBackend and type(bridge) is _Feedback
            and getattr(read_exposure,"__func__",None) is _Feedback.exposure,
            "training owner not registered for physical dispatch")
    app, episode = bridge.app, bridge.episode
    robot = episode.robot
    prepared = robot._training_approach_context[1]
    live = _owner(prepared.handoff,app,episode)
    require(bridge.check() is backend and bridge.live is live and live.recorder._optical_episode is episode
            and live.recorder._action_stack and episode.owner._prepared is prepared
            and live.robot is robot and robot._visual_servo_session is session
            and session.sample == bridge.sample and role == "train" and backend._episode_id == episode_id
            and backend._training_slot_meter.slot == case and type(live.startup_resources) is NativeResources,
            "foreign training V2 owner, action or optical source")
    job=live.repository.get_job(live.job_id)
    prepared.verify_job(job)
    live.startup_resources.require_execution_release(app.protocol)
    meter=backend._training_slot_meter
    require(meter._journal is not None and meter._batch and meter._measurement_skill=="APPROACH"
            and meter._stages.phase=="approach" and not meter.stop_reason, "active durable action meter required")
    meter.check()
    return robot
