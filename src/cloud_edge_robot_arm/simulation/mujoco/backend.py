"""仿真后端抽象或具体实现，区分 Mock、MuJoCo、Isaac 和 dry-run。"""

from __future__ import annotations

from .training_slot_meter import metered

import hashlib
import math
import threading
from collections.abc import Callable, Iterator, Mapping
from contextlib import AbstractContextManager, ExitStack, contextmanager
from copy import deepcopy
from dataclasses import asdict, dataclass, is_dataclass, replace
from functools import wraps
from importlib.util import find_spec
from pathlib import Path
from time import monotonic_ns
from types import MappingProxyType
from typing import Any, Literal, cast
from uuid import uuid4

import numpy as np

from cloud_edge_robot_arm.contracts import Pose
from cloud_edge_robot_arm.research.native_action_timing import timed, timed_call
from cloud_edge_robot_arm.simulation.config import SimulatorConfig
from cloud_edge_robot_arm.simulation.models import (
    ContactSnapshot,
    GripperCommand,
    JointCommand,
    JointStateSnapshot,
    PhysicalFault,
    PhysicalFaultType,
    PhysicalScenarioConfig,
    SensorFrame,
    SimulationStepResult,
)
from cloud_edge_robot_arm.simulation.mujoco.camera import MuJoCoRGBDCamera
from cloud_edge_robot_arm.simulation.mujoco.spec_randomization import (
    compile_randomized_mjspec_model,
)

# Arm collision geometry is ordered along its kinematic chain. Adjacent links
# intentionally meet; fingers intentionally approach each other and the hand.
_SELF_COLLISION_ARM_GEOMS = ("base", "link1", "link2", "link3", "link4", "link5", "link6", "hand")
_SELF_COLLISION_FINGER_GEOMS = ("left_finger_geom", "right_finger_geom")
_TARGET_FINGER_CONTACTS = frozenset(
    frozenset((finger, "object_geom")) for finger in _SELF_COLLISION_FINGER_GEOMS
)
_TABLE_SUPPORT_GEOMS = frozenset(
    ("object_geom", *(f"dataset_distractor_{index}_geom" for index in range(3)))
)
# Keep a 1 mm command margin inside the compliant 40 mm slide limit so arm
# motion does not drive an open finger beyond its unchanged physical limit.
GRIPPER_OPEN_TARGET_M = 0.039
_GUARD_FINISH_TIMEOUT_S = 2.0


def _classify_contact_pair(geom1: str, geom2: str) -> tuple[bool, bool]:
    """Return (target-grasp contact, illegal contact) for known scene geoms."""
    pair = frozenset((geom1, geom2))
    expected = pair in _TARGET_FINGER_CONTACTS
    table_support = (
        geom1 == "table"
        and geom2 in _TABLE_SUPPORT_GEOMS
        or geom2 == "table"
        and geom1 in _TABLE_SUPPORT_GEOMS
    )
    return expected, not (expected or table_support)


@dataclass(frozen=True, slots=True)
class PhysicsStepObservation:
    """Detached physical state for the independent evaluator, never for control."""

    episode_id: str
    physics_step: int
    sim_time_s: float
    object_position_m: tuple[float, float, float]
    object_geom_position_m: tuple[float, float, float]
    object_geom_rotation_row_major: tuple[float, ...]
    object_half_extent_m: tuple[float, float, float]
    object_bottom_z_m: float
    object_linear_velocity_m_s: tuple[float, float, float]
    object_angular_velocity_rad_s: tuple[float, float, float]
    region_center_m: tuple[float, float, float]
    region_half_extent_m: tuple[float, float, float]
    table_top_m: float
    tcp_position_m: tuple[float, float, float]
    gripper_open: bool
    finger_positions_m: tuple[float, float]
    finger_velocities_m_s: tuple[float, float]
    finger_ranges_m: tuple[tuple[float, float], tuple[float, float]]
    joint_positions_rad: tuple[float, ...]
    joint_velocities_rad_s: tuple[float, ...]
    joint_ranges_rad: tuple[tuple[float, float], ...]
    contact_pairs: tuple[tuple[str, str], ...]
    self_collision_distances_m: tuple[tuple[str, str, float], ...]
    estop_engaged: bool


@dataclass(frozen=True, slots=True)
class ActuatorStepObservation:
    """独立离线采样的真实步进前控制输出，不参与在线决策。"""

    episode_id: str
    physics_step: int
    sim_time_s: float
    applied_joint_targets_rad: tuple[float, ...]
    pre_joint_positions_rad: tuple[float, ...]
    pre_gravity_bias_nm: tuple[float, ...]
    control_rad: tuple[float, ...]
    finger_control_targets_m: tuple[float, ...]
    actuator_gains: tuple[float, ...]
    actuator_ctrl_ranges: tuple[tuple[float, float], ...]


@dataclass(frozen=True, slots=True)
class JointCommandState:
    """Last accepted arm target and its sent velocity, without object state."""

    positions_rad: tuple[float, ...]
    velocity_rad_s: tuple[float, ...]
    sim_time_s: float
    retained_target: bool = False


