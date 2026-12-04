"""Worker-owned local windows; typed D obligations intersect the real UTC lease.

Exported JSON is descriptive. Only the exact current startup registry entry on
its original owner thread can use a live window. P6 dispatch/transactions and
D lease production remain separate from these local software constraints.
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
import threading
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from decimal import ROUND_FLOOR, Decimal
from typing import TYPE_CHECKING, Any
from uuid import uuid4

from cloud_edge_robot_arm.research.operational_time_v1 import (
    OperationalBracket,
    OperationalClockOwner,
    OperationalDeadline,
    OperationalEventToken,
    OperationalTimeError,
    open_operational_clock,
)
from cloud_edge_robot_arm.vision.worker_owner import (
    pin_worker_source_inventory,
    read_visual_worker_lease,
)

if TYPE_CHECKING:
    from cloud_edge_robot_arm.edge.evidence.models import EvidenceVerdict
    from cloud_edge_robot_arm.simulation_runtime.worker import SimulationWorker

_FIVE_NS = 5_000_000_000
_TEN_NS = 10_000_000_000
_PLAN_REPLY_SCHEMA = "simulation.operational-plan-reply.v1"
_SCHEMA = "simulation.operational-window.v1"
_KINDS = frozenset(
    {"bootstrap", "capture", "plan", "grounding", "supervision", "marker", "condition"}
)
_PENDING: dict[object, _Startup] = {}
_OWNERS: dict[object, OperationalWindowOwner] = {}
_HANDOFFS: dict[object, OperationalWindowOwner] = {}
_SCOPES: dict[int, list[OperationalWindowOwner]] = {}
_TRANSITIONS: dict[int, tuple[OperationalWindowOwner, str, tuple[str, ...]]] = {}
_LOCAL_ORIGINALS: dict[OperationalWindowOwner, str] = {}
_LOCAL_RUNTIMES: dict[OperationalWindowOwner, object] = {}
_CONSTRUCTION = object()


def _descriptor_plain(value: object) -> Any:
    """Detach JSON data without coercion; acyclic aliases are allowed."""
    active: set[int] = set()

    def plain(item: object) -> Any:
        if item is None or type(item) in {str, bool, int}:
            return item
        if type(item) is float:
            if not math.isfinite(item):
                raise ValueError("nonfinite operational JSON number")
            return item
        if isinstance(item, Mapping) or type(item) in {list, tuple}:
            identity = id(item)
            if identity in active:
                raise ValueError("cyclic operational JSON data")
            active.add(identity)
            try:
                if isinstance(item, Mapping):
                    if any(type(key) is not str for key in item):
                        raise ValueError("operational JSON keys must be strings")
                    return {key: plain(value) for key, value in item.items()}
                return [plain(value) for value in item]
            finally:
                active.remove(identity)
        raise ValueError("unsupported operational JSON value")

    return plain(value)


def _json(value: object) -> str:
    return json.dumps(
        _descriptor_plain(value), sort_keys=True, separators=(",", ":"), allow_nan=False
    )


def _hash(value: object) -> str:
    return hashlib.sha256(_json(value).encode()).hexdigest()


def _seconds_ns(value: object) -> int:
    if type(value) not in {int, float}:
        raise OperationalTimeError("original positive duration source required")
    duration = Decimal(str(value))
    if not duration.is_finite() or duration <= 0:
        raise OperationalTimeError("original positive finite duration required")
    result = int((duration * 1_000_000_000).to_integral_value(rounding=ROUND_FLOOR))
    if result <= 0:
        raise OperationalTimeError("duration has no supported positive integer budget")
    return result


def _job_source(job: object) -> str:
    names = (
        "job_id",
        "run_id",
        "backend",
        "scenario_id",
        "control_mode",
        "seed",
        "draft",
        "timeout_seconds",
        "max_attempts",
        "manifest_id",
        "manifest",
        "reproducibility_hash",
        "source_commit",
        "source_tree_hash",
    )
    return _hash({name: getattr(job, name) for name in names})


@dataclass(frozen=True)
class _Startup:
    worker: object
    repository: object
    job_id: str
    run_id: str
    lease_id: str
    attempt: int
    acquired_at: object
    job_source: str
    task_ns: int
    verification_ns: int
    binding: object
    binding_hash: str
    thread_id: int
    mode: str
    plan_reply_10s: bool
    initial_frame_capture_only: bool


@dataclass(frozen=True)
class _PlanReplyClaim:
    claim_id: str
    observation_sha256: str
    original_capture_id: str
    frame_window_id: str
    token: OperationalEventToken


@dataclass(frozen=True)
class _Age:
    event: OperationalBracket
    budget_ns: int
    source_id: str


@dataclass(frozen=True)
class _Hard:
    deadline: OperationalDeadline
    source_id: str


@dataclass(frozen=True)
class _Window:
    kind: str
    event: OperationalBracket
    budget_ns: int
    parents: tuple[str, ...]
    ages: tuple[_Age, ...]
    hard: tuple[_Hard, ...]


def _prepare_startup(worker: SimulationWorker, job: object) -> bool:
    """Called only by real _execute after RUNNING and its unique open attempt."""
    from cloud_edge_robot_arm.simulation_runtime.sqlite_repository import (
        SQLiteSimulationJobRepository,
    )
    from cloud_edge_robot_arm.simulation_runtime.worker import SimulationWorker
    from cloud_edge_robot_arm.simulation_workbench.models import (
        INITIAL_FRAME_CAPTURE_ONLY,
        INITIAL_FRAME_REFRESH_PARAMETER,
        PLAN_REPLY_AGE_PARAMETER,
        RAW_GRAPH_NONCE_PARAMETER,
        RAW_GRAPH_VERSION_PARAMETER,
        ExperimentDraft,
    )
    from cloud_edge_robot_arm.vision.runtime_binding import RoleRuntimeBinding

    def sources(record):
        draft = record.draft.get("parameter_overrides", {})
        manifest = record.manifest.get("normalized_config")
        registered = manifest.get("parameter_overrides") if type(manifest) is dict else None
        return draft, registered

    current = (
        worker.repository.get_job(job.job_id)
        if type(worker) is SimulationWorker
        and type(worker.repository) is SQLiteSimulationJobRepository
        else None
    )
    parameters, manifest_parameters = sources(job)
    persisted = sources(current) if current is not None else ()
    policy_keys = {
        PLAN_REPLY_AGE_PARAMETER, INITIAL_FRAME_REFRESH_PARAMETER,
        RAW_GRAPH_NONCE_PARAMETER, RAW_GRAPH_VERSION_PARAMETER,
    }
    if any(
        type(values) is dict and not policy_keys.isdisjoint(values)
        for values in (parameters, manifest_parameters, *persisted)
    ) and (
        current is None
        or type(parameters) is not dict
        or parameters != manifest_parameters
        or current.draft != job.draft
        or current.manifest != job.manifest
        or current.manifest.get("reproducibility_hash") != current.reproducibility_hash
    ):
        raise OperationalTimeError("visual policies require their original Workbench manifest")

    plan_reply_10s = type(parameters) is dict and PLAN_REPLY_AGE_PARAMETER in parameters
    refresh_declared = type(parameters) is dict and INITIAL_FRAME_REFRESH_PARAMETER in parameters
    if refresh_declared and not plan_reply_10s:
        raise OperationalTimeError(
            "initial frame refresh policy requires the original 10 second PLAN"
        )
    if getattr(worker, "_operational_prefix_application", None) is not None or (
        getattr(worker, "_native_clock_prefix_application", None) is not None
    ):
        if plan_reply_10s:
            raise OperationalTimeError(
                "PLAN reply age policy requires the regular Workbench worker"
            )
        return False
    if worker.visual_role_binding is None:
        if plan_reply_10s:
            raise OperationalTimeError("PLAN reply age policy requires an actual visual role")
        return False
    draft = ExperimentDraft.model_validate(job.draft)
    if not (
        job.backend == "MUJOCO"
        and job.scenario_id == "S01_NORMAL_STATIC"
        and draft.input_mode == "RGBD"
        and draft.execution_scope == "VISION_CLOSED_LOOP"
        and worker.visual_role_binding is not None
    ):
        if plan_reply_10s:
            raise OperationalTimeError("PLAN reply age policy job differs from its fixed S01 draft")
        return False
    if (
        type(worker) is not SimulationWorker
        or type(worker.repository) is not SQLiteSimulationJobRepository
    ):
        raise OperationalTimeError("exact current SQLite visual worker required")
    if (
        type(worker.visual_role_binding) is not RoleRuntimeBinding
        or worker.active_job_id != job.job_id
    ):
        raise OperationalTimeError("actual visual startup binding required")
    if worker in _PENDING or worker in _OWNERS:
        raise OperationalTimeError("startup cannot be issued twice")
    assert current is not None
    mode = worker._frozen_operational_time_mode
    if plan_reply_10s and mode != "UTC_LEGACY_VETO":
        raise OperationalTimeError(
            "PLAN reply age policy requires its original Workbench manifest and clock"
        )
    if mode == "LOCAL_TEMPORAL_PUBLICATION_V1":
        session = worker._operational_lease_session
        with worker.repository._local_read_scope(
            session,
            job_id=current.job_id,
            purpose="startup",
            operation_sha256=_hash(["startup", current.job_id]),
        ) as view:
            observed = session.evaluate_locked(view)
            attempt = observed.attempt
            acquired = observed.original_acquisition["event_id"]
    else:
        lease = read_visual_worker_lease(
            worker.repository,
            job_id=current.job_id,
            run_id=current.run_id,
            worker_id=worker.worker_id,
            lease_id=current.lease_id,
        )
        attempt, acquired = lease.attempt, lease.acquired_at
    binding = worker.visual_role_binding
    binding_hash = _hash(binding.evidence())
    policy = binding.evidence()["edge_policy"]["verification_budget"]
    initial_frame_capture_only = (
        draft.parameter_overrides.get(INITIAL_FRAME_REFRESH_PARAMETER) == INITIAL_FRAME_CAPTURE_ONLY
    )
    _PENDING[worker] = _Startup(
        worker,
        worker.repository,
        current.job_id,
        current.run_id,
        current.lease_id,
        attempt,
        acquired,
        _job_source(current),
        _seconds_ns(current.timeout_seconds),
        _seconds_ns(policy["deadline_s"]),
        binding,
        binding_hash,
        threading.get_ident(),
        mode,
        plan_reply_10s,
        initial_frame_capture_only,
    )
    return True


class OperationalWindowOwner:
    """Opaque lifecycle owner. Public descriptors cannot construct or install it."""

    def __init__(self, startup: _Startup, *, _capability: object) -> None:
        if _capability is not _CONSTRUCTION:
            raise OperationalTimeError("use genuine normal worker startup")
        self._startup = startup
        self._clock = open_operational_clock()
        self._closed = False
        self._windows: dict[str, _Window] = {}
        self._observations: dict[str, tuple[OperationalBracket, str]] = {}
        self._observation_values: dict[str, object] = {}
        self._plan_reply_frames: dict[str, str] = {}
        self._plan_reply_claims: dict[str, _PlanReplyClaim] = {}
        self._plan_reply_windows: dict[str, _PlanReplyClaim] = {}
        self._plan_reply_checks: dict[str, list[dict[str, Any]]] = {}
        self._references: dict[tuple[str, str, int], str] = {}
        self._policies: dict[tuple[str, str], tuple[int, str]] = {}
        self._maximum_ages: dict[str, tuple[int, str]] = {}
        self._source_root: object | None = None
        self._source_hashes: dict[str, str] | None = None
        self._source_identity = startup.job_source
        self._origin_tuple: object | None = None
        self._episode_id: str | None = None
        self.task_origin_token: OperationalEventToken | None = None
        self.task_origin: OperationalBracket | None = None
        self.task_window: str | None = None
        self._hard: tuple[_Hard, ...] = ()

    def __copy__(self) -> object:
        raise OperationalTimeError("live window owners cannot be copied")

    def __deepcopy__(self, memo: dict[int, object]) -> object:
        raise OperationalTimeError("live window owners cannot be copied")

    def __reduce_ex__(self, protocol: int) -> object:
        raise OperationalTimeError("live window owners cannot be serialized")

    @classmethod
    def from_worker(cls, worker: SimulationWorker, *, job_id: str) -> OperationalWindowOwner:
        from cloud_edge_robot_arm.simulation_runtime.worker import SimulationWorker

        if cls is not OperationalWindowOwner or type(worker) is not SimulationWorker:
            raise OperationalTimeError("unissued or already consumed startup capability")
        if worker not in _PENDING:
            raise OperationalTimeError("unissued or already consumed startup capability")
        startup = _PENDING.pop(worker)
        if startup.worker is not worker or startup.job_id != job_id:
            raise OperationalTimeError("startup identity mismatch")
        owner = cls(startup, _capability=_CONSTRUCTION)
        _OWNERS[worker] = owner
        try:
            owner._check_live()
        except Exception:
            _revoke_worker(worker)
            raise
        return owner

    @property
    def accepts_ten_second_plan_replies(self) -> bool:
        return self._startup.plan_reply_10s

    @property
    def initial_frame_refresh_enabled(self) -> bool:
        return self._startup.initial_frame_capture_only

    @property
    def clock(self) -> OperationalClockOwner:
        self._check_live()
        return self._clock

    def _check_live(self) -> None:
        if self._startup.mode == "LOCAL_TEMPORAL_PUBLICATION_V1":
            self._check_app_live(require_origin=False)
            return
        s = self._startup
        worker = s.worker
        if self._closed or _OWNERS.get(worker) is not self or threading.get_ident() != s.thread_id:
            raise OperationalTimeError("current exact owner-thread startup unavailable")
        if (
            worker.repository is not s.repository
            or worker.active_job_id != s.job_id
            or worker.visual_role_binding is not s.binding
        ):
            raise OperationalTimeError("worker startup source changed")
        if _hash(s.binding.evidence()) != s.binding_hash:
            raise OperationalTimeError("original role policy source changed")
        current = worker.repository.get_job(s.job_id)
        try:
            lease = read_visual_worker_lease(
                worker.repository,
                job_id=s.job_id,
                run_id=s.run_id,
                worker_id=worker.worker_id,
                lease_id=s.lease_id,
            )
        except (ValueError, TypeError, KeyError) as error:
            _revoke_worker(worker)
            raise OperationalTimeError("actual UTC lease/attempt veto") from error
        if (
            lease.attempt != s.attempt
            or lease.acquired_at != s.acquired_at
            or _job_source(current) != s.job_source
        ):
            _revoke_worker(worker)
            raise OperationalTimeError("original job/attempt/fencing source changed")
        if self._origin_tuple is not None and worker._active_task_origin != self._origin_tuple:
            raise OperationalTimeError("original task origin changed")
        _ = self._clock.domain  # OC1 retains its exact process/thread/boot checks.
        if self._source_hashes is not None:
            pin_worker_source_inventory(
                self._source_root,
                self._source_hashes,
                required_paths=frozenset(self._source_hashes),
            )

    def _begin_origin(self) -> None:
        self._check_live()
        self.task_origin_token = self._clock.begin_event("ORIGINAL_TASK_D")

    def _mark_origin(self) -> None:
        self._clock.mark_event(self.task_origin_token)

    def _seal_origin(self, original_tuple: object) -> None:
        if self.task_origin is not None:
            raise OperationalTimeError("original origin cannot be refreshed")
        self.task_origin = self._clock.end_event(self.task_origin_token)
        self._origin_tuple = original_tuple
        s = self._startup
        self._hard = tuple(
            _Hard(
                self._clock.start_deadline(task_key=key, origin=self.task_origin, budget_ns=budget),
                key,
            )
            for key, budget in (
                (s.job_source + ":task", s.task_ns),
                (s.binding_hash + ":verification", s.verification_ns),
            )
        )
        self.task_window = self.issue(
            "bootstrap", self.task_origin, budget_ns=s.task_ns, parent_ids=()
        )

    def _bind_inputs(self, source: object, limits: object) -> None:
        self._check_live()
        s = self._startup
        if source.job_repository is not s.worker.repository or (
            source.job_id,
            source.run_id,
            source.worker_id,
            source.lease_id,
        ) != (s.job_id, s.run_id, s.worker.worker_id, s.lease_id):
            raise OperationalTimeError("runtime source differs from actual startup")
        if (
            source.task_started_at != self._origin_tuple[2]
            or _seconds_ns(source.task_timeout_s) != s.task_ns
        ):
            raise OperationalTimeError("late runtime changed original task budget")
        if asdict(limits) != s.binding.evidence()["edge_policy"]["verification_budget"]:
            raise OperationalTimeError("verification budget source changed")
        hashes = dict(source.source_hashes)
        if self._source_hashes is not None and hashes != self._source_hashes:
            raise OperationalTimeError("original inventory cannot be rebound")
        self._source_root = source.source_root
        self._source_hashes = hashes
        self._source_identity = _hash(
            {
                "job": s.job_source,
                "role": s.binding_hash,
                "sources": hashes,
                "robot": source.robot_id,
                "plan": source.plan_id,
            }
        )
        if s.mode == "LOCAL_TEMPORAL_PUBLICATION_V1":
            session = s.worker._operational_lease_session
            with s.repository._local_read_scope(
                session, job_id=s.job_id, purpose="bind", operation_sha256=_hash(["bind", hashes])
            ) as view:
                self._source_identity = str(view.snapshot["original_policy_digest"])
        self._check_live()

    def _check_app_live(self, *, require_origin: bool = True) -> None:
        """Check the original issuer and D_app only; never compare broker numbers."""
        s = self._startup
        worker = s.worker
        if (
            self._closed
            or _OWNERS.get(worker) is not self
            or threading.get_ident() != s.thread_id
            or worker.repository is not s.repository
            or worker.active_job_id != s.job_id
            or worker.visual_role_binding is not s.binding
            or worker._frozen_operational_time_mode != s.mode
        ):
            raise OperationalTimeError("current exact app owner/startup source unavailable")
        if (
            _hash(s.binding.evidence()) != s.binding_hash
            or _job_source(s.repository.get_job(s.job_id)) != s.job_source
        ):
            raise OperationalTimeError("original app source/policy changed")
        if self._origin_tuple is not None and worker._active_task_origin != self._origin_tuple:
            raise OperationalTimeError("original task origin changed")
        _ = self._clock.domain
        if self._source_hashes is not None:
            pin_worker_source_inventory(
                self._source_root,
                self._source_hashes,
                required_paths=frozenset(self._source_hashes),
            )
        if require_origin:
            if self.task_origin is None or self.task_origin_token is None or not self._hard:
                raise OperationalTimeError("original app origin unavailable")
            for hard in self._hard:
                current = self._clock.read_current(after=_event_token(self, hard.deadline.origin))
                if not self._clock.before_deadline(hard.deadline, current):
                    raise OperationalTimeError("original app deadline expired")

    def _remaining_app_seconds(self) -> float:
        """Read only original D_app deadlines, never a renewable lease segment."""
        self._check_app_live()
        current = self._clock.read_current(after=self.task_origin_token)
        remaining = min(hard.deadline.deadline_ns - current.upper_ns for hard in self._hard)
        if remaining <= 0:
            raise OperationalTimeError("original app deadline expired")
        # Round toward zero so binary conversion cannot enlarge the nanosecond cap.
        from math import nextafter

        seconds = remaining / 1_000_000_000
        numerator, denominator = seconds.as_integer_ratio()
        if numerator * 1_000_000_000 > remaining * denominator:
            seconds = nextafter(seconds, 0.0)
        if seconds <= 0:
            raise OperationalTimeError("original app deadline has no positive cap")
        return seconds

    def _check_local_locked(self, view, *, purpose: str, operation_sha256: str):
        from cloud_edge_robot_arm.simulation_runtime.operational_lease import (
            LockedLeaseView,
            _view_record,
        )
        from cloud_edge_robot_arm.vision.local_temporal import LocalAuthorityDecision

        self._check_app_live()
        s = self._startup
        if type(view) is not LockedLeaseView:
            raise OperationalTimeError("private genuine locked view required")
        issued = _view_record(view)
        session = s.worker._operational_lease_session
        if (
            issued.session is not session
            or issued.repository is not s.repository
            or view.purpose != purpose
            or view.operation_sha256 != operation_sha256
        ):
            raise OperationalTimeError("private local view/source operation mismatch")
        observed = session.evaluate_locked(view)
        if observed.status != "VALID" or observed.attempt != s.attempt:
            raise OperationalTimeError("current broker lease authority invalid")
        frozen = _LOCAL_ORIGINALS.get(self)
        if frozen is None or _json(self._local_original) != frozen:
            raise OperationalTimeError("registered immutable local original source changed")
        original = json.loads(frozen)
        if (
            dict(observed.original_acquisition)
            != original["lease_identity"]["original_acquisition"]
            or observed.source_identity != self._source_identity
        ):
            raise OperationalTimeError("original broker acquisition/source changed")
        self._check_app_live()
        current = self._clock.read_current(after=self.task_origin_token)
        row = dict(view.snapshot)
        return LocalAuthorityDecision.from_payload(
            _descriptor_plain(
                {
                    "schema_version": "visual.local-two-authority-decision.v1",
                    "operation_id": purpose,
                    "operation_sha256": operation_sha256,
                    "original_time_hash": _hash(original),
                    "app_domain": asdict(self._clock.domain),
                    "app_current": {
                        "domain": asdict(current.domain),
                        "lower_ns": current.lower_ns,
                        "upper_ns": current.upper_ns,
                        "event_identity": self.task_origin_token.event_identity,
                    },
                    "app_verdict": {"status": "VALID", "reasons": []},
                    "app_references": [self.export_record(self.task_window)],
                    "lease_observation": _descriptor_plain(
                        {**observed.__dict__, "domain": asdict(observed.domain)}
                    ),
                    "lease_epoch": session.epoch,
                    "lease_generation": row["generation"],
                    "lease_row_revision": row["row_revision"],
                    "lease_row_digest": row["proposed_row_digest"],
                    "source_identity": observed.source_identity,
                    "job_id": s.job_id,
                    "run_id": s.run_id,
                    "worker_id": s.worker.worker_id,
                    "lease_id": s.lease_id,
                    "attempt": s.attempt,
                    "disposition": "VALID",
                    "reasons": [],
                }
            )
        )

    def issue(
        self, kind: str, event: OperationalBracket, *, budget_ns: int, parent_ids: tuple[str, ...]
    ) -> str:
        self._check_live()
        cap = self._startup.task_ns if kind == "bootstrap" else _FIVE_NS
        if kind not in _KINDS or type(budget_ns) is not int or not 0 < budget_ns <= cap:
            raise OperationalTimeError("unregistered kind or enlarged original budget")
        return self._issue(kind, event, budget_ns=budget_ns, parent_ids=parent_ids)

    def _issue(
        self, kind: str, event: OperationalBracket, *, budget_ns: int, parent_ids: tuple[str, ...]
    ) -> str:
        if type(parent_ids) is not tuple or len(set(parent_ids)) != len(parent_ids):
            raise OperationalTimeError("exact issued parent identities required")
        # An actual OC1 event and its own current establish authenticity/causality.
        self._clock.age_bounds(event, self._clock.read_current(after=_event_token(self, event)))
        if kind == "bootstrap" and event is not self.task_origin:
            raise OperationalTimeError("bootstrap hard origin must be original task receipt")
        parents = []
        for name in parent_ids:
            if type(name) is not str or name not in self._windows:
                raise OperationalTimeError("foreign/unissued parent")
            parents.append(self._windows[name])
        identifier = uuid4().hex
        ages = (
            []
            if kind == "bootstrap"
            else [_Age(event, budget_ns, self._source_identity + ":" + kind)]
        )
        hard = list(self._hard)
        if kind == "bootstrap" and self._startup.mode != "LOCAL_TEMPORAL_PUBLICATION_V1":
            hard.append(
                _Hard(
                    self._clock.start_deadline(
                        task_key=identifier, origin=self.task_origin, budget_ns=budget_ns
                    ),
                    self._source_identity + ":bootstrap",
                )
            )
        for parent in parents:
            ages.extend(parent.ages)
            hard.extend(parent.hard)
        ages = list({(id(a.event), a.budget_ns, a.source_id): a for a in ages}.values())
        hard = list({id(h.deadline): h for h in hard}.values())
        self._windows[identifier] = _Window(
            kind, event, budget_ns, parent_ids, tuple(ages), tuple(hard)
        )
        return identifier

    def bind_plan_reply(
        self, claim_id: str, observation: object, token: OperationalEventToken
    ) -> None:
        self._check_live()
        observation_sha256 = _observation_key(observation)
        frame = self._plan_reply_frames.get(observation_sha256)
        if (
            not self.accepts_ten_second_plan_replies
            or frame is None
            or claim_id in self._plan_reply_claims
        ):
            raise OperationalTimeError(
                "PLAN reply lacks its originally captured frame or unique claim"
            )
        event, original_capture = self._observations[observation_sha256]
        if self._windows[frame].event is not event:
            raise OperationalTimeError("PLAN reply and action frame have different capture origins")
        self._plan_reply_claims[claim_id] = _PlanReplyClaim(
            claim_id, observation_sha256, original_capture, frame, token
        )

    def issue_plan_reply(self, claim_id: str, event: OperationalBracket) -> str:
        self._check_live()
        binding = self._plan_reply_claims.pop(claim_id)
        if _event_token(self, event) is not binding.token:
            raise OperationalTimeError("PLAN reply effect does not belong to its original claim")
        identifier = self._issue(
            "plan_reply", event, budget_ns=_TEN_NS, parent_ids=(binding.frame_window_id,)
        )
        self._plan_reply_windows[identifier] = binding
        return identifier

    def take_plan_reply_checks(self, claim_id: str) -> list[dict[str, Any]]:
        return self._plan_reply_checks.pop(claim_id, [])

    def check(
        self,
        window_id: str,
        *,
        after: OperationalEventToken,
        _plan_reply_stage: str | None = None,
    ) -> EvidenceVerdict:
        from cloud_edge_robot_arm.edge.evidence.models import EvidenceVerdict

        diagnostic = None
        if _plan_reply_stage is not None:
            binding = self._plan_reply_windows[window_id]
            diagnostic = {
                "phase": _plan_reply_stage,
                "status": "UNKNOWN",
                "reason": "operational_window_authority_unavailable",
                "clock": "CLOCK_BOOTTIME",
                "ages": [],
            }
            self._plan_reply_checks.setdefault(binding.claim_id, []).append(diagnostic)
        try:
            self._check_live()
            window = self._windows[window_id]
            # Reject an unrelated/before event; each actual constraint gets its own paired read.
            relevant = [
                window.event,
                *(a.event for a in window.ages),
                *(h.deadline.origin for h in window.hard),
            ]
            if not any(_event_token(self, receipt) is after for receipt in relevant):
                raise OperationalTimeError("after token unrelated to original obligations")
            self._clock.read_current(after=after)
            for age in window.ages:
                current = self._clock.read_current(after=_event_token(self, age.event))
                if diagnostic is None:
                    valid = self._clock.within_age(age.event, current, max_age_ns=age.budget_ns)
                else:
                    bounds = self._clock.age_bounds(age.event, current)
                    valid = bounds.upper_ns <= age.budget_ns
                    diagnostic["ages"].append(
                        {
                            "origin": age.source_id.rsplit(":", 1)[-1],
                            "lower_age_ns": bounds.lower_ns,
                            "upper_age_ns": bounds.upper_ns,
                            "limit_ns": age.budget_ns,
                            "accepted": valid,
                        }
                    )
                if not valid:
                    if diagnostic is not None:
                        diagnostic.update(status="INVALID", reason="original_age_exhausted")
                    return EvidenceVerdict("INVALID", ("original_age_exhausted",))
            for hard in window.hard:
                current = self._clock.read_current(after=_event_token(self, hard.deadline.origin))
                if not self._clock.before_deadline(hard.deadline, current):
                    if diagnostic is not None:
                        diagnostic.update(
                            status="INVALID", reason="original_hard_deadline_exhausted"
                        )
                    return EvidenceVerdict("INVALID", ("original_hard_deadline_exhausted",))
            self._check_live()
            if diagnostic is not None:
                diagnostic.update(status="VALID", reason=None)
            return EvidenceVerdict("VALID", ())
        except (OperationalTimeError, ValueError, TypeError, KeyError, OSError):
            return EvidenceVerdict("UNKNOWN", ("operational_window_authority_unavailable",))

    def export_record(self, window_id: str) -> dict[str, Any]:
        self._check_live()
        window = self._windows[window_id]
        ages = [
            {
                "event_id": _event_token(self, age.event).event_identity,
                "source_id": age.source_id,
                "lower_ns": age.event.lower_ns,
                "upper_ns": age.event.upper_ns,
                "max_age_ns": age.budget_ns,
                "upper_age_inclusive": True,
                "expiry_upper_ns": age.event.lower_ns + age.budget_ns,
            }
            for age in window.ages
        ]
        hard = [
            {
                "origin_event_id": _event_token(self, item.deadline.origin).event_identity,
                "source_id": item.source_id,
                "budget_ns": item.deadline.budget_ns,
                "deadline_ns": item.deadline.deadline_ns,
                "end_exclusive": True,
            }
            for item in window.hard
        ]
        deadline = min(item["deadline_ns"] for item in hard)
        upper = min([deadline, *(age["expiry_upper_ns"] for age in ages)])
        s = self._startup
        reply = self._plan_reply_windows.get(window_id)
        recorded = {
            "schema_version": (
                "simulation.operational-window.local.v1"
                if s.mode == "LOCAL_TEMPORAL_PUBLICATION_V1"
                else _SCHEMA
            ),
            "window_id": window_id,
            "kind": window.kind,
            "kind_policy": (
                "HARD_ORIGINAL_TASK_LIFECYCLE" if window.kind == "bootstrap" else "AGE_CLOSED"
            ),
            "budget_semantics": "HARD_OPEN" if window.kind == "bootstrap" else "AGE_CLOSED",
            "budget_ns": window.budget_ns,
            "domain": asdict(self._clock.domain),
            "origin_domain": "ORIGINAL_TASK_D",
            "task_origin_event_id": self.task_origin_token.event_identity,
            "event_id": _event_token(self, window.event).event_identity,
            "source_hashes": dict(self._source_hashes or {}),
            "source_identity": self._source_identity,
            "job_id": s.job_id,
            "run_id": s.run_id,
            "worker_id": s.worker.worker_id,
            "lease_id": s.lease_id,
            "attempt": s.attempt,
            "fencing": str(s.acquired_at),
            "episode_id": self._episode_id,
            "parents": list(window.parents),
            "age_constraints": ages,
            "hard_deadlines": hard,
            "deadline_ns": deadline,
            "deadline_semantics": "HARD_OPEN",
            "effective_upper": {"value_ns": upper, "inclusive": upper < deadline},
            "lease_deadline_domain": (
                "SEPARATE_D_LEASE_DECISION"
                if s.mode == "LOCAL_TEMPORAL_PUBLICATION_V1"
                else "UTC_LEGACY_VETO"
            ),
            "live_authority": "NOT_EXPORTED",
        }
        if reply is not None:
            recorded.update(
                schema_version=_PLAN_REPLY_SCHEMA,
                plan_claim_id=reply.claim_id,
                observation_sha256=reply.observation_sha256,
                original_capture_window_id=reply.original_capture_id,
            )
        return recorded


def _event_token(
    owner: OperationalWindowOwner, receipt: OperationalBracket
) -> OperationalEventToken:
    # OC1 does not expose receipt-token access publicly; its exact issuance record is read only.
    record = owner._clock._receipt_record(receipt)
    if record.role != "event":
        raise OperationalTimeError("original complete event required")
    return record.token


def _owner_for_worker(worker: object) -> OperationalWindowOwner:
    owner = _OWNERS.get(worker)
    if owner is None:
        raise OperationalTimeError("worker has no genuine startup owner")
    owner._check_live()
    return owner


def _register_local_original(owner: OperationalWindowOwner, original: object) -> None:
    """Seal one validated description to the existing live startup, never issue D."""
    from cloud_edge_robot_arm.vision.worker_runtime import VisualWorkerRuntime

    if sys._getframe(1).f_code is not VisualWorkerRuntime._initialize_local.__code__:
        raise OperationalTimeError("only the original private local bootstrap may bind its source")
    owner._check_app_live()
    if owner._startup.mode != "LOCAL_TEMPORAL_PUBLICATION_V1" or owner in _LOCAL_ORIGINALS:
        raise OperationalTimeError("original local source cannot be initialized or refreshed twice")
    frozen = _json(original)
    if _json(owner._local_original) != frozen:
        raise OperationalTimeError("bootstrap validated original differs from issuer source")
    _LOCAL_ORIGINALS[owner] = frozen
    runtime = sys._getframe(1).f_locals["self"]
    if type(runtime) is not VisualWorkerRuntime or runtime._operational_owner is not owner:
        raise OperationalTimeError("original local runtime identity differs from issuer")
    _LOCAL_RUNTIMES[owner] = runtime


def _revoke_worker(worker: object) -> None:
    _PENDING.pop(worker, None)
    owner = _OWNERS.pop(worker, None)
    if owner is None:
        return
    _LOCAL_ORIGINALS.pop(owner, None)
    _LOCAL_RUNTIMES.pop(owner, None)
    owner._closed = True
    for token, candidate in list(_HANDOFFS.items()):
        if candidate is owner:
            del _HANDOFFS[token]
    owner._windows.clear()
    owner._observations.clear()
    owner._plan_reply_frames.clear()
    owner._plan_reply_claims.clear()
    owner._plan_reply_windows.clear()
    try:
        owner._clock.close()
    except OperationalTimeError:
        # Already unusable OC1 identity cannot mask the original worker exception.
        pass


def _new_handoff(worker: object, source: object, limits: object) -> object:
    owner = _owner_for_worker(worker)
    owner._bind_inputs(source, limits)
    token = object()
    _HANDOFFS[token] = owner
    return token


def _consume_handoff(
    token: object, source: object, binding: object, limits: object, episode_id: str
) -> OperationalWindowOwner:
    owner = _HANDOFFS.pop(token, None)
    if owner is None or owner._startup.binding is not binding:
        raise OperationalTimeError("unissued or consumed runtime handoff")
    owner._bind_inputs(source, limits)
    if type(episode_id) is not str or not episode_id or owner._episode_id is not None:
        raise OperationalTimeError("actual backend episode required once")
    owner._episode_id = episode_id
    return owner


@contextmanager
def _worker_scope(worker: object) -> Iterator[None]:
    owner = _OWNERS.get(worker)
    if owner is None:
        yield
        return
    owner._check_live()
    stack = _SCOPES.setdefault(threading.get_ident(), [])
    stack.append(owner)
    try:
        yield
    finally:
        stack.pop()
        if not stack:
            _SCOPES.pop(threading.get_ident(), None)


def _current_owner() -> OperationalWindowOwner | None:
    stack = _SCOPES.get(threading.get_ident())
    if not stack:
        return None
    owner = stack[-1]
    owner._check_live()
    return owner


def _observation_key(observation: object) -> str:
    return _hash(observation.model_dump(mode="json"))


def _register_observation(
    owner: OperationalWindowOwner,
    event: OperationalBracket,
    observation: object,
    *,
    for_plan_reply: bool = False,
) -> None:
    owner._check_live()
    if observation.episode_id != owner._episode_id:
        raise OperationalTimeError("actual acquisition episode mismatch")
    key = _observation_key(observation)
    if key in owner._observations:
        raise OperationalTimeError("original acquisition cannot be refreshed")
    window = owner.issue("capture", event, budget_ns=_FIVE_NS, parent_ids=())
    owner._observations[key] = (event, window)
    owner._observation_values[key] = observation.model_copy(deep=True)
    if for_plan_reply and owner.accepts_ten_second_plan_replies:
        owner._plan_reply_frames[key] = owner._issue(
            "plan_reply_capture", event, budget_ns=_TEN_NS, parent_ids=()
        )


def _initial_frame_age_for_capture_only(observation: object) -> dict[str, Any]:
    """Read the age bounds of an actual capture registered for the original PLAN."""
    owner = _current_owner()
    if owner is None or not owner.initial_frame_refresh_enabled:
        raise OperationalTimeError("capture-only Workbench owner is unavailable")
    if owner.check(owner.task_window, after=owner.task_origin_token).status != "VALID":
        raise OperationalTimeError("original task or verification window unavailable")
    key = _observation_key(observation)
    registration = owner._observations.get(key)
    if registration is None or key not in owner._plan_reply_frames:
        raise OperationalTimeError("capture-only requires the actual original frame")
    event, capture = registration
    current = owner.clock.read_current(after=_event_token(owner, event))
    age = owner.clock.age_bounds(event, current)
    if age.lower_ns <= _FIVE_NS < age.upper_ns:
        raise OperationalTimeError("original capture age is ambiguous at five seconds")
    return {
        "observation_sha256": key,
        "capture_window_id": capture,
        "lower_age_ns": age.lower_ns,
        "upper_age_ns": age.upper_ns,
        "stale": age.lower_ns > _FIVE_NS,
    }


def _reference_for_observation(
    observation: object, kind: str, *, max_age_s: object = 5.0
) -> dict[str, Any] | None:
    owner = _current_owner()
    if owner is None:
        return None
    key = _observation_key(observation)
    if key not in owner._observations:
        raise OperationalTimeError("observation lacks original acquisition source")
    event, capture = owner._observations[key]
    policy = owner._policies.get((key, kind))
    cap = policy[0] if policy is not None else _FIVE_NS
    requested_ns = _seconds_ns(max_age_s)
    budget = min(cap, requested_ns)
    lookup = (key, kind, budget)
    window = owner._references.get(lookup)
    if window is None:
        origin = owner.task_origin if kind == "bootstrap" else event
        requested = owner._startup.task_ns if kind == "bootstrap" else budget
        window = owner.issue(kind, origin, budget_ns=requested, parent_ids=(capture,))
        owner._references[lookup] = window
    return owner.export_record(window)


def _check_reference(reference: object, *, _plan_reply_claim: str | None = None) -> EvidenceVerdict:
    from cloud_edge_robot_arm.edge.evidence.models import EvidenceVerdict

    try:
        reference = _descriptor_plain(reference)
        owner = _current_owner()
        if owner is None:
            raise OperationalTimeError("descriptive reference has no live owner")
        mode = owner._startup.mode
        if mode == "LOCAL_TEMPORAL_PUBLICATION_V1":
            from cloud_edge_robot_arm.vision.local_temporal import (
                _reference as _validate_local_reference,
            )

            _validate_local_reference(reference)
        elif mode in {"UTC_LEGACY_VETO", "OPERATIONAL_LEASE_FOUNDATION_V1"}:
            _validate_references([reference], _plan_reply=_plan_reply_claim is not None)
        else:
            raise OperationalTimeError("unsupported live operational owner mode")
        identifier = reference["window_id"]
        if _plan_reply_claim is not None:
            binding = owner._plan_reply_windows.get(identifier)
            if (
                binding is None
                or binding.claim_id != _plan_reply_claim
                or not owner.accepts_ten_second_plan_replies
                or owner._plan_reply_frames.get(binding.observation_sha256)
                != binding.frame_window_id
                or owner._observations[binding.observation_sha256][1] != binding.original_capture_id
            ):
                raise OperationalTimeError("PLAN reply claim or original capture source changed")
        if _json(reference) != _json(owner.export_record(identifier)):
            raise OperationalTimeError("descriptor differs from immutable registered window")
        window = owner._windows[identifier]
        verdict = owner.check(
            identifier,
            after=_event_token(owner, window.event),
            _plan_reply_stage="SQLITE_COMMIT" if _plan_reply_claim is not None else None,
        )
        if verdict.status != "VALID":
            return verdict
        for key, (event, _) in owner._observations.items():
            policy = owner._policies.get((key, window.kind))
            maximum = owner._maximum_ages.get(key) if window.kind == "supervision" else None
            caps = [bound[0] for bound in (policy, maximum) if bound is not None]
            if caps and any(age.event is event for age in window.ages):
                current = owner._clock.read_current(after=_event_token(owner, event))
                if not owner._clock.within_age(event, current, max_age_ns=min(caps)):
                    return EvidenceVerdict("INVALID", ("original_policy_age_exhausted",))
        owner._check_live()
        return verdict
    except (OperationalTimeError, ValueError, TypeError, KeyError, OSError):
        return EvidenceVerdict("UNKNOWN", ("unregistered_operational_reference",))


def _check_observation(
    observation: object, kind: str, *, max_age_s: object = 5.0, reference: object = None
) -> bool | None:
    try:
        if reference is None:
            reference = _reference_for_observation(observation, kind, max_age_s=max_age_s)
        if reference is None:
            return None
        reference = _descriptor_plain(reference)
        owner = _current_owner()
        if owner is None:
            return False
        mode = owner._startup.mode
        if mode == "LOCAL_TEMPORAL_PUBLICATION_V1":
            from cloud_edge_robot_arm.vision.local_temporal import (
                _reference as _validate_local_reference,
            )

            _validate_local_reference(reference)
        elif mode in {"UTC_LEGACY_VETO", "OPERATIONAL_LEASE_FOUNDATION_V1"}:
            _validate_references([reference])
        else:
            raise OperationalTimeError("unsupported live operational owner mode")
        key = _observation_key(observation)
        if key not in owner._observations or reference.get("kind") != kind:
            return False
        receipt, _ = owner._observations[key]
        window = owner._windows.get(reference.get("window_id"))
        if window is None or not any(a.event is receipt for a in window.ages):
            return False
        if _check_reference(reference).status != "VALID":
            return False
        current = owner._clock.read_current(after=_event_token(owner, receipt))
        cap = owner._policies.get((key, kind), (_FIVE_NS, ""))[0]
        return owner._clock.within_age(
            receipt, current, max_age_ns=min(cap, _seconds_ns(max_age_s))
        )
    except (OperationalTimeError, ValueError, TypeError, KeyError, OSError):
        return False


@contextmanager
def _transition_scope(
    owner: OperationalWindowOwner | None, payload: dict[str, Any]
) -> Iterator[None]:
    references = payload.get("operational_windows")
    if owner is None and not references:
        yield
        return
    if owner is None or _current_owner() is not owner or threading.get_ident() in _TRANSITIONS:
        raise OperationalTimeError("actual one-shot transition owner required")
    owner._check_live()
    _TRANSITIONS[threading.get_ident()] = (
        owner,
        _hash(payload),
        tuple(r["window_id"] for r in references),
    )
    try:
        yield
    finally:
        _TRANSITIONS.pop(threading.get_ident(), None)


def _consume_transition(
    payload: dict[str, Any], *, required: bool = False, plan_observation: object = None
) -> None:
    references = payload.get("operational_windows")
    if not references:
        if required or _current_owner() is not None:
            raise OperationalTimeError("operational transition cannot downgrade to legacy")
        return
    scope = _TRANSITIONS.pop(threading.get_ident(), None)
    if scope is None or _current_owner() is not scope[0] or scope[1] != _hash(payload):
        raise OperationalTimeError("replayed public transition has no live effect authority")
    owner = scope[0]
    reply = None
    if any(ref.get("schema_version") == _PLAN_REPLY_SCHEMA for ref in references):
        reply = _validate_bootstrap_transition_references(payload)
    expects_reply = owner.accepts_ten_second_plan_replies and payload["kind"] == "COMPLETE_PLAN"
    if expects_reply != (reply is not None):
        raise OperationalTimeError("original PLAN reply age policy changed")
    if reply is not None and (
        plan_observation is None
        or _observation_key(plan_observation) != reply["observation_sha256"]
    ):
        raise OperationalTimeError(
            "PLAN reply frame differs from the current bootstrap observation"
        )
    if tuple(r["window_id"] for r in references) != scope[2] or any(
        _check_reference(r, _plan_reply_claim=payload["claim_id"] if r is reply else None).status
        != "VALID"
        for r in references
    ):
        raise OperationalTimeError("original transition obligations unavailable or exhausted")


def _descriptor_fields(record: object, expected: set[str]) -> dict[str, Any]:
    if type(record) is not dict or set(record) != expected:
        raise ValueError("exact operational descriptor fields required")
    return record


def _descriptor_integer(value: object, *, positive: bool = False) -> int:
    if type(value) is not int or value < (1 if positive else 0):
        raise ValueError("original integer operational constraint required")
    return value


def _descriptor_text(value: object) -> str:
    if type(value) is not str or not value:
        raise ValueError("original operational identity required")
    return value


def _descriptor_digest(value: object) -> str:
    text = _descriptor_text(value)
    if len(text) != 64 or any(character not in "0123456789abcdef" for character in text):
        raise ValueError("original operational source hash required")
    return text


def _validate_domain(value: object) -> None:
    domain = _descriptor_fields(
        value,
        {
            "boot_id",
            "pid",
            "process_start_ticks",
            "owner_thread_id",
            "owner_native_thread_id",
            "namespace_device",
            "namespace_inode",
            "namespace_offsets",
            "startup_nonce",
            "startup_counter_ns",
            "os_name",
            "os_release",
            "os_version",
            "machine",
            "python_version",
            "resolution_seconds",
            "schema",
            "api",
            "scope",
            "utc_accuracy",
            "si_accuracy",
            "accuracy_status",
            "worker_authority",
            "lease_authority",
            "native_authority",
            "future_horizon",
            "restart_suspend_hostpause",
        },
    )
    for name in (
        "boot_id",
        "startup_nonce",
        "os_release",
        "os_version",
        "machine",
        "python_version",
    ):
        _descriptor_text(domain[name])
    for name in (
        "pid",
        "process_start_ticks",
        "owner_thread_id",
        "owner_native_thread_id",
        "namespace_inode",
    ):
        _descriptor_integer(domain[name], positive=True)
    for name in ("namespace_device", "startup_counter_ns"):
        _descriptor_integer(domain[name])
    offsets = domain["namespace_offsets"]
    if type(offsets) is not list or len(offsets) != 2:
        raise ValueError("complete original time namespace offsets required")
    for expected, entry in zip(("monotonic", "boottime"), offsets, strict=True):
        if (
            type(entry) is not list
            or len(entry) != 3
            or entry[0] != expected
            or type(entry[1]) is not int
        ):
            raise ValueError("typed original time namespace offsets required")
        if _descriptor_integer(entry[2]) >= 1_000_000_000:
            raise ValueError("namespace nanoseconds out of range")
    constants = {
        "os_name": "Linux",
        "schema": "simulation.operational-time.v1",
        "api": "Linux time.clock_gettime_ns(time.CLOCK_BOOTTIME)",
        "scope": "SOFTWARE_ONLY",
        "utc_accuracy": None,
        "si_accuracy": None,
        "accuracy_status": "UNVERIFIED",
        "worker_authority": "UNAVAILABLE",
        "lease_authority": "UNAVAILABLE",
        "native_authority": "UNAVAILABLE",
        "future_horizon": "UNKNOWN",
        "restart_suspend_hostpause": "NOT_TESTED_OC3_GATE",
    }
    if any(domain[name] != expected for name, expected in constants.items()):
        raise ValueError("unsupported descriptive operational domain")
    resolution = domain["resolution_seconds"]
    if resolution is not None and (type(resolution) is not float or resolution <= 0):
        raise ValueError("original positive descriptive resolution required")


def _validate_bootstrap_transition_references(payload: dict[str, Any]) -> dict[str, Any] | None:
    references = payload["operational_windows"]
    if type(references) is not list or not any(
        type(ref) is dict and ref.get("schema_version") == _PLAN_REPLY_SCHEMA for ref in references
    ):
        _validate_references(references)
        return None
    if (
        payload.get("kind") != "COMPLETE_PLAN"
        or payload.get("scope") != "BOOTSTRAP_SOURCE_ONLY"
        or len(references) != 2
    ):
        raise ValueError("PLAN reply evidence is restricted to a single bootstrap completion")
    task, reply = references
    _validate_references([task])
    _validate_references([reply], _plan_reply=True)
    if task["kind"] != "bootstrap" or reply["plan_claim_id"] != payload["claim_id"]:
        raise ValueError("PLAN reply lacks its original task and claim")
    if any(
        task[key] != reply[key]
        for key in (
            "domain",
            "task_origin_event_id",
            "source_hashes",
            "source_identity",
            "job_id",
            "run_id",
            "worker_id",
            "lease_id",
            "attempt",
            "fencing",
            "episode_id",
        )
    ):
        raise ValueError("PLAN reply and bootstrap task have different original sources")
    return reply


def _validate_references(references: object, *, _plan_reply: bool = False) -> None:
    """Pure typed history validation; never authenticates source or owner."""
    references = _descriptor_plain(references)
    if type(references) is not list or not references:
        raise ValueError("nonempty versioned operational references required")
    age_cap = _TEN_NS if _plan_reply else _FIVE_NS
    schema, kinds = (_PLAN_REPLY_SCHEMA, {"plan_reply"}) if _plan_reply else (_SCHEMA, _KINDS)
    extra_fields = (
        {"plan_claim_id", "observation_sha256", "original_capture_window_id"}
        if _plan_reply
        else set()
    )
    for record in references:
        record = _descriptor_fields(
            record,
            {
                "schema_version",
                "window_id",
                "kind",
                "kind_policy",
                "budget_semantics",
                "budget_ns",
                "domain",
                "origin_domain",
                "task_origin_event_id",
                "event_id",
                "source_hashes",
                "source_identity",
                "job_id",
                "run_id",
                "worker_id",
                "lease_id",
                "attempt",
                "fencing",
                "episode_id",
                "parents",
                "age_constraints",
                "hard_deadlines",
                "deadline_ns",
                "deadline_semantics",
                "effective_upper",
                "lease_deadline_domain",
                "live_authority",
            }
            | extra_fields,
        )
        if (
            record["schema_version"] != schema
            or type(record["kind"]) is not str
            or record["kind"] not in kinds
        ):
            raise ValueError("unsupported operational reference schema/kind")
        bootstrap = record["kind"] == "bootstrap"
        constants = {
            "kind_policy": "HARD_ORIGINAL_TASK_LIFECYCLE" if bootstrap else "AGE_CLOSED",
            "budget_semantics": "HARD_OPEN" if bootstrap else "AGE_CLOSED",
            "origin_domain": "ORIGINAL_TASK_D",
            "deadline_semantics": "HARD_OPEN",
            "lease_deadline_domain": "UTC_LEGACY_VETO",
            "live_authority": "NOT_EXPORTED",
        }
        if any(record[name] != expected for name, expected in constants.items()):
            raise ValueError("typed original operational policy required")
        for name in (
            "window_id",
            "event_id",
            "task_origin_event_id",
            "job_id",
            "run_id",
            "worker_id",
            "lease_id",
            "fencing",
        ):
            _descriptor_text(record[name])
        _descriptor_digest(record["source_identity"])
        _descriptor_integer(record["attempt"], positive=True)
        if record["episode_id"] is not None:
            _descriptor_text(record["episode_id"])
        budget = _descriptor_integer(record["budget_ns"], positive=True)
        if not bootstrap and budget > age_cap:
            raise ValueError("evidence budget exceeds original maximum")
        _validate_domain(record["domain"])
        hashes = record["source_hashes"]
        if type(hashes) is not dict:
            raise ValueError("descriptive source inventory required")
        for path, digest in hashes.items():
            _descriptor_text(path)
            _descriptor_digest(digest)
        parents = record["parents"]
        if type(parents) is not list:
            raise ValueError("parent identity sequence required")
        for parent in parents:
            _descriptor_text(parent)
        if len(set(parents)) != len(parents) or record["window_id"] in parents:
            raise ValueError("duplicate or self parent identity")
        ages = record["age_constraints"]
        hard = record["hard_deadlines"]
        if type(ages) is not list or type(hard) is not list or not hard:
            raise ValueError("complete typed operational constraints required")
        if _plan_reply:
            _descriptor_digest(record["plan_claim_id"])
            _descriptor_digest(record["observation_sha256"])
            capture = _descriptor_text(record["original_capture_window_id"])
            if (
                budget != _TEN_NS
                or len(parents) != 1
                or capture in (record["window_id"], parents[0])
                or len(ages) != 2
            ):
                raise ValueError(
                    "PLAN reply requires its original capture and single frame age parent"
                )
        endpoints = []
        own_age = False
        for age in ages:
            age = _descriptor_fields(
                age,
                {
                    "event_id",
                    "source_id",
                    "lower_ns",
                    "upper_ns",
                    "max_age_ns",
                    "upper_age_inclusive",
                    "expiry_upper_ns",
                },
            )
            _descriptor_text(age["event_id"])
            source_id = _descriptor_text(age["source_id"])
            _descriptor_digest(source_id.split(":", 1)[0])
            lower = _descriptor_integer(age["lower_ns"])
            upper = _descriptor_integer(age["upper_ns"])
            maximum = _descriptor_integer(age["max_age_ns"], positive=True)
            expiry = _descriptor_integer(age["expiry_upper_ns"], positive=True)
            if (
                lower > upper
                or maximum > age_cap
                or expiry != lower + maximum
                or age["upper_age_inclusive"] is not True
            ):
                raise ValueError("inconsistent original AGE_CLOSED constraint")
            own_age |= age["event_id"] == record["event_id"] and maximum == budget
            endpoints.append(expiry)
        if _plan_reply and (
            {age["source_id"] for age in ages}
            != {
                record["source_identity"] + ":plan_reply",
                record["source_identity"] + ":plan_reply_capture",
            }
            or len({age["event_id"] for age in ages}) != 2
            or any(age["max_age_ns"] != _TEN_NS for age in ages)
            or any(
                (age["event_id"] == record["event_id"])
                != (age["source_id"] == record["source_identity"] + ":plan_reply")
                for age in ages
            )
        ):
            raise ValueError("PLAN reply requires both original age constraints")
        if not bootstrap and not own_age:
            raise ValueError("original evidence event age constraint required")
        hard_endpoints = []
        hard_origins = set()
        own_bootstrap = False
        for deadline in hard:
            deadline = _descriptor_fields(
                deadline,
                {"origin_event_id", "source_id", "budget_ns", "deadline_ns", "end_exclusive"},
            )
            if deadline["origin_event_id"] != record["task_origin_event_id"]:
                raise ValueError("original task hard origin identity required")
            source_id = _descriptor_text(deadline["source_id"])
            _descriptor_digest(source_id.split(":", 1)[0])
            hard_budget = _descriptor_integer(deadline["budget_ns"], positive=True)
            end = _descriptor_integer(deadline["deadline_ns"], positive=True)
            if end < hard_budget or deadline["end_exclusive"] is not True:
                raise ValueError("original HARD_OPEN constraint required")
            hard_endpoints.append(end)
            hard_origins.add(end - hard_budget)
            own_bootstrap |= hard_budget == budget
        if len(hard_origins) != 1 or (
            bootstrap
            and (record["event_id"] != record["task_origin_event_id"] or not own_bootstrap)
        ):
            raise ValueError("inconsistent original task hard constraints")
        minimum = min(hard_endpoints)
        if _descriptor_integer(record["deadline_ns"], positive=True) != minimum:
            raise ValueError("inconsistent minimum hard deadline")
        effective = _descriptor_fields(record["effective_upper"], {"value_ns", "inclusive"})
        value = min([minimum, *endpoints])
        if (
            _descriptor_integer(effective["value_ns"], positive=True) != value
            or type(effective["inclusive"]) is not bool
            or effective["inclusive"] != (value < minimum)
        ):
            raise ValueError("inconsistent effective operational endpoint")


def _bind_observation_policy(
    owner: OperationalWindowOwner, observation: object, kind: str, budget_s: object, source: object
) -> None:
    """Bind an actual immutable requirement before its consumer; never rebind/refill."""
    owner._check_live()
    key = _observation_key(observation)
    if key not in owner._observations or kind not in _KINDS - {"bootstrap", "capture"}:
        raise OperationalTimeError("original acquisition and supported policy required")
    value = (min(_FIVE_NS, _seconds_ns(budget_s)), _hash(source))
    existing = owner._policies.get((key, kind))
    if existing is not None and existing != value:
        raise OperationalTimeError("original observation policy source changed")
    owner._policies[(key, kind)] = value


def _check_context(context: object, max_age_s: object, reference: object = None) -> bool | None:
    try:
        owner = _current_owner()
        if owner is None:
            return False if reference is not None else None
        matches = [
            key
            for key in owner._observations
            if key in owner._observation_values
            and owner._observation_values[key].observation_id == context.observation_id
            and owner._observation_values[key].episode_id == context.episode_id
            and owner._observation_values[key].captured_at == context.captured_at
        ]
        if len(matches) != 1:
            return False
        key = matches[0]
        maximum = (
            min(_FIVE_NS, _seconds_ns(max_age_s)),
            _hash({"context": context.model_dump(mode="json"), "maximum_age_s": max_age_s}),
        )
        existing = owner._maximum_ages.get(key)
        if existing is not None and existing != maximum:
            return False
        owner._maximum_ages[key] = maximum
        return _check_observation(
            owner._observation_values[key], "supervision", max_age_s=max_age_s, reference=reference
        )
    except (OperationalTimeError, ValueError, TypeError, KeyError, OSError):
        return False
