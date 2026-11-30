"""Causal APPROACH brake shared by the development worker and native checkpoint replay."""

from dataclasses import dataclass, field

import numpy as np

RATE_HZ = 240
COMMAND_STEPS = 5
FEEDBACK_STEPS = 8
TRIGGER_M = 0.016
INTERVAL_S = COMMAND_STEPS / RATE_HZ
MAX_ACCELERATION_RAD_S2 = 0.5 / 0.3


def _joint_vector(value: np.ndarray) -> np.ndarray:
    vector = np.asarray(value, dtype=float)
    if vector.shape != (7,) or not np.isfinite(vector).all():
        raise ValueError("invalid applied joint target")
    return vector.copy()


@dataclass
class AcceptedCommands:
    """Keep low-level applied targets on the dispatch grid after the original HOLD."""

    current: np.ndarray
    previous: np.ndarray | None = field(default=None, init=False)
    last_tick: int | None = field(default=None, init=False)

    def __post_init__(self) -> None:
        self.current = _joint_vector(self.current)

    def require_next(self, tick: int) -> None:
        expected = 0 if self.last_tick is None else self.last_tick + COMMAND_STEPS
        if tick != expected:
            raise ValueError(f"expected command at tick {expected}, received {tick}")

    def accept(self, tick: int, applied: np.ndarray) -> None:
        self.require_next(tick)
        target = _joint_vector(applied)
        if self.last_tick is not None:
            self.previous = self.current
        self.current = target
        self.last_tick = tick


@dataclass
class FeedbackBrake:
    trigger_tick: int | None = field(default=None, init=False)
    brake_tick: int | None = field(default=None, init=False)
    last_feedback_tick: int | None = field(default=None, init=False)

    def observe(self, tick: int, distance_m: float) -> bool:
        if tick < 0 or tick % FEEDBACK_STEPS or not np.isfinite(distance_m) or distance_m < 0:
            raise ValueError("invalid frame in APPROACH brake feedback")
        if self.last_feedback_tick is not None and tick <= self.last_feedback_tick:
            raise ValueError("non-monotonic APPROACH brake feedback")
        self.last_feedback_tick = tick
        if self.trigger_tick is not None or distance_m > TRIGGER_M:
            return False
        self.trigger_tick = tick
        self.brake_tick = ((tick + COMMAND_STEPS - 1) // COMMAND_STEPS) * COMMAND_STEPS
        return True

    def target(self, tick: int, history: AcceptedCommands, nominal: np.ndarray) -> np.ndarray:
        history.require_next(tick)
        if self.brake_tick is None or tick < self.brake_tick or history.previous is None:
            return _joint_vector(nominal)
        velocity = (history.current - history.previous) / INTERVAL_S
        peak = float(np.max(np.abs(velocity)))
        if peak == 0.0:
            return history.current.copy()
        scale = max(0.0, 1.0 - MAX_ACCELERATION_RAD_S2 * INTERVAL_S / peak)
        return history.current + INTERVAL_S * velocity * scale
