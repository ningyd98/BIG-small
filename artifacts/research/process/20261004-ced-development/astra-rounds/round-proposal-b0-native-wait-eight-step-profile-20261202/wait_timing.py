"""Track exclusive time in the original synchronous WAIT call tree."""

import threading
import time
from collections import Counter, defaultdict
from contextlib import ExitStack, contextmanager
from dataclasses import asdict, dataclass
from functools import wraps
from unittest.mock import patch


def thread_clock():
    return time.monotonic_ns(), time.thread_time_ns()


@dataclass
class Span:
    index: int
    parent: int | None
    depth: int
    thread: int
    label: str
    group: str
    start_wall_ns: int
    start_cpu_ns: int
    end_wall_ns: int = 0
    end_cpu_ns: int = 0
    error: str | None = None
    detail: dict | None = None


class WaitTiming:
    def __init__(self, read_clock=thread_clock):
        self.read_clock = read_clock
        self.active = False
        self.owner = None
        self.spans = []
        self.markers = []
        self.local = threading.local()

    @contextmanager
    def enabled(self):
        assert not self.active and not self.spans
        self.owner = threading.get_native_id()
        self.active = True
        try:
            yield
        finally:
            self.active = False

    @contextmanager
    def span(self, label, group, detail=None):
        stack = getattr(self.local, "stack", None)
        if stack is None:
            stack = self.local.stack = []
        wall, cpu = self.read_clock()
        span = Span(
            -1,
            stack[-1].index if stack else None,
            len(stack),
            threading.get_native_id(),
            label,
            group,
            wall,
            cpu,
            detail=detail,
        )
        # Parents are thread-local. Each retained span has a unique identity.
        span.index = id(span)
        self.spans.append(span)
        stack.append(span)
        try:
            yield
        except BaseException as error:
            span.error = type(error).__name__
            raise
        finally:
            span.end_wall_ns, span.end_cpu_ns = self.read_clock()
            assert stack.pop() is span

    def mark(self, label, physics_step=None):
        if self.active:
            self.markers.append(
                {
                    "label": label,
                    "physics_step": physics_step,
                    "wall_ns": self.read_clock()[0],
                    "thread": threading.get_native_id(),
                }
            )

    def wrap(self, original, label, group, *, before=None, after=None, detail=None):
        @wraps(original)
        def timed(*args, **kwargs):
            if not self.active:
                return original(*args, **kwargs)
            if before is not None:
                before(*args, **kwargs)
            metadata = None if detail is None else detail(*args, **kwargs)
            with self.span(label, group, metadata):
                result = original(*args, **kwargs)
            if after is not None:
                after(*args, **kwargs)
            return result

        return timed

    @contextmanager
    def install(self, targets):
        with ExitStack() as exits:
            for owner, name, group, *options in targets:
                descriptor = vars(owner)[name]
                label = f"{owner.__name__}.{name}"
                settings = options[0] if options else {}
                if isinstance(descriptor, classmethod):
                    wrapped = classmethod(self.wrap(descriptor.__func__, label, group, **settings))
                else:
                    wrapped = self.wrap(descriptor, label, group, **settings)
                exits.enter_context(patch.object(owner, name, wrapped))
            yield

    def report(self):
        children = defaultdict(list)
        for span in self.spans:
            children[span.parent].append(span)
        (root,) = tuple(span for span in children[None] if span.thread == self.owner)
        by_thread = defaultdict(Counter)
        calls = Counter()
        pieces = []
        rows = []
        for span in self.spans:
            direct_children = children[span.index]
            wall = span.end_wall_ns - span.start_wall_ns
            cpu = span.end_cpu_ns - span.start_cpu_ns
            self_cpu = cpu - sum(child.end_cpu_ns - child.start_cpu_ns for child in direct_children)
            self_wall = wall - sum(
                child.end_wall_ns - child.start_wall_ns for child in direct_children
            )
            assert self_wall >= 0 and self_cpu >= 0
            by_thread[span.thread][span.group] += self_wall
            rows.append(
                dict(
                    asdict(span),
                    inclusive_wall_ns=wall,
                    inclusive_cpu_ns=cpu,
                    self_wall_ns=self_wall,
                    self_cpu_ns=self_cpu,
                )
            )
            if span.thread == self.owner:
                calls[span.group] += 1
                cursor = span.start_wall_ns
                for child in direct_children:
                    assert cursor <= child.start_wall_ns <= child.end_wall_ns <= span.end_wall_ns
                    pieces.append((cursor, child.start_wall_ns, span.group))
                    cursor = child.end_wall_ns
                pieces.append((cursor, span.end_wall_ns, span.group))
        wall = root.end_wall_ns - root.start_wall_ns
        assert sum(by_thread[self.owner].values()) == wall
        markers = [event for event in self.markers if event["thread"] == self.owner]
        barriers = markers + [
            {"label": "after_last_step", "physics_step": None, "wall_ns": root.end_wall_ns}
        ]
        cursor = root.start_wall_ns
        intervals = []
        for end in barriers:
            finish = end["wall_ns"]
            assert cursor <= finish <= root.end_wall_ns
            amounts = Counter()
            for start, stop, group in pieces:
                overlap = min(stop, finish) - max(start, cursor)
                if overlap > 0:
                    amounts[group] += overlap
            assert sum(amounts.values()) == finish - cursor
            intervals.append(
                {
                    "end_marker": end["label"],
                    "physics_step": end["physics_step"],
                    "wall_ns": finish - cursor,
                    "wall_self_ns_by_group": dict(amounts),
                }
            )
            cursor = finish
        return {
            "owner_thread": self.owner,
            "owner_wall_ns": wall,
            "owner_cpu_ns": root.end_cpu_ns - root.start_cpu_ns,
            "owner_self_wall_ns_by_group": dict(by_thread[self.owner]),
            "owner_calls_by_group": dict(calls),
            "other_threads": [
                {"thread": thread, "wall_self_ns_by_group": dict(counts)}
                for thread, counts in by_thread.items()
                if thread != self.owner
            ],
            "intervals": intervals,
            "spans": rows,
        }
