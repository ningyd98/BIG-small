"""Bind the registered training brake to feedback and backend-accepted commands."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .training_discrete_brake import FEEDBACK_STEPS, RATE_HZ, AcceptedCommands, FeedbackBrake


def vector(value, width):
    selected = np.asarray(value, dtype=float)
    if selected.shape != (width,) or not np.isfinite(selected).all():
        raise ValueError("invalid training feedback or joint target vector")
    return selected


@dataclass(frozen=True)
class Feedback:
    tick: int
    step: int
    stamp: float
    frame_id: str
    target: np.ndarray
    tcp: np.ndarray


@dataclass(frozen=True)
class Request:
    tick: int
    step: int
    stamp: float
    sequence: int
    requested: np.ndarray
    terminal: bool


class DispatchBinding:
    """Consume only a validated feedback event and one native record per request."""

    def __init__(self, backend, trace, session, hold):
        self.backend = backend
        self.trace = trace
        self.session = session
        self.episode = backend._episode_id
        self.start = backend.total_physics_steps
        self.started = backend.get_sim_time()
        self.sequence = backend.next_command_sequence - 1
        if not (
            self.episode
            and self.sequence > 0
            and self._current(hold, self.start, self.started, self.sequence, "hold_current_joints")
            and self.backend._command_records[-1] == hold
        ):
            raise ValueError("training brake requires the current accepted native HOLD")
        self.accepted = AcceptedCommands(vector(hold.get("applied_target_positions_rad"), 7))
        self.accepted.accept(0, self.accepted.current)
        self.brake = FeedbackBrake()
        self.pending = None
        self.proposal = None
        self.confirmed = 0
        self.audit = {"initial_hold_sequence": self.sequence, "feedback": [], "dispatch": []}
        self.trace.terminal["causal_brake"] = self.audit

    def _current(self, record, step, stamp, sequence, kind):
        return (
            record.get("type") == kind
            and record.get("accepted") is True
            and record.get("after_emergency_stop") is False
            and record.get("episode_id") == self.episode
            and record.get("physics_step") == step
            and record.get("sim_time_s") == stamp
            and record.get("command_seq") == sequence
        )

    def _clock(self, tick):
        backend = self.backend
        step, stamp = backend.total_physics_steps, backend.get_sim_time()
        if (
            backend._episode_id != self.episode
            or step != self.start + tick
            or abs(stamp - self.started - tick / RATE_HZ) > 1e-9
            or backend.estop_engaged
            or backend._actuator_delay_steps
            or backend._pending_joint_targets
        ):
            raise ValueError("training brake backend clock, STOP or delay gate refused")
        return step, stamp

    def note_feedback(self, tick, target):
        step, stamp = self._clock(tick)
        if self.pending is not None or tick != self.confirmed * FEEDBACK_STEPS:
            raise ValueError("unexpected training feedback order")
        if not self.trace.states or not self.trace.feedback:
            raise ValueError("training feedback has no contemporaneous measured TCP")
        state, frame = self.trace.states[-1], self.trace.feedback[-1]
        coordinates = tuple("xyz")
        position = vector(target, 3)
        if not (
            (state.get("episode_id"), state.get("physics_step"), state.get("sim_time_s"))
            == (self.episode, step, stamp)
            and (frame.get("episode_id"), frame.get("physics_step"), frame.get("sim_time_s"))
            == (self.episode, step, stamp)
            and frame.get("outcome") == "returned"
            and frame.get("frame_id")
            and frame.get("target") == dict(zip(coordinates, position.tolist(), strict=True))
        ):
            raise ValueError(
                "training feedback and measured TCP do not share the current episode and step"
            )
        self.pending = Feedback(
            tick,
            step,
            stamp,
            frame["frame_id"],
            position.copy(),
            vector(state.get("tcp_position_m"), 3).copy(),
        )

    def _accept_feedback(self, expected_tick):
        pending, records = self.pending, self.session.records
        if pending is None:
            if self.brake.last_feedback_tick != expected_tick or len(records) != self.confirmed:
                raise ValueError("required training feedback is absent")
            return
        if (
            pending.tick != expected_tick
            or len(records) != self.confirmed + 1
            or records[-1]["physics_step"] != pending.step
            or records[-1]["sim_time_s"] != pending.stamp
            or records[-1]["target_pose"] != dict(zip("xyz", pending.target.tolist(), strict=True))
        ):
            raise ValueError("training feedback has not passed its original session admission")
        distance = float(np.linalg.norm(pending.tcp - pending.target))
        triggered = self.brake.observe(pending.tick, distance)
        self.confirmed += 1
        self.pending = None
        self.audit["feedback"].append(
            {
                "tick": pending.tick,
                "step": pending.step,
                "sim_time_s": pending.stamp,
                "frame_id": pending.frame_id,
                "measured_tcp": pending.tcp.tolist(),
                "target": pending.target.tolist(),
                "distance_m": distance,
                "triggered": triggered,
            }
        )

    def _check_accepted_identity(self):
        latest = self.backend._command_records[-1]
        if (
            self.backend.next_command_sequence != self.sequence + 1
            or latest.get("command_seq") != self.sequence
            or latest.get("episode_id") != self.episode
            or latest.get("accepted") is not True
            or not np.array_equal(latest.get("applied_target_positions_rad"), self.accepted.current)
        ):
            raise ValueError("training brake lost the last applied native command")

    def propose(self, tick, nominal):
        self._clock(tick)
        self._check_accepted_identity()
        self._accept_feedback(tick - tick % FEEDBACK_STEPS)
        candidate = self.brake.target(tick, self.accepted, nominal)
        self.proposal = (tick, candidate.copy())
        return candidate

    def before_request(self, requested, terminal):
        if self.proposal is None:
            raise ValueError("training brake has no validated request on this grid")
        tick, _candidate = self.proposal
        step, stamp = self._clock(tick)
        self._check_accepted_identity()
        return Request(tick, step, stamp, self.sequence + 1, vector(requested, 7).copy(), terminal)

    def accept_request(self, request):
        step, stamp = self._clock(request.tick)
        latest = self.backend._command_records[-1]
        if (
            (step, stamp) != (request.step, request.stamp)
            or self.backend.next_command_sequence != request.sequence + 1
            or not self._current(latest, step, stamp, request.sequence, "joint_target")
            or latest.get("reason") != ""
        ):
            raise ValueError(
                "training backend did not accept exactly one joint target on its original clock"
            )
        sent, applied = (
            vector(latest.get(name), 7)
            for name in ("target_positions_rad", "applied_target_positions_rad")
        )
        if not np.array_equal(sent, request.requested) or not np.allclose(
            applied, request.requested, rtol=0, atol=1e-10
        ):
            raise ValueError("training backend reported a different applied joint target")
        self.audit["dispatch"].append(
            {
                "tick": request.tick,
                "step": step,
                "sim_time_s": stamp,
                "sequence": request.sequence,
                "previous": self.accepted.current.tolist(),
                "proposal": self.proposal[1].tolist(),
                "request": request.requested.tolist(),
                "applied": applied.tolist(),
                "terminal": request.terminal,
            }
        )
        self.accepted.accept(request.tick, applied)
        self.sequence = request.sequence
        self.proposal = None
