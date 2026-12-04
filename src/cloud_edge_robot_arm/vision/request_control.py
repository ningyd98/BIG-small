"""Bounded callers and one actual in-flight request per visual provider."""

from __future__ import annotations

import math
import queue
import threading
import time
from collections.abc import Callable
from typing import cast

_registry_lock = threading.Lock()
_provider_slots: dict[str, threading.BoundedSemaphore] = {}


class ModelCallCancelled(RuntimeError):
    """Caller cancelled; a late response must never dispatch motion."""


class ModelCallTimedOut(TimeoutError):
    """The caller's deadline expired, including time spent waiting for capacity."""


def bounded_model_call[T](
    call: Callable[[], T],
    *,
    timeout_s: float,
    cancelled: Callable[[], bool] | None = None,
    resource_key: str = "visual-provider",
    on_wait: Callable[[], object] | None = None,
    cooperative_wait: Callable[[Callable[[], None]], None] | None = None,
    finish_cooperative_wait: Callable[[float, Callable[[], None]], None] | None = None,
) -> T:
    """Wait on the caller thread, with optional checkpoints inside a native batch."""
    if not math.isfinite(timeout_s) or timeout_s <= 0:
        raise ModelCallTimedOut("visual request deadline expired")
    if on_wait is not None and cooperative_wait is not None:
        raise ValueError("visual request wait callbacks are mutually exclusive")
    if finish_cooperative_wait is not None and cooperative_wait is None:
        raise ValueError("a fixed reply boundary requires cooperative waiting")
    deadline = time.monotonic() + timeout_s
    reply: tuple[bool, object] | None = None
    visible_at: float | None = None

    def check_cancelled() -> None:
        if cancelled is not None and cancelled():
            raise ModelCallCancelled("visual request cancelled; result discarded")

    def check_deadline() -> None:
        if time.monotonic() >= deadline:
            raise ModelCallTimedOut("visual request deadline expired; result discarded")

    def check_authority() -> None:
        check_cancelled()
        check_deadline()

    def check_wait(inspect_ready: Callable[[], None] | None = None) -> None:
        if cooperative_wait is None:
            check_cancelled()
            if on_wait is not None:
                on_wait()
            check_deadline()
            return

        def checkpoint() -> None:
            check_authority()
            if inspect_ready is not None:
                inspect_ready()

        checkpoint()
        if finish_cooperative_wait is None or reply is None:
            cooperative_wait(checkpoint)
        checkpoint()

    with _registry_lock:
        slot = _provider_slots.setdefault(resource_key, threading.BoundedSemaphore(1))
    while True:
        check_wait()
        if slot.acquire(timeout=min(0.025, max(0, deadline - time.monotonic()))):
            break
    try:
        check_wait()
    except BaseException:
        slot.release()
        raise
    result: queue.Queue[tuple[bool, object]] = queue.Queue(maxsize=1)

    def invoke() -> None:
        try:
            result.put((True, call()))
        except BaseException as exc:
            result.put((False, exc))
        finally:
            # Only the actual request can free capacity, even if the caller left.
            slot.release()

    try:
        threading.Thread(target=invoke, name="bounded-visual-request", daemon=True).start()
    except RuntimeError:
        slot.release()
        raise

    def inspect_ready() -> None:
        nonlocal reply, visible_at
        if reply is not None:
            return
        try:
            reply = result.get_nowait()
        except queue.Empty:
            return
        if not reply[0]:
            raise cast(BaseException, reply[1])
        visible_at = time.monotonic()

    while True:
        check_wait(inspect_ready)
        if reply is None:
            try:
                reply = result.get(timeout=min(0.025, max(0, deadline - time.monotonic())))
            except queue.Empty:
                continue
            if reply[0]:
                visible_at = time.monotonic()
        ok, value = reply
        if cooperative_wait is not None and not ok:
            check_authority()
            raise cast(BaseException, value)
        if finish_cooperative_wait is not None:
            assert visible_at is not None
            check_authority()
            finish_cooperative_wait(visible_at, check_authority)
            check_authority()
        else:
            check_wait()
        if not ok:
            raise cast(BaseException, value)
        return cast(T, value)
