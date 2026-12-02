"""Retain bounded forensic windows from the single isolated G4 prefix."""

from collections import deque

CONTACTS = (
    frozenset(("left_finger_geom", "object_geom")),
    frozenset(("right_finger_geom", "object_geom")),
)
NEAR_LIMIT_M = 0.0397
MAX_STEPS = 2400
TOTAL_LIMIT_S = 300
FAULT_LIMIT_S = 60
PREVIOUS_STEPS = 32
FOLLOWING_STEPS = 64


class PrefixStopped(Exception):
    def __init__(self, reason, step, *, safety_events=()):
        super().__init__(reason)
        self.reason = reason
        self.step = step
        self.safety_events = tuple(sorted(safety_events))


def check_pending(step, elapsed, *, fault_elapsed):
    if step > MAX_STEPS:
        raise PrefixStopped("STEP_LIMIT", step - 1)
    if elapsed >= TOTAL_LIMIT_S or (fault_elapsed is not None and fault_elapsed >= FAULT_LIMIT_S):
        raise PrefixStopped("WALL_LIMIT", step - 1)


def target_delta(start, end):
    return float(start[1] - end[1])


class Window:
    def __init__(self, save):
        self.save = save
        self.pending = deque(maxlen=PREVIOUS_STEPS)
        self.last_step = 0
        self.saved = set()
        self.trigger = None

    def _write(self, sample):
        if sample["step"] not in self.saved:
            self.save(sample)
            self.saved.add(sample["step"])

    def accept(self, sample, snapshot, events):
        step = snapshot.physics_step
        if sample["step"] != step or step != self.last_step + 1:
            raise ValueError("native dynamics and integrated sample ordering disagree")
        self.last_step = step
        tags = [
            side for side, pair in zip(("left", "right"), CONTACTS, strict=True)
            if any(frozenset(actual) == pair for actual in snapshot.contact_pairs)
        ]
        if sample["phase"] == "APPROACH" and self.trigger is None:
            near_limit = any(position >= NEAR_LIMIT_M for position in snapshot.finger_positions_m)
            if tags or near_limit:
                self.trigger = {"step": step, "contact_fingers": tags, "near_limit": near_limit}
                for older in self.pending:
                    self._write(older)
        if (
            119 <= step <= 361 or events
            or self.trigger is not None and step <= self.trigger["step"] + FOLLOWING_STEPS
        ):
            self._write(sample)
        self.pending.append(sample)
        if events:
            raise PrefixStopped("SAFETY_EVENT", step, safety_events=events)
