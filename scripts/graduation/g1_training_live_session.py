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
    codes=[c for c in dynamic_vision.Episode.execute.__code__.co_consts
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
        return entry_v2.run_registered_approach(
            episode.backend,role="train",case=doc["case"]["id"],
            episode_id=episode.backend._episode_id,session=session,trace=trace,
            read_exposure=read_exposure,
        )