def _operation_detach(value: Any) -> Any:
    # Exact builtins are immutable; subclasses retain their copy hooks below.
    value_type = type(value)
    if value_type is int or value_type is float:
        return value
    if is_dataclass(value) and not isinstance(value, type):
        return _operation_detach(asdict(value))
    if isinstance(value, Mapping):
        return MappingProxyType({key: _operation_detach(item) for key, item in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(_operation_detach(item) for item in value)
    if hasattr(value, "model_dump"):
        return _operation_detach(value.model_dump(mode="python"))
    if isinstance(value, np.ndarray):
        return _operation_detach(value.tolist())
    return deepcopy(value)


def _detach_successful_capture(result: Mapping[str, Any] | None) -> Any:
    if (
        type(result) is not dict
        or any(type(key) is not str for key in result)
        or tuple(result) != ("sensor_frame", "instance_ids", "instance_labels", "pass_state_hashes")
    ):
        return _operation_detach(result)
    frame, instance_ids = result["sensor_frame"], result["instance_ids"]
    if (
        type(frame) is not SensorFrame
        or type(frame.depth) is not tuple
        or any(type(value) is not float for value in frame.depth)
        or type(instance_ids) is not tuple
        or any(type(value) is not int for value in instance_ids)
    ):
        return _operation_detach(result)

    # Keep the original asdict/deepcopy path for metadata and share only proven
    # immutable pixels. Replacing the existing key preserves the field order.
    metadata = _operation_detach(replace(frame, depth=()))
    return MappingProxyType(
        {
            "sensor_frame": MappingProxyType({**metadata, "depth": frame.depth}),
            "instance_ids": instance_ids,
            "instance_labels": _operation_detach(result["instance_labels"]),
            "pass_state_hashes": _operation_detach(result["pass_state_hashes"]),
        }
    )


def _operation_error_text(error: BaseException) -> str:
    """An audit message cannot replace or obstruct the foreground operation."""
    try:
        return str(error)
    except BaseException:
        return "exception message unavailable"


@dataclass(frozen=True, slots=True)
class BackendOperationBoundary:
    """Detached operation source, never an evidence verdict or authority."""

    operation_id: int
    kind: Literal["RESET", "CONTROL", "PHYSICS", "COMMAND", "CAPTURE"]
    phase: Literal["BEGIN", "END"]
    episode_id: str | None
    physics_step: int
    sim_time_s: float | None
    parameters: Mapping[str, Any]
    result: Mapping[str, Any] | None
    error_type: str | None
    error: str | None

    def __post_init__(self) -> None:
        if type(self.operation_id) is not int or self.operation_id < 1:
            raise ValueError("operation sequence must be a positive integer")
        if self.kind not in {
            "RESET",
            "CONTROL",
            "PHYSICS",
            "COMMAND",
            "CAPTURE",
        } or self.phase not in {"BEGIN", "END"}:
            raise ValueError("unknown operation source boundary")
        object.__setattr__(self, "parameters", _operation_detach(self.parameters))
        if (
            self.kind == "CAPTURE"
            and self.phase == "END"
            and self.error_type is None
            and self.error is None
        ):
            object.__setattr__(self, "result", _detach_successful_capture(self.result))
        else:
            object.__setattr__(self, "result", _operation_detach(self.result))


@dataclass(frozen=True, slots=True)
class ExecutionGuardBoundaryV1:
    """Synchronous execution checkpoint; a description, not admission authority."""

    kind: str
    phase: str
    episode_id: str
    physics_step: int
    operation_id: int | None


_GuardTerminationScope = Callable[[BaseException | None], AbstractContextManager[Any]]


def _guarded_step(function: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(function)
    def guarded(self: MuJoCoPhysicsBackend, *args: Any, **kwargs: Any) -> Any:
        self._require_not_in_observer_callback()
        with self._execution_failure_scope():
            self._check_execution_guard("RETURN", "BEFORE")
            result = function(self, *args, **kwargs)
            self._check_execution_guard("RETURN", "AFTER")
            return result

    return guarded


def _observed_operation(kind: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    def decorate(function: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(function)
        def observed(self: MuJoCoPhysicsBackend, *args: Any, **kwargs: Any) -> Any:
            self._require_not_in_observer_callback(capture=kind == "CAPTURE")
            safe = function.__name__ in {"hold_current_joints", "_emergency_stop_observed"} or (
                function.__name__ == "_apply_control"
                and getattr(self._guard_stop_context, "control_active", False)
            )
            checked = kind in {"COMMAND", "CONTROL", "PHYSICS"} and not safe
            requested = args[0] if args else next(iter(kwargs.values()), None)
            parameters: dict[str, Any] = {}
            if kind == "COMMAND":
                names = {
                    "apply_joint_targets": "joint_target",
                    "apply_gripper_command": "gripper",
                    "hold_current_joints": "hold_current_joints",
                    "_emergency_stop_observed": "emergency_stop",
                    "set_camera_position": "camera_position",
                }
                parameters["command_type"] = names[function.__name__]
            if requested is not None:
                parameters["requested"] = requested
            with self._execution_failure_scope(safe=safe):
                if self._operation_observer is None:
                    if checked:
                        self._check_execution_guard(kind, "BEFORE")
                    elif not safe:
                        self._raise_guard_observer_failure()
                    result = function(self, *args, **kwargs)
                    if checked:
                        self._check_execution_guard(kind, "AFTER")
                else:
                    with (
                        timed("backend_" + kind.lower(), operation_id=self._operation_sequence + 1),
                        self._operation_source(kind, parameters) as source,
                    ):
                        if checked:
                            self._check_execution_guard(kind, "BEFORE")
                        elif not safe:
                            self._raise_guard_observer_failure()
                        result = function(self, *args, **kwargs)
                        source["returned"] = result
                        if checked:
                            self._check_execution_guard(kind, "AFTER")
                if checked:
                    self._check_execution_guard("RETURN", "AFTER")
                elif not safe:
                    self._raise_guard_observer_failure()
                return result

        return observed

    return decorate


class MuJoCoPhysicsBackend:
    """MuJoCo-backed deterministic physics backend for Phase 9 core validation."""

    def __init__(self) -> None:
        self._mujoco: Any | None = None
        self._model: Any | None = None
        self._data: Any | None = None
        self._config: SimulatorConfig | None = None
        self._scenario: PhysicalScenarioConfig | None = None
        self._joint_names = [f"joint{i}" for i in range(1, 8)]
        self._target_positions = np.zeros(7, dtype=float)
        self._gripper_open = True
        self._estop_engaged = False
        self._total_physics_steps = 0
        self._last_contacts: list[ContactSnapshot] = []
        self._sensor_frame = SensorFrame(frame_id="camera", sim_time_s=0.0, width=0, height=0)
        self._rng = np.random.default_rng(0)
        self._command_records: list[dict[str, object]] = []
        self._model_parameters: dict[str, float] = {}
        self._model_parameter_evidence: list[dict[str, object]] = []
        self._mjspec_xml_sha256 = ""
        self._sensor_noise_std_m = 0.001
        self._actuator_delay_steps = 0
        self._pending_joint_targets: list[tuple[int, np.ndarray[Any, Any]]] = []
        self._camera: MuJoCoRGBDCamera | None = None
        self._sensor_capture_on_demand = False
        self._episode_id: str | None = None
        self._step_observer: Callable[[PhysicsStepObservation], None] | None = None
        self._after_step_capture: Callable[[], None] | None = None
        self._capture_callback_thread: int | None = None
        self._actuator_observer: Callable[[ActuatorStepObservation], None] | None = None
        self._in_observer_callback = False
        self._self_collision_geom_pairs: tuple[tuple[str, str, int, int], ...] = ()
        self._target_motion: tuple[float, float, float] | None = None
        self._fault_records: list[dict[str, object]] = []
        self._operation_observer: Callable[[BackendOperationBoundary], None] | None = None
        self._operation_sequence = 0
        self._operation_ledger: list[Mapping[str, Any]] = []
        self._operation_observer_failures: list[Mapping[str, Any]] = []
        self._operation_observer_overhead_ns = 0
        self._execution_guard: Callable[[ExecutionGuardBoundaryV1], None] | None = None
        self._guard_termination_scope: _GuardTerminationScope | None = None
        self._guard_brake_state: Literal[
            "UNBOUND", "READY", "BRAKING", "INCOMPLETE", "COMPLETE"
        ] = "UNBOUND"
        self._guard_close_lock = threading.Condition()
        self._guard_writer: tuple[int, int] | None = None
        self._guard_writer_generation = 0
        self._guard_pending_error: BaseException | None = None
        self._guard_last_stop_error: BaseException | None = None
        self._guard_context_ended = False
        self._guard_last_error: BaseException | None = None
        self._execution_guard_used = False
        self._execution_guard_closed = False
        self._execution_guard_thread: int | None = None
        self._in_execution_guard_callback = False
        self._guard_stop_context = threading.local()
        self._guard_observer_failure: BaseException | None = None
        self._execution_guard_events: list[dict[str, Any]] = []
        self._execution_guard_event_limit = 1024
        self._step_capture_used = False
        self._step_capture_active = False
        self._step_capture_limit = 0
        self._step_capture_count = 0
        self._step_capture_observer: Callable[[BackendOperationBoundary], None] | None = None

    @property
    def execution_guard_events(self) -> tuple[Mapping[str, Any], ...]:
        return tuple(_operation_detach(row) for row in self._execution_guard_events)

    @contextmanager
    def enforce_execution_guard(
        self,
        callback: Callable[[ExecutionGuardBoundaryV1], None],
        *,
        event_limit: int = 1024,
        termination_scope: _GuardTerminationScope | None = None,
    ) -> Iterator[None]:
        """Install one synchronous guard for this backend's final execution session."""
        self._require_not_in_observer_callback()
        self._require_loaded()
        if type(event_limit) is not int or not 1024 <= event_limit <= 500_000:
            raise ValueError("exact guard event limit in [1024, 500000] required")
        if self._execution_guard_used:
            raise RuntimeError("execution guard session already used or closed")
        if not self._episode_id or not callable(callback):
            raise ValueError("reset episode and callable execution guard required")
        if getattr(callback, "bound_backend", self) is not self:
            raise RuntimeError("execution guard belongs to another backend")
        if termination_scope is not None and not callable(termination_scope):
            raise TypeError("guard termination scope must be callable")
        self._execution_guard_used = True
        self._execution_guard_event_limit = event_limit
        self._execution_guard_thread = threading.get_ident()
        self._execution_guard = callback
        self._guard_termination_scope = termination_scope
        if termination_scope is not None:
            self._guard_brake_state = "READY"
        try:
            yield
        except BaseException as error:
            try:
                self.finish_guard_stop(error)
            except BaseException as cleanup_error:
                BaseException.add_note(
                    error, "guard teardown: " + _operation_error_text(cleanup_error)
                )
            raise
        else:
            self.finish_guard_stop()
        finally:
            with self._guard_close_lock:
                self._guard_context_ended = True
                if self.guard_stop_settled:
                    self._execution_guard = None
                    self._guard_last_error = None

    @property
    def guard_stop_settled(self) -> bool:
        """The bound brake and its source callbacks have finished for this episode."""
        with self._guard_close_lock:
            return (
                self._guard_brake_state in {"UNBOUND", "COMPLETE"} and self._guard_writer is None
            )

    def finish_guard_stop(self, cause: BaseException | None = None) -> None:
        """Join any bound writer, or perform one real brake before releasing its resources."""
        if self._execution_guard_used:
            with self._guard_close_lock:
                if self._guard_writer is None:
                    self._require_not_in_observer_callback()
            stop_error = self._close_execution_guard(cause, phase="body", finishing=True)
            if cause is None and not self.guard_stop_settled:
                if stop_error is not None:
                    raise stop_error
                raise RuntimeError("guard emergency stop is still incomplete during teardown")

    @contextmanager
    def capture_each_physics_step(self, *, max_captures: int) -> Iterator[None]:
        """One owner-thread sampler; render after each effect, never advance physics."""
        self._require_not_in_observer_callback()
        self._require_loaded()
        if type(max_captures) is not int or not 1 <= max_captures <= 32768:
            raise ValueError("exact per-step capture limit in [1, 32768] required")
        if (
            self._step_capture_used
            or self._execution_guard is None
            or self._execution_guard_closed
            or threading.get_ident() != self._execution_guard_thread
            or self._operation_observer is None
        ):
            raise RuntimeError("unused sampler, active owner-thread guard and recorder required")
        self._step_capture_used = self._step_capture_active = True
        self._step_capture_limit = max_captures
        self._step_capture_observer = self._operation_observer
        try:
            with self._execution_failure_scope():
                yield
        finally:
            self._step_capture_active = False

    def _check_step_capture(self) -> None:
        if not self._step_capture_active:
            return
        if (
            self._operation_observer is not self._step_capture_observer
            or threading.get_ident() != self._execution_guard_thread
        ):
            raise RuntimeError("original per-step recorder or owner thread changed")
        if self._step_capture_count >= self._step_capture_limit:
            raise RuntimeError("registered per-step capture limit exhausted")

    def _capture_completed_physics_step(self) -> None:
        if not self._step_capture_active:
            return
        self._check_step_capture()
        # Allocate before rendering so a partial/failed acquisition consumes its slot.
        self._step_capture_count += 1
        self._check_execution_guard("CAPTURE", "BEFORE")
        self.capture_sensor_frame_with_instances()
        self._check_execution_guard("CAPTURE", "AFTER")

    @contextmanager
    def _execution_failure_scope(self, *, safe: bool = False) -> Iterator[None]:
        try:
            yield
        except BaseException as error:
            if self._execution_guard_used and not safe:
                self._close_execution_guard(error)
            raise

    def _remember_guard_observer_failure(self, error: BaseException) -> None:
        if (
            self._execution_guard is not None
            and not self._execution_guard_closed
            and self._guard_observer_failure is None
        ):
            self._guard_observer_failure = error

    def _raise_guard_observer_failure(self) -> None:
        if self._guard_observer_failure is not None and not self._execution_guard_closed:
            raise self._guard_observer_failure

    def _guard_failure_record(self, error: BaseException) -> dict[str, Any]:
        row: dict[str, Any] = {
            "kind": "FAILURE",
            "physics_step": self._total_physics_steps,
            "error_type": type(error).__name__,
            "error": _operation_error_text(error),
        }
        try:
            row["physics_state"] = self.current_physics_observation()
            row["command_records"] = self.command_records
        except BaseException as snapshot_error:
            row["snapshot_error_type"] = type(snapshot_error).__name__
            row["snapshot_error"] = _operation_error_text(snapshot_error)
        return row

    def _append_guard_closure(self, row: dict[str, Any]) -> None:
        if len(self._execution_guard_events) < self._execution_guard_event_limit:
            self._execution_guard_events.append(row)
        else:
            tail = self._execution_guard_events[-1]
            if "closure" not in tail:
                tail["closure"] = row
            else:
                # Retain the first terminal and subsequent fault even at the ledger limit.
                nested = tail["closure"]
                nested.setdefault("subsequent_failure", row)
                nested["subsequent_failure_count"] = nested.get("subsequent_failure_count", 0) + 1

    def _claim_guard_writer_locked(self) -> tuple[int, int]:
        assert self._guard_writer is None
        self._guard_writer_generation += 1
        self._guard_writer = (threading.get_ident(), self._guard_writer_generation)
        return self._guard_writer

    def _release_guard_writer_locked(self, writer: tuple[int, int]) -> None:
        assert self._guard_writer == writer
        self._guard_writer = None
        self._guard_close_lock.notify_all()

    def _close_execution_guard(
        self, primary: BaseException | None, *, phase: str = "backend", explicit: bool = False,
        finishing: bool = False,
    ) -> BaseException | None:
        meter = getattr(self, "_training_slot_meter", None)
        if meter is not None:
            meter.stop("training execution guard closed")
        with self._guard_close_lock:
            bound = self._guard_brake_state != "UNBOUND"
            if self._guard_writer is not None and finishing:
                if self._guard_writer[0] == threading.get_ident() or not (
                    self._guard_close_lock.wait_for(
                        lambda: self._guard_writer is None, timeout=_GUARD_FINISH_TIMEOUT_S
                    )
                ):
                    raise RuntimeError("guard emergency stop is still in progress during teardown")
            if self._guard_writer is not None:
                busy = RuntimeError("guard emergency stop is already in progress")
                if explicit and primary is None:
                    raise busy
                # A dedicated protective hold has reserved the writer. Its owner will brake
                # for the first failing backend operation as soon as that hold returns.
                if self._guard_brake_state == "READY" and self._guard_pending_error is None:
                    self._guard_pending_error = primary
                return busy
            first = not self._execution_guard_closed
            if first and self._guard_pending_error is not None:
                primary, phase = self._guard_pending_error, "backend"
                self._guard_pending_error = None
            start_brake = first or (
                (explicit or finishing) and self._guard_brake_state == "INCOMPLETE"
            )
            later_fault = (
                not start_brake and bound and not self._guard_context_ended and primary is not None
                and phase in {"body", "controller"} and primary is not self._guard_last_error
            )
            if not start_brake and not later_fault:
                return None
            writer = self._claim_guard_writer_locked() if bound else None
            if start_brake:
                self._execution_guard_closed = True
                if bound:
                    self._guard_brake_state = "BRAKING"
            if bound and primary is not None:
                self._guard_last_error = primary
            row: dict[str, Any] = {"kind": "CLOSING", "physics_step": self._total_physics_steps}
            if first or later_fault:
                self._append_guard_closure(row)
        # Exception text and physical snapshots may themselves invoke callbacks.
        if primary is not None:
            row.update(self._guard_failure_record(primary))
            if bound:
                row["phase"] = phase
        if later_fault:
            with self._guard_close_lock:
                assert writer is not None
                self._release_guard_writer_locked(writer)
            return None
        failure = primary
        stop_error = None

        def remember_error(phase: str, error: BaseException) -> None:
            nonlocal failure
            if failure is None:
                failure = error
                if bound:
                    row.update(self._guard_failure_record(error), phase=phase)
                    with self._guard_close_lock:
                        self._guard_last_error = error
            row[phase + "_error_type"] = type(error).__name__
            row[phase + "_error"] = _operation_error_text(error)

        scope = ExitStack()
        if self._guard_termination_scope is not None:
            try:
                self._in_execution_guard_callback = True
                scope.enter_context(self._guard_termination_scope(primary))
            except BaseException as error:
                remember_error("termination_entry", error)
            finally:
                self._in_execution_guard_callback = False
        self._guard_stop_context.held = False
        self._guard_stop_context.control_written = False
        try:
            if explicit:
                self._perform_emergency_stop()
            else:
                self._guard_stop_context.enter_stop = True
                self.emergency_stop()
        except BaseException as error:
            stop_error = error
            remember_error("stop", error)
        finally:
            self._guard_stop_context.enter_stop = False
        braked = self._guard_stop_context.held and self._guard_stop_context.control_written
        if bound and not braked and stop_error is None:
            stop_error = RuntimeError("guard brake did not complete its hold and control write")
            remember_error("stop", stop_error)
        if self._guard_termination_scope is not None:
            try:
                self._in_execution_guard_callback = True
                if failure is None:
                    scope.__exit__(None, None, None)
                else:
                    scope.__exit__(type(failure), failure, failure.__traceback__)
            except BaseException as error:
                remember_error("termination_exit", error)
            finally:
                self._in_execution_guard_callback = False
        with self._guard_close_lock:
            if bound:
                self._guard_last_stop_error = stop_error
                if braked:
                    self._guard_brake_state = "COMPLETE"
                    self._guard_termination_scope = None
                    if self._guard_context_ended:
                        self._execution_guard = None
                        self._guard_last_error = None
                else:
                    self._guard_brake_state = "INCOMPLETE"
            if row["kind"] == "CLOSING":
                row["kind"] = "CLOSED"
            if not first and failure is not None:
                self._append_guard_closure(row)
            if writer is not None:
                self._release_guard_writer_locked(writer)
        if primary is None and failure is not None:
            raise failure
        return stop_error

    @timed_call("guard")
    def _check_execution_guard(self, kind: str, phase: str) -> None:
        if not self._execution_guard_used:
            return
        if (
            self._execution_guard_closed or self._guard_pending_error is not None
            or self._execution_guard is None
        ):
            raise RuntimeError("execution guard session is closed")
        if threading.get_ident() != self._execution_guard_thread:
            raise RuntimeError("execution guard belongs to another thread")
        if len(self._execution_guard_events) >= self._execution_guard_event_limit - 1:
            raise RuntimeError("execution guard event limit exceeded")
        boundary = ExecutionGuardBoundaryV1(
            kind,
            phase,
            self._episode_id or "",
            self._total_physics_steps,
            self._operation_sequence if self._operation_observer is not None else None,
        )
        row: dict[str, Any] = asdict(boundary)
        row["sequence"] = len(self._execution_guard_events) + 1
        self._execution_guard_events.append(row)
        self._in_execution_guard_callback = True
        try:
            self._execution_guard(boundary)
            self._in_execution_guard_callback = False
            self._raise_guard_observer_failure()
            row["outcome"] = "ALLOWED"
        except BaseException as error:
            row.update(outcome="REJECTED", error_type=type(error).__name__)
            row["error"] = _operation_error_text(error)
            raise
        finally:
            self._in_execution_guard_callback = False

    def _require_guard_lifecycle_mutable(self) -> None:
        if self._execution_guard_used:
            error = RuntimeError("guarded backend lifecycle cannot be reset or reinitialized")
            self._close_execution_guard(error)
            raise error

    @property
    def operation_ledger(self) -> tuple[Mapping[str, Any], ...]:
        return tuple(_operation_detach(row) for row in self._operation_ledger)

    @property
    def operation_observer_failures(self) -> tuple[Mapping[str, Any], ...]:
        return tuple(_operation_detach(row) for row in self._operation_observer_failures)

    @property
    def operation_observer_overhead_ns(self) -> int:
        return self._operation_observer_overhead_ns

    @contextmanager
    def observe_operation_boundaries(
        self, callback: Callable[[BackendOperationBoundary], None]
    ) -> Iterator[None]:
        """Independent readonly hook; failures retain source and never block stop.

        Legacy step/actuator callbacks keep their original registration/lifetime.
        The new allocation/failure ledger persists after closing this context.
        """
        self._require_not_in_observer_callback()
        if self._execution_guard_closed:
            raise RuntimeError("execution guard session is closed")
        self._require_loaded()
        if self._operation_observer is not None:
            raise RuntimeError("an operation boundary observer is already active")
        if not callable(callback):
            raise TypeError("operation observer must be callable")
        self._operation_sequence = 0
        self._operation_ledger = []
        self._operation_observer_failures = []
        self._operation_observer_overhead_ns = 0
        self._operation_observer = callback
        try:
            yield
        finally:
            if self._operation_observer is callback:
                self._operation_observer = None

    def _operation_camera_state(self) -> dict[str, Any]:
        assert self._data is not None
        return {
            "sim_time_s": float(self._data.time),
            **{
                name: tuple(float(value) for value in getattr(self._data, name))
                for name in ("qpos", "qvel", "act", "ctrl")
            },
        }

    def _operation_result(self, kind: str, returned: Any, command_start: int) -> dict[str, Any]:
        if kind == "CONTROL":
            return {"control_state": self._build_actuator_observation()}
        if kind == "CAPTURE":
            frame, ids, labels, hashes = returned
            return {
                "sensor_frame": frame,
                "instance_ids": ids,
                "instance_labels": {str(key): value for key, value in labels.items()},
                "pass_state_hashes": hashes,
            }
        result: dict[str, Any] = {"physics_state": self.current_physics_observation()}
        if kind == "RESET":
            assert self._config is not None and self._data is not None
            result.update(
                initial_controller_targets={
                    "joints_rad": tuple(float(value) for value in self._target_positions),
                    "fingers_m": tuple(float(value) for value in self._data.ctrl[7:9]),
                },
                physics_dt_s=self._config.physics_dt_s,
                actuator_delay_steps=self._actuator_delay_steps,
            )
        if kind == "COMMAND":
            result["command_records"] = deepcopy(self._command_records[command_start:])
        return result

    def _emit_operation_source(
        self,
        operation_id: int,
        kind: str,
        phase: str,
        parameters: Mapping[str, Any],
        result: Any,
        error: BaseException | None,
    ) -> None:
        callback = self._operation_observer
        row = {
            "operation_id": operation_id,
            "kind": kind,
            "phase": phase,
            "episode_id": self._episode_id,
            "physics_step": self._total_physics_steps,
            "error_type": None if error is None else type(error).__name__,
            "error": None if error is None else _operation_error_text(error),
        }
        self._operation_ledger.append(_operation_detach(row))
        started = monotonic_ns()
        try:
            with timed("detach"):
                event = BackendOperationBoundary(
                    operation_id,
                    cast(Literal["RESET", "CONTROL", "PHYSICS", "COMMAND", "CAPTURE"], kind),
                    cast(Literal["BEGIN", "END"], phase),
                    self._episode_id,
                    self._total_physics_steps,
                    self.get_sim_time() if self._data is not None else None,
                    parameters,
                    result,
                    cast(str | None, row["error_type"]),
                    cast(str | None, row["error"]),
                )
            self._in_observer_callback = True
            if callback is not None:
                callback(event)
        except BaseException as observer_error:
            self._operation_observer_failures.append(
                _operation_detach(
                    {
                        **row,
                        "observer_error_type": type(observer_error).__name__,
                        "observer_error": _operation_error_text(observer_error),
                    }
                )
            )
            self._remember_guard_observer_failure(observer_error)
        finally:
            self._in_observer_callback = False
            self._operation_observer_overhead_ns += monotonic_ns() - started

    @contextmanager
    def _operation_source(
        self, kind: str, parameters: Mapping[str, Any]
    ) -> Iterator[dict[str, Any]]:
        self._operation_sequence += 1
        number = self._operation_sequence
        command_start = len(self._command_records)
        source: dict[str, Any] = {}
        parameters = dict(parameters)
        if kind == "CAPTURE":
            try:
                parameters["camera_state"] = self._operation_camera_state()
                parameters["physics_state"] = self.current_physics_observation()
            except BaseException as source_error:
                self._operation_observer_failures.append(
                    _operation_detach(
                        {
                            "operation_id": number,
                            "kind": kind,
                            "phase": "BEGIN",
                            "observer_error_type": type(source_error).__name__,
                            "observer_error": _operation_error_text(source_error),
                        }
                    )
                )
                self._remember_guard_observer_failure(source_error)
        self._emit_operation_source(number, kind, "BEGIN", parameters, None, None)
        error: BaseException | None = None
        try:
            yield source
        except BaseException as operation_error:
            error = operation_error
            raise
        finally:
            result = None
            try:
                if error is None:
                    result = self._operation_result(kind, source.get("returned"), command_start)
                elif kind == "COMMAND":
                    result = {"command_records": deepcopy(self._command_records[command_start:])}
            except BaseException as source_error:
                self._operation_observer_failures.append(
                    _operation_detach(
                        {
                            "operation_id": number,
                            "kind": kind,
                            "phase": "END",
                            "observer_error_type": type(source_error).__name__,
                            "observer_error": _operation_error_text(source_error),
                        }
                    )
                )
                self._remember_guard_observer_failure(source_error)
            self._emit_operation_source(number, kind, "END", parameters, result, error)

    @property
    def fault_records(self) -> list[dict[str, object]]:
        """Offline injection evidence; never passed to the online policy."""
        return [dict(row) for row in self._fault_records]

    @property
    def total_physics_steps(self) -> int:
        return self._total_physics_steps

    @property
    def estop_engaged(self) -> bool:
        return self._estop_engaged

    @property
    def command_records(self) -> list[dict[str, object]]:
        return deepcopy(self._command_records)

    @property
    def next_command_sequence(self) -> int:
        return len(self._command_records) + 1

    @property
    def model_parameter_evidence(self) -> dict[str, object]:
        physics_dt_s = self._config.physics_dt_s if self._config is not None else 0.0
        return {
            "compiler": "MuJoCo.MjSpec"
            if self._model_parameters
            else "MjModel.from_xml_string"
            if self._mjspec_xml_sha256
            else "MjModel.from_xml_path",
            "spec_xml_sha256": self._mjspec_xml_sha256,
            "parameters": [dict(item) for item in self._model_parameter_evidence],
            "runtime": {
                "sensor_noise_std_m": self._sensor_noise_std_m,
                "actuator_delay_requested_ms": self._model_parameters.get("actuator_delay_ms", 0.0),
                "actuator_delay_steps": self._actuator_delay_steps,
                "actuator_delay_applied_ms": self._actuator_delay_steps * physics_dt_s * 1_000.0,
            },
        }

    def initialize(
        self,
        config: SimulatorConfig,
        *,
        model_parameters: Mapping[str, float] | None = None,
        model_xml: str | None = None,
    ) -> None:
        self._require_not_in_observer_callback()
        self._require_guard_lifecycle_mutable()
        if find_spec("mujoco") is None:
            raise RuntimeError(
                "MuJoCo is not installed. Install with python -m pip install -e '.[sim-mujoco]'"
            )
        import mujoco

        model_path = Path(config.model_path)
        if not model_path.exists():
            raise FileNotFoundError(model_path)
        self._mujoco = mujoco
        self._model_parameters = {
            str(name): float(value) for name, value in (model_parameters or {}).items()
        }
        if model_xml is not None and self._model_parameters:
            raise ValueError("model_xml and model_parameters are mutually exclusive")
        if model_xml is not None:
            self._model = mujoco.MjModel.from_xml_string(model_xml)
            self._mjspec_xml_sha256 = hashlib.sha256(model_xml.encode("utf-8")).hexdigest()
            self._model_parameter_evidence = []
        elif self._model_parameters:
            build = compile_randomized_mjspec_model(
                mujoco,
                model_path=model_path,
                parameters=self._model_parameters,
            )
            self._model = build.model
            self._mjspec_xml_sha256 = build.spec_xml_sha256
            self._model_parameter_evidence = [item.to_jsonable() for item in build.evidence]
        else:
            self._model = mujoco.MjModel.from_xml_path(str(model_path))
            self._mjspec_xml_sha256 = ""
            self._model_parameter_evidence = []
        self._model.opt.timestep = config.physics_dt_s
        self._data = mujoco.MjData(self._model)
        self._config = config
        self._step_observer = None
        self._actuator_observer = None
        arm_pairs = tuple(
            (
                first_name,
                second_name,
                self._model.geom(first_name).id,
                self._model.geom(second_name).id,
            )
            for index, first_name in enumerate(_SELF_COLLISION_ARM_GEOMS)
            for second_name in _SELF_COLLISION_ARM_GEOMS[index + 2 :]
        )
        finger_arm_pairs = tuple(
            (
                arm_name,
                finger_name,
                self._model.geom(arm_name).id,
                self._model.geom(finger_name).id,
            )
            for arm_name in _SELF_COLLISION_ARM_GEOMS[:6]
            for finger_name in _SELF_COLLISION_FINGER_GEOMS
        )
        self._self_collision_geom_pairs = arm_pairs + finger_arm_pairs
        self._sensor_noise_std_m = max(
            0.0, self._model_parameters.get("camera_depth_noise_m", 0.001)
        )
        delay_ms = max(0.0, self._model_parameters.get("actuator_delay_ms", 0.0))
        self._actuator_delay_steps = int(round(delay_ms / 1000.0 / config.physics_dt_s))

    @_observed_operation("RESET")
    @metered("reset")
    def reset(self, scenario: PhysicalScenarioConfig) -> None:
        self._require_not_in_observer_callback()
        self._require_guard_lifecycle_mutable()
        self._require_loaded()
        assert self._mujoco is not None and self._model is not None and self._data is not None
        self._scenario = scenario
        self._step_observer = None
        self._actuator_observer = None
        self._episode_id = uuid4().hex
        self._rng = np.random.default_rng(scenario.seed)
        self._mujoco.mj_resetData(self._model, self._data)
        self._target_positions = np.zeros(7, dtype=float)
        assert self._config is not None
        if self._config.render_rgb or self._config.render_depth:
            # Initial observation pose keeps the workspace visible to the overhead camera.
            joint = self._model.joint("joint1")
            self._data.qpos[joint.qposadr[0]] = -0.8
            self._target_positions[0] = -0.8
        self._estop_engaged = False
        self._gripper_open = True
        self._total_physics_steps = 0
        self._target_motion = None
        self._fault_records = []
        self._last_contacts = []
        self._command_records = []
        self._pending_joint_targets = []
        if scenario.object_yaw_rad == 0.0:
            self._set_free_body_pose("object", scenario.object_pose)
        else:
            self._set_free_body_pose(
                "object", scenario.object_pose, yaw_rad=scenario.object_yaw_rad
            )
        for finger_name in ("finger_left_joint", "finger_right_joint"):
            finger_id = self._model.joint(finger_name).id
            self._data.qpos[self._model.jnt_qposadr[finger_id]] = 0.04
        self._data.ctrl[7:9] = GRIPPER_OPEN_TARGET_M
        self._set_body_mass("object", scenario.object_mass_kg)
        self._set_geom_friction("object_geom", scenario.friction_coefficient)
        self._mujoco.mj_forward(self._model, self._data)
        self._update_sensor_frame()

    @_guarded_step
    def step(self, steps: int = 1) -> SimulationStepResult:
        self._require_not_in_observer_callback()
        self._require_loaded()
        self._check_step_capture()
        assert self._mujoco is not None and self._model is not None and self._data is not None
        if steps < 1:
            raise ValueError("steps must be positive")
        observer = self._step_observer
        executed = 0
        if self._operation_observer is not None:
            for _ in range(steps):
                self._check_step_capture()
                self._apply_control()
                self._emit_actuator_observation()
                self._advance_observed_physics_step()
                executed += 1
                if observer is not None:
                    self._notify_physics_observer(observer)
                self._capture_completed_physics_step()
        elif observer is None:
            for _ in range(steps):
                # Emergency stop blocks new commands but actively holds joints.
                self._apply_control()
                self._emit_actuator_observation()
                self._advance_unobserved_physics_step()
                executed += 1
            self._last_contacts = self._read_contacts()
        else:
            for _ in range(steps):
                self._apply_control()
                self._emit_actuator_observation()
                self._advance_unobserved_physics_step()
                executed += 1
                self._last_contacts = self._read_contacts()
                self._notify_physics_observer(observer)
        self._update_sensor_frame()
        return SimulationStepResult(
            sim_time_s=self.get_sim_time(),
            physics_steps=executed,
            contacts=list(self._last_contacts),
            sensor_frame=self._sensor_frame,
        )

    def _notify_physics_observer(self, observer: Callable[[PhysicsStepObservation], None]) -> None:
        snapshot = self._build_physics_observation(self._last_contacts)
        try:
            self._in_observer_callback = True
            try:
                observer(snapshot)
            finally:
                self._in_observer_callback = False
            if self._after_step_capture is not None:
                self._capture_callback_thread = threading.get_ident()
                try:
                    self._after_step_capture()
                finally:
                    self._capture_callback_thread = None
        except BaseException:
            self._step_observer = None
            self._after_step_capture = None
            raise

    @metered("physics")
    def _advance_unobserved_physics_step(self) -> None:
        self._require_not_in_observer_callback()
        assert self._mujoco is not None and self._model is not None and self._data is not None
        self._check_execution_guard("PHYSICS", "BEFORE")
        with timed("mj_step"):
            self._mujoco.mj_step(self._model, self._data)
        self._total_physics_steps += 1
        self._check_execution_guard("PHYSICS", "AFTER")

    @_observed_operation("PHYSICS")
    def _advance_observed_physics_step(self) -> None:
        self._advance_unobserved_physics_step()
        self._last_contacts = self._read_contacts()

    def shutdown(self) -> None:
        if self._guard_brake_state != "UNBOUND":
            if self._data is None:
                return
            if threading.get_ident() != self._execution_guard_thread:
                raise RuntimeError("guarded backend shutdown requires the owner thread")
        else:
            self._require_not_in_observer_callback()
        self.finish_guard_stop()
        self._step_observer = None
        self._actuator_observer = None
        if self._camera is not None:
            self._camera.close()
            self._camera = None
        self._data = None
        self._model = None
        self._mujoco = None
        self._episode_id = None
        self._self_collision_geom_pairs = ()

    def get_sim_time(self) -> float:
        self._require_loaded()
        assert self._data is not None
        return float(self._data.time)

    def get_joint_state(self) -> JointStateSnapshot:
        self._require_loaded()
        assert self._data is not None
        positions = [float(value) for value in self._data.qpos[:7]]
        velocities = [float(value) for value in self._data.qvel[:7]]
        efforts = [float(value) for value in self._data.ctrl[:7]]
        return JointStateSnapshot(
            names=list(self._joint_names),
            positions=positions,
            velocities=velocities,
            efforts=efforts,
            sim_time_s=self.get_sim_time(),
        )

    def get_tcp_pose(self) -> Pose:
        self._require_loaded()
        assert self._model is not None and self._data is not None
        site_id = self._model.site("tcp").id
        pos = self._data.site_xpos[site_id]
        return Pose(x=float(pos[0]), y=float(pos[1]), z=float(pos[2]))

    def get_contacts(self) -> list[ContactSnapshot]:
        return list(self._last_contacts)

    def current_physics_observation(self) -> PhysicsStepObservation:
        """Read step 0 or the current step without advancing physics."""
        self._require_loaded()
        if self._episode_id is None:
            raise RuntimeError("MuJoCo scenario is not reset")
        return self._build_physics_observation(self._read_contacts())

    @contextmanager
    def observe_physics_steps(
        self, callback: Callable[[PhysicsStepObservation], None], *,
        after_step_capture: Callable[[], None] | None = None,
    ) -> Iterator[None]:
        """Observe every mj_step for one episode; never retain a step history."""
        self._require_not_in_observer_callback()
        if self._execution_guard_closed:
            raise RuntimeError("execution guard session is closed")
        self._require_loaded()
        if self._episode_id is None:
            raise RuntimeError("MuJoCo scenario is not reset")
        if self._step_observer is not None:
            raise RuntimeError("a physics step observer is already active")
        self._step_observer = callback
        self._after_step_capture = after_step_capture
        try:
            yield
        finally:
            if self._step_observer is callback:
                self._step_observer = None
                self._after_step_capture = None

    def get_sensor_frame(self) -> SensorFrame:
        return self._sensor_frame

    def get_joint_command_state(self) -> JointCommandState:
        """Resume a held target, including a target still in the delay queue."""
        self._require_loaded()
        rows = []
        for row in reversed(self._command_records):
            if row["accepted"] and row["type"] in {"joint_target", "hold_current_joints"}:
                rows.append(row)
                if len(rows) == 2:
                    break
        if not rows:
            return JointCommandState(
                tuple(float(v) for v in self._target_positions), (0.0,) * 7, self.get_sim_time(),
            )
        last = rows[0]
        positions = np.asarray(last["applied_target_positions_rad"], dtype=float)
        velocity = np.zeros(7)
        timestamp = float(cast(float, last["sim_time_s"]))
        if last["type"] == "joint_target" and len(rows) > 1:
            previous = np.asarray(rows[1]["applied_target_positions_rad"], dtype=float)
            dt = timestamp - float(cast(float, rows[1]["sim_time_s"]))
            if dt > 0:
                velocity = (positions - previous) / dt
            elif not np.array_equal(positions, previous):
                raise ValueError("joint command handoff has conflicting targets at one time")
        return JointCommandState(
            tuple(positions), tuple(velocity), timestamp, last["type"] == "joint_target",
        )

    @contextmanager
    def observe_actuator_steps(
        self, callback: Callable[[ActuatorStepObservation], None]
    ) -> Iterator[None]:
        """旁路读取每次真实mj_step之前的控制值，不持有逐步历史。"""
        self._require_not_in_observer_callback()
        if self._execution_guard_closed:
            raise RuntimeError("execution guard session is closed")
        self._require_loaded()
        if self._episode_id is None:
            raise RuntimeError("MuJoCo scenario is not reset")
        if self._actuator_observer is not None:
            raise RuntimeError("an actuator observer is already active")
        self._actuator_observer = callback
        try:
            yield
        finally:
            if self._actuator_observer is callback:
                self._actuator_observer = None

    def _emit_actuator_observation(self) -> None:
        callback = self._actuator_observer
        if callback is None:
            return
        assert self._data is not None and self._model is not None and self._episode_id
        row = self._build_actuator_observation()
        self._in_observer_callback = True
        try:
            callback(row)
        except BaseException:
            self._actuator_observer = None
            raise
        finally:
            self._in_observer_callback = False

    def _build_actuator_observation(self) -> ActuatorStepObservation:
        assert self._data is not None and self._model is not None and self._episode_id
        return ActuatorStepObservation(
            episode_id=self._episode_id,
            physics_step=self._total_physics_steps + 1,
            sim_time_s=float(self._data.time),
            applied_joint_targets_rad=tuple(float(v) for v in self._target_positions),
            pre_joint_positions_rad=tuple(float(v) for v in self._data.qpos[:7]),
            pre_gravity_bias_nm=tuple(float(v) for v in self._data.qfrc_bias[:7]),
            control_rad=tuple(float(v) for v in self._data.ctrl[:7]),
            finger_control_targets_m=tuple(float(v) for v in self._data.ctrl[7:9]),
            actuator_gains=tuple(float(v) for v in self._model.actuator_gainprm[:7, 0]),
            actuator_ctrl_ranges=tuple(
                (float(v[0]), float(v[1])) for v in self._model.actuator_ctrlrange[:7]
            ),
        )

    @_observed_operation("CAPTURE")
    def capture_sensor_frame_with_instances(
        self,
    ) -> tuple[SensorFrame, tuple[int, ...], dict[int, str], tuple[str, ...]]:
        """Render a new frame without advancing physics or replacing the cached step frame."""
        self._require_loaded()
        if self._scenario is None or self._config is None:
            raise RuntimeError("MuJoCo scenario is not reset")
        if not (self._config.render_rgb and self._config.render_depth):
            raise RuntimeError("RGB-D rendering is not enabled")
        if self._camera is None:
            self._camera = MuJoCoRGBDCamera(
                self._mujoco,
                self._model,
                width=self._config.camera_width,
                depth_source=self._config.depth_source,
                height=self._config.camera_height,
            )
            if getattr(self, "_training_slot_meter", None) is not None:
                self._camera._training_slot_meter = self._training_slot_meter
        return self._camera.capture_with_instances(
            self._data,
            rng=self._rng,
            noise_std_m=self._sensor_noise_std_m,
            scene_id=self._scenario.scenario_id,
            episode_id=self._episode_id,
        )

    def capture_sensor_frame(self) -> SensorFrame:
        """Capture paired RGBD without segmentation or a physics step."""
        self._require_not_in_observer_callback()
        self._require_loaded()
        if self._config is None or self._scenario is None or not (
            self._config.render_rgb and self._config.render_depth
        ):
            raise RuntimeError("RGB-D rendering and an active episode are required")
        frame = cast(SensorFrame, self._capture_cached_observed()[0])
        if self._sensor_capture_on_demand:
            self._sensor_frame = frame
        return frame

    @contextmanager
    def sensor_capture_on_demand(self) -> Iterator[None]:
        """Let an explicit synchronous servo own captures on its sensor grid.

        Step returns the most recent owned frame; the servo must request a fresh
        paired capture at each visual deadline. Default step rendering resumes
        on exit. Frozen executions cannot enable this development optimization.
        """
        self._require_not_in_observer_callback()
        self._require_guard_lifecycle_mutable()
        self._require_loaded()
        if self._sensor_capture_on_demand:
            raise RuntimeError("on-demand sensor scope already active")
        self._sensor_capture_on_demand = True
        try:
            yield
        except BaseException:
            self._sensor_capture_on_demand = False
            raise
        else:
            self._sensor_capture_on_demand = False
            self._update_sensor_frame()

    @_observed_operation("COMMAND")
    def set_camera_position(
        self, position_m: tuple[float, float, float], *,
        look_at_m: tuple[float, float, float] | None = None,
    ) -> None:
        """Reposition the world-attached development camera, optionally aiming it.

        The next paired capture computes its own extrinsics/calibration hash.
        Guarded/frozen executions retain their existing configuration boundary.
        """
        self._require_not_in_observer_callback()
        self._require_guard_lifecycle_mutable()
        self._require_loaded()
        position = np.asarray(position_m, dtype=float)
        if position.shape != (3,) or not np.isfinite(position).all():
            raise ValueError("camera position must contain three finite metres")
        if not (-0.1 <= position[0] <= 0.8 and -0.5 <= position[1] <= 0.5
                and 0.6 <= position[2] <= 2.0):
            raise ValueError("camera position outside development workspace")
        assert self._model is not None and self._data is not None and self._mujoco is not None
        camera = self._model.camera("rgbd").id
        if self._model.cam_bodyid[camera] != 0 or self._model.cam_mode[camera] != 0:
            raise ValueError("camera must be fixed to world")
        quaternion = None
        if look_at_m is not None:
            aim = np.asarray(look_at_m, dtype=float)
            if aim.shape != (3,) or not np.isfinite(aim).all() or aim[2] >= position[2]:
                raise ValueError("camera look-at must be finite and below the camera")
            backward = position - aim
            backward /= np.linalg.norm(backward)
            right = np.cross([0.0, 1.0, 0.0], backward)
            right /= np.linalg.norm(right)
            up = np.cross(backward, right)
            quaternion = np.empty(4)
            self._mujoco.mju_mat2Quat(
                quaternion, np.column_stack((right, up, backward)).ravel(),
            )
        self._model.cam_pos[camera] = position
        if quaternion is not None:
            self._model.cam_quat[camera] = quaternion
        self._mujoco.mj_camlight(self._model, self._data)
        self._record_command(
            "camera_position", accepted=True, reason="development_camera_translation",
            position_m=position.tolist(),
            **({"look_at_m": list(look_at_m)} if look_at_m is not None else {}),
        )

    @_observed_operation("COMMAND")
    def apply_joint_targets(self, targets: JointCommand) -> None:
        meter = getattr(self, "_training_slot_meter", None)
        if meter is not None:
            meter.check_motion()
        self._require_not_in_observer_callback()
        if self._estop_engaged:
            self._record_command(
                "joint_target",
                accepted=False,
                reason="emergency_stop",
                target_positions_rad=list(targets.positions),
            )
            return
        if len(targets.positions) != 7:
            raise ValueError("Franka Panda profile requires exactly 7 joint targets")
        clipped = np.clip(np.array(targets.positions, dtype=float), -2.8, 2.8)
        if self._actuator_delay_steps:
            available_step = self._total_physics_steps + self._actuator_delay_steps
            self._pending_joint_targets.append((available_step, clipped))
            self._record_command(
                "joint_target",
                accepted=True,
                reason=f"queued_until_physics_step={available_step}",
                target_positions_rad=list(targets.positions),
                applied_target_positions_rad=clipped.tolist(),
            )
        else:
            self._target_positions = clipped
            self._record_command(
                "joint_target",
                accepted=True,
                reason="",
                target_positions_rad=list(targets.positions),
                applied_target_positions_rad=clipped.tolist(),
            )

    @_observed_operation("COMMAND")
    def apply_gripper_command(self, command: GripperCommand) -> None:
        meter = getattr(self, "_training_slot_meter", None)
        if meter is not None:
            meter.check_motion()
            if not command.open:
                meter.reject("gripper closure outside training prefix")
        self._require_not_in_observer_callback()
        if self._estop_engaged:
            self._record_command(
                "gripper", accepted=False, reason="emergency_stop", target_open=command.open
            )
            return
        self._gripper_open = command.open
        assert self._data is not None
        target = GRIPPER_OPEN_TARGET_M if command.open else 0.0
        if self._data.ctrl.shape[0] >= 9:
            self._data.ctrl[7] = target
            self._data.ctrl[8] = target
        self._record_command("gripper", accepted=True, reason="", target_open=command.open)

    def emergency_stop(self) -> None:
        self._require_not_in_observer_callback()
        if self._guard_brake_state != "UNBOUND":
            if not getattr(self._guard_stop_context, "enter_stop", False):
                self._close_execution_guard(None, explicit=True)
                return
            # Grant only the guard's own call. A public recursion during physical I/O is busy.
            self._guard_stop_context.enter_stop = False
        self._perform_emergency_stop()

    def stop_after_failure(self, cause: BaseException) -> BaseException | None:
        """Brake for a known controller failure without replacing its result or traceback."""
        self._require_not_in_observer_callback()
        if self._guard_brake_state != "UNBOUND":
            return self._close_execution_guard(cause, phase="controller", explicit=True)
        try:
            self.emergency_stop()
        except BaseException as stop_error:
            return stop_error
        return None

    def protect_motion_guard_failure(
        self, cause: BaseException,
    ) -> tuple[BaseException | None, BaseException | None]:
        """Apply the dedicated motion hold only while an open episode still needs it."""
        with self._guard_close_lock:
            state = self._guard_brake_state
            if self._guard_writer is not None:
                return None, RuntimeError("guard emergency stop is already in progress")
            if state == "COMPLETE":
                return None, None
            writer = self._claim_guard_writer_locked() if state == "READY" else None
            prior_stop_error = self._guard_last_stop_error
        if state == "INCOMPLETE":
            return None, self.stop_after_failure(cause) or prior_stop_error
        hold_error = None
        try:
            self.hold_current_joints()
        except BaseException as error:
            hold_error = error
        finally:
            if writer is not None:
                with self._guard_close_lock:
                    pending = self._guard_pending_error
                    self._release_guard_writer_locked(writer)
                if pending is not None:
                    self._close_execution_guard(pending)
        if hold_error is not None:
            return hold_error, self.stop_after_failure(cause)
        return None, None

    def _perform_emergency_stop(self) -> None:
        if self._execution_guard_used:
            self._execution_guard_closed = True
        self.hold_current_joints()
        if self._operation_observer is not None:
            self._emergency_stop_observed()
        else:
            self._estop_engaged = True
            self._record_command("emergency_stop", accepted=True, reason="")
            self._apply_stop_control()

    def _apply_stop_control(self) -> None:
        """Exempt only this thread's internal CONTROL call, never commands or physics."""
        previous = getattr(self._guard_stop_context, "control_active", False)
        self._guard_stop_context.control_active = True
        try:
            self._apply_control()
        finally:
            self._guard_stop_context.control_active = previous

    @_observed_operation("COMMAND")
    def _emergency_stop_observed(self) -> None:
        self._estop_engaged = True
        self._record_command("emergency_stop", accepted=True, reason="")
        self._apply_stop_control()

    @_observed_operation("COMMAND")
    def hold_current_joints(self) -> None:
        """Cancel queued arm motion and actively hold measured joints."""
        self._require_not_in_observer_callback()
        self._require_loaded()
        assert self._data is not None
        self._pending_joint_targets.clear()
        self._target_positions = np.array(self._data.qpos[:7], dtype=float)
        self._record_command(
            "hold_current_joints",
            accepted=True,
            reason="motion_terminated",
            target_positions_rad=self._target_positions.tolist(),
            applied_target_positions_rad=self._target_positions.tolist(),
        )
        if self._guard_brake_state == "BRAKING":
            self._guard_stop_context.held = True

    def inject_fault(self, fault: PhysicalFault) -> None:
        self._require_not_in_observer_callback()
        if fault.fault_type != PhysicalFaultType.EMERGENCY_STOP:
            self._require_guard_lifecycle_mutable()
        if fault.fault_type == PhysicalFaultType.EMERGENCY_STOP:
            self.emergency_stop()
        elif fault.fault_type == PhysicalFaultType.OBJECT_SLIP:
            self._set_geom_friction("object_geom", 0.05)
        elif fault.fault_type == PhysicalFaultType.PAYLOAD_MASS_VARIATION:
            mass = float(fault.parameters.get("object_mass_kg", 0.25))
            self._set_body_mass("object", mass)
        elif fault.fault_type == PhysicalFaultType.FRICTION_VARIATION:
            friction = float(fault.parameters.get("friction_coefficient", 0.2))
            self._set_geom_friction("object_geom", friction)
        elif fault.fault_type == PhysicalFaultType.TARGET_MOTION:
            speed = float(fault.parameters["speed_m_s"])
            duration = float(fault.parameters.get("duration_s", 5.0))
            direction = float(fault.parameters.get("direction_y", 1.0))
            if (
                not math.isfinite(speed + duration + direction)
                or not 0 <= speed <= 0.04
                or (duration <= 0 or direction not in (-1.0, 1.0))
            ):
                raise ValueError(
                    "target motion requires speed in [0,.04], duration>0, direction ±1"
                )
            self._target_motion = (speed, direction, self.get_sim_time() + duration)
            self._fault_records.append(
                {
                    "event": "TARGET_MOTION_STARTED",
                    "physics_step": self.total_physics_steps,
                    "sim_time_s": self.get_sim_time(),
                    "speed_m_s": speed,
                    "direction_y": direction,
                    "duration_s": duration,
                    "mechanism": "external horizontal force with velocity feedback; no pose writes",
                }
            )

    def _require_loaded(self) -> None:
        if self._model is None or self._data is None:
            raise RuntimeError("MuJoCo backend is not initialized")

    def _require_not_in_observer_callback(self, *, capture: bool = False) -> None:
        if self._in_execution_guard_callback:
            raise RuntimeError("execution guard callback cannot mutate or step the backend")
        if self._in_observer_callback:
            raise RuntimeError("observer callback cannot mutate or step the backend")
        owner = self._capture_callback_thread
        if owner is not None and (not capture or threading.get_ident() != owner):
            raise RuntimeError("post-step capture callback permits only owner-thread capture")

    def _build_physics_observation(self, contacts: list[ContactSnapshot]) -> PhysicsStepObservation:
        assert self._mujoco is not None and self._model is not None and self._data is not None
        assert self._episode_id is not None
        model = self._model
        data = self._data

        def xyz(values: Any) -> tuple[float, float, float]:
            return (float(values[0]), float(values[1]), float(values[2]))

        object_body_id = model.body("object").id
        object_geom_id = model.geom("object_geom").id
        region_geom_id = model.geom("target_region_geom").id
        table_geom_id = model.geom("table").id
        object_joint_id = model.joint("object_free").id
        object_dof_addr = int(model.jnt_dofadr[object_joint_id])
        object_half_extent = xyz(model.geom_size[object_geom_id])
        rotation = tuple(float(value) for value in data.geom_xmat[object_geom_id])
        object_geom_position = xyz(data.geom_xpos[object_geom_id])
        vertical_radius = sum(
            abs(rotation[6 + axis]) * object_half_extent[axis] for axis in range(3)
        )
        joint_ids = [model.joint(name).id for name in self._joint_names]
        finger_ids = [model.joint(name).id for name in ("finger_left_joint", "finger_right_joint")]
        finger_positions = tuple(
            float(data.qpos[model.jnt_qposadr[joint_id]]) for joint_id in finger_ids
        )
        return PhysicsStepObservation(
            episode_id=self._episode_id,
            physics_step=self._total_physics_steps,
            sim_time_s=float(data.time),
            object_position_m=xyz(data.xpos[object_body_id]),
            object_geom_position_m=object_geom_position,
            object_geom_rotation_row_major=rotation,
            object_half_extent_m=object_half_extent,
            object_bottom_z_m=object_geom_position[2] - vertical_radius,
            object_linear_velocity_m_s=xyz(data.qvel[object_dof_addr : object_dof_addr + 3]),
            object_angular_velocity_rad_s=xyz(data.qvel[object_dof_addr + 3 : object_dof_addr + 6]),
            region_center_m=xyz(data.geom_xpos[region_geom_id]),
            region_half_extent_m=xyz(model.geom_size[region_geom_id]),
            table_top_m=float(data.geom_xpos[table_geom_id][2] + model.geom_size[table_geom_id][2]),
            tcp_position_m=xyz(data.site_xpos[model.site("tcp").id]),
            gripper_open=min(finger_positions) >= 0.035,
            finger_positions_m=(finger_positions[0], finger_positions[1]),
            finger_velocities_m_s=(
                float(data.qvel[model.jnt_dofadr[finger_ids[0]]]),
                float(data.qvel[model.jnt_dofadr[finger_ids[1]]]),
            ),
            finger_ranges_m=(
                (
                    float(model.jnt_range[finger_ids[0], 0]),
                    float(model.jnt_range[finger_ids[0], 1]),
                ),
                (
                    float(model.jnt_range[finger_ids[1], 0]),
                    float(model.jnt_range[finger_ids[1], 1]),
                ),
            ),
            joint_positions_rad=tuple(
                float(data.qpos[model.jnt_qposadr[joint_id]]) for joint_id in joint_ids
            ),
            joint_velocities_rad_s=tuple(
                float(data.qvel[model.jnt_dofadr[joint_id]]) for joint_id in joint_ids
            ),
            joint_ranges_rad=tuple(
                (float(model.jnt_range[joint_id, 0]), float(model.jnt_range[joint_id, 1]))
                for joint_id in joint_ids
            ),
            contact_pairs=tuple((contact.geom1, contact.geom2) for contact in contacts),
            self_collision_distances_m=tuple(
                (
                    first_name,
                    second_name,
                    float(
                        self._mujoco.mj_geomDistance(
                            model, data, first_id, second_id, float("inf"), None
                        )
                    ),
                )
                for first_name, second_name, first_id, second_id in self._self_collision_geom_pairs
            ),
            estop_engaged=self._estop_engaged,
        )

    @_observed_operation("CONTROL")
    def _apply_control(self) -> None:
        meter = getattr(self, "_training_slot_meter", None)
        if meter is not None and not getattr(self._guard_stop_context, "control_active", False):
            meter.check_motion()
        assert self._data is not None and self._model is not None
        self._apply_target_motion()
        while (
            self._pending_joint_targets
            and self._pending_joint_targets[0][0] <= self._total_physics_steps
        ):
            _, self._target_positions = self._pending_joint_targets.pop(0)
        current = np.array(self._data.qpos[:7], dtype=float)
        error = self._target_positions - current
        control = current + np.clip(error, -0.10, 0.10)
        # Position actuators still drive every arm movement. Their command is
        # offset by the measured generalized gravity/Coriolis load so a slow
        # trajectory does not let this reference arm fold under its own weight.
        gains = self._model.actuator_gainprm[:7, 0]
        feedforward = self._data.qfrc_bias[:7] / gains
        self._data.ctrl[:7] = np.clip(
            control + feedforward,
            self._model.actuator_ctrlrange[:7, 0],
            self._model.actuator_ctrlrange[:7, 1],
        )
        if getattr(self._guard_stop_context, "control_active", False):
            self._guard_stop_context.control_written = True

    def _apply_target_motion(self) -> None:
        if self._target_motion is None:
            return
        assert self._model is not None and self._data is not None
        speed, direction, end_time = self._target_motion
        dof = self._model.joint("object_free").dofadr[0]
        body = self._model.body("object").id
        # This is an offline physical disturbance actuator, not robot control.
        finger_contact = any(
            "object_geom" in (c.geom1, c.geom2)
            and (
                "left_finger_geom" in (c.geom1, c.geom2)
                or "right_finger_geom" in (c.geom1, c.geom2)
            )
            for c in self._last_contacts
        )
        if self.get_sim_time() >= end_time or finger_contact:
            self._data.qfrc_applied[dof + 1] = 0
            self._target_motion = None
            self._fault_records.append(
                {
                    "event": "TARGET_MOTION_FINISHED",
                    "physics_step": self.total_physics_steps,
                    "sim_time_s": self.get_sim_time(),
                    "reason": "finger_contact" if finger_contact else "scheduled_end",
                }
            )
            return
        mass = self._model.body_mass[body]
        friction = self._model.geom("object_geom").friction[0]
        feedforward = direction * friction * mass * 9.81 if speed else 0.0
        self._data.qfrc_applied[dof + 1] = np.clip(
            feedforward + mass * (direction * speed - self._data.qvel[dof + 1]) / 0.02,
            -2.0,
            2.0,
        )

    def _set_free_body_pose(self, body_name: str, pose: Pose, *, yaw_rad: float = 0.0) -> None:
        assert self._model is not None and self._data is not None
        joint_id = self._model.joint(f"{body_name}_free").id
        qpos_addr = self._model.jnt_qposadr[joint_id]
        self._data.qpos[qpos_addr : qpos_addr + 3] = [pose.x, pose.y, pose.z]
        self._data.qpos[qpos_addr + 3 : qpos_addr + 7] = [
            math.cos(yaw_rad / 2), 0.0, 0.0, math.sin(yaw_rad / 2),
        ]

    def _set_body_mass(self, body_name: str, mass_kg: float) -> None:
        assert self._model is not None
        body_id = self._model.body(body_name).id
        self._model.body_mass[body_id] = max(0.001, mass_kg)

    def _set_geom_friction(self, geom_name: str, friction: float) -> None:
        assert self._model is not None
        geom_id = self._model.geom(geom_name).id
        self._model.geom_friction[geom_id][0] = max(0.01, friction)

    def _read_contacts(self) -> list[ContactSnapshot]:
        assert self._mujoco is not None and self._model is not None and self._data is not None
        contacts: list[ContactSnapshot] = []
        for index in range(int(self._data.ncon)):
            contact = self._data.contact[index]
            geom1 = self._mujoco.mj_id2name(
                self._model, self._mujoco.mjtObj.mjOBJ_GEOM, contact.geom1
            )
            geom2 = self._mujoco.mj_id2name(
                self._model, self._mujoco.mjtObj.mjOBJ_GEOM, contact.geom2
            )
            g1 = str(geom1 or f"geom_{contact.geom1}")
            g2 = str(geom2 or f"geom_{contact.geom2}")
            expected, illegal = _classify_contact_pair(g1, g2)
            impulse = float(np.linalg.norm(contact.frame[:3])) if contact.frame.size else 0.0
            contacts.append(
                ContactSnapshot(
                    geom1=g1,
                    geom2=g2,
                    impulse=impulse,
                    position=Pose(
                        x=float(contact.pos[0]),
                        y=float(contact.pos[1]),
                        z=float(contact.pos[2]),
                    ),
                    sim_time_s=self.get_sim_time(),
                    expected=expected,
                    illegal=illegal,
                )
            )
        return contacts

    def _update_sensor_frame(self) -> None:
        if self._sensor_capture_on_demand:
            return
        if self._config is not None and (self._config.render_rgb or self._config.render_depth):
            if self._operation_observer is not None:
                self._sensor_frame, _, _, _ = self._capture_cached_observed()
                return
            if self._camera is None:
                self._camera = MuJoCoRGBDCamera(
                    self._mujoco,
                    self._model,
                    width=self._config.camera_width,
                    depth_source=self._config.depth_source,
                    height=self._config.camera_height,
                )
                if getattr(self, "_training_slot_meter", None) is not None:
                    self._camera._training_slot_meter = self._training_slot_meter
            self._sensor_frame = self._camera.capture(
                self._data,
                rng=self._rng,
                noise_std_m=self._sensor_noise_std_m,
                scene_id=self._scenario.scenario_id if self._scenario else None,
                episode_id=self._episode_id,
            )
            return
        tcp = self.get_tcp_pose()
        noise = float(self._rng.normal(0.0, self._sensor_noise_std_m))
        self._sensor_frame = SensorFrame(
            frame_id="camera",
            sim_time_s=self.get_sim_time(),
            width=0,
            height=0,
            depth=(max(0.0, tcp.z + noise),),
            object_detections=[
                {
                    "object_id": "object",
                    "confidence": max(0.0, min(1.0, 0.98 - abs(noise) * 10.0)),
                    "pose": {"x": tcp.x + noise, "y": tcp.y - noise, "z": tcp.z},
                }
            ],
            latency_ms=abs(noise) * 1000.0,
            ground_truth_used_for_control=False,
        )

    @_observed_operation("CAPTURE")
    def _capture_cached_observed(
        self,
    ) -> tuple[SensorFrame, tuple[int, ...], dict[int, str], tuple[str, ...]]:
        if self._camera is None:
            assert self._config is not None
            self._camera = MuJoCoRGBDCamera(
                self._mujoco,
                self._model,
                width=self._config.camera_width,
                depth_source=self._config.depth_source,
                height=self._config.camera_height,
            )
            if getattr(self, "_training_slot_meter", None) is not None:
                self._camera._training_slot_meter = self._training_slot_meter
        return self._camera._capture(
            self._data,
            rng=self._rng,
            noise_std_m=self._sensor_noise_std_m,
            scene_id=self._scenario.scenario_id if self._scenario else None,
            episode_id=self._episode_id,
            include_instances=False,
        )

    def _record_command(
        self, command_type: str, *, accepted: bool, reason: str, **details: object
    ) -> None:
        self._command_records.append(
            {
                "type": command_type,
                "accepted": accepted,
                "reason": reason,
                "after_emergency_stop": self._estop_engaged and command_type != "emergency_stop",
                "sim_time_s": self.get_sim_time() if self._data is not None else 0.0,
                "episode_id": self._episode_id,
                "physics_step": self._total_physics_steps,
                "command_seq": len(self._command_records) + 1,
                **deepcopy(details),
            }
        )


def joint_targets_for_pose(pose: Pose) -> list[float]:
    """Small deterministic IK surrogate for the local MJCF arm.

    The command is still executed through MuJoCo actuators and physics steps; this
    maps task-space intent to reachable joint targets for the simple reference arm.
    """

    base = math.atan2(pose.y, max(0.05, pose.x))
    reach = min(0.6, math.hypot(pose.x, pose.y))
    shoulder = np.clip((0.45 - pose.z) * 1.6, -1.2, 1.2)
    elbow = np.clip((reach - 0.25) * 2.2, -1.0, 1.0)
    wrist = np.clip((pose.z - 0.25) * 1.5, -0.8, 0.8)
    return [
        float(base),
        float(shoulder),
        float(elbow),
        float(-shoulder / 2),
        float(wrist),
        0.2,
        0.0,
    ]
