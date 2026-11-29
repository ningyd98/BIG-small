"""Measure the real SQLite getters on a disposable running job and fixed observation clock."""
import json
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import monotonic_ns
from unittest.mock import patch

from tests.test_visual_worker_owner import running, read

with TemporaryDirectory() as root:
    data = running.__wrapped__(Path(root))
    repo, _, _, _ = data
    now = datetime.now(UTC)
    expected = read(data, now=now)
    times = []
    opened = []
    connect = repo._connect

    @contextmanager
    def measured_connect():
        opened.append(None)
        with connect() as connection:
            yield connection

    with patch.object(repo, "_initialize", wraps=repo._initialize) as initialize, patch.object(repo, "_connect", measured_connect):
        for _ in range(31):
            started = monotonic_ns()
            assert read(data, now=now) == expected
            times.append((monotonic_ns() - started) / 1e6)
    print(json.dumps(dict(reads=len(times), repository_connect_calls=len(opened), initialize_calls=initialize.call_count,
                          median_ms=median(times), durations_ms=times), indent=2))
