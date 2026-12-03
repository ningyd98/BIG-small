"""Advance physics while requests wait; never equate fast action steps with wall time."""

from __future__ import annotations

import math
import time
from collections.abc import Callable


class ExperimentClock:
    def __init__(
        self,
        physics_dt_s: float,
        advance: Callable[[int], object],
        *,
        read_progress: Callable[[], tuple[str | None, int] | None] | None = None,
    ) -> None:
        if not math.isfinite(physics_dt_s) or physics_dt_s <= 0:
            raise ValueError("finite positive physics timestep required")
        self._dt, self._advance = physics_dt_s, advance
        self._read_progress = read_progress
        self._started = self._wait_anchor = time.monotonic()
        self._wait_steps = 0

    def begin_wait(self) -> None:
        self._wait_anchor = time.monotonic()

    def advance_wait(self) -> None:
        now = time.monotonic()
        steps = int((now - self._wait_anchor) / self._dt)
        if not steps:
            return
        if self._read_progress is None:
            self._advance(steps)
            self._record_wait(steps)
            return
        before = self._progress()
        try:
            self._advance(steps)
        finally:
            after = self._progress()
            if before is not None and after is not None and before[0] == after[0]:
                completed = after[1] - before[1]
                if 0 <= completed <= steps:
                    self._record_wait(completed)

    def _progress(self) -> tuple[str, int] | None:
        """Read a same-episode counter, even when the advance callback raises."""
        assert self._read_progress is not None
        try:
            sample = self._read_progress()
            if sample is None:
                return None
            episode_id, step = sample
        except Exception:
            # A failed diagnostic read must never replace the original stop or timeout.
            return None
        if not isinstance(episode_id, str) or not episode_id or type(step) is not int or step < 0:
            return None
        return episode_id, step

    def _record_wait(self, completed: int) -> None:
        self._wait_steps += completed
        self._wait_anchor += completed * self._dt

    def wall_elapsed_s(self) -> float:
        return time.monotonic() - self._started

    def sim_elapsed_s(self) -> float:
        return self._wait_steps * self._dt

    def mapping(self) -> dict[str, float | str]:
        return {
            "wall_s": self.wall_elapsed_s(),
            "wait_sim_s": self.sim_elapsed_s(),
            "physics_dt_s": self._dt,
            "mapping": "request waits advance physics at 1 sim second/wall second",
        }
