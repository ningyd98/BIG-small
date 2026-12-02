"""Check SQLite lease visibility with private fixture databases and controlled interleavings."""

import argparse
import hashlib
import json
import os
import sqlite3
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from datetime import UTC, datetime
from pathlib import Path
from threading import Event
from unittest.mock import patch

from tests import test_visual_worker_owner as fixture

from cloud_edge_robot_arm.simulation_runtime import sqlite_repository

HERE = Path(__file__).resolve().parent
Repository = sqlite_repository.SQLiteSimulationJobRepository


def verify_inputs():
    pins = json.loads((HERE / "plan.json").read_bytes())["inputs_sha256"]
    for name, expected in pins.items():
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == expected, name


def prohibit_network(event, _args):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
        raise PermissionError("lease visibility fixture is local")


def rejection(running, now):
    try:
        fixture.read(running, now=now)
    except ValueError as failure:
        return str(failure)
    raise AssertionError("current lease read was expected to reject")


@contextmanager
def after_job(repository, action):
    original = Repository.get_job
    calls = []

    def get_job(self, job_id):
        row = original(self, job_id)
        if self is repository:
            calls.append(row.attempt)
            action()
        return row

    with patch.object(Repository, "get_job", get_job):
        yield
    assert calls == [1], calls


@contextmanager
def negative_control_single_read_connection(repository, enabled):
    """Model the proposed connection coalescing in this fixture only."""
    if not enabled:
        yield
        return
    connect = Repository._connect
    initialize = Repository._initialize
    repository._initialize()
    with repository.publication_guard(), connect(repository) as held:
        assert held.isolation_level is None

        @contextmanager
        def read_connection(self):
            if self is repository:
                assert not held.in_transaction
                yield held
            else:
                with connect(self) as other:
                    yield other

        def initialize_once(self):
            if self is not repository:
                initialize(self)

        with (
            patch.object(Repository, "_connect", read_connection),
            patch.object(Repository, "_initialize", initialize_once),
        ):
            yield


def file_replacement(directory, single_connection):
    directory.mkdir()
    running = fixture.running.__wrapped__(directory)
    repo, job, lease, _ = running
    path = repo.database_path
    replacement = directory / "replacement.db"
    with (
        closing(sqlite3.connect(path)) as original,
        closing(sqlite3.connect(replacement)) as other,
    ):
        original.backup(other)
    replaced_repo = Repository(replacement)
    replaced_repo.release_lease(lease.lease_id)
    (released,) = replaced_repo.list_leases(job.run_id)
    assert released.released_at is not None
    for file in (path, replacement):
        assert not any(Path(f"{file}{suffix}").exists() for suffix in ("-wal", "-shm"))

    now = datetime.now(UTC)
    healthy = fixture.read(running, now=now)
    inode = path.stat().st_ino
    changes = []

    def replace_after_job():
        os.replace(replacement, path)
        changes.append(path.stat().st_ino != inode)

    with (
        negative_control_single_read_connection(repo, single_connection),
        after_job(repo, replace_after_job),
    ):
        if single_connection:
            same = fixture.read(running, now=now)
            accepted = same.to_payload() == healthy.to_payload()
            assert accepted
            failure = None
        else:
            failure = rejection(running, now)
            accepted = False
            assert failure == "unique live job lease required"
    assert changes == [True]
    assert rejection(running, now) == "unique live job lease required"
    return {
        "healthy_observation_before_swap": True,
        "inode_changed_between_real_job_and_lease_reads": True,
        "same_read_connection": single_connection,
        "accepted_pre_replacement_observation": accepted,
        "same_join_rejection": failure,
        "fresh_join_saw_released_lease": True,
    }


def committed_release(directory, single_connection):
    directory.mkdir()
    running = fixture.running.__wrapped__(directory)
    repo, _, lease, _ = running
    now = datetime.now(UTC)

    def commit_after_job():
        assert sqlite_repository._PUBLICATION_LOCAL.held
        with closing(sqlite3.connect(repo.database_path, isolation_level=None)) as writer:
            row = writer.execute(
                "UPDATE simulation_job_leases SET released_at=? WHERE lease_id=?",
                (now.isoformat(), lease.lease_id),
            )
            assert row.rowcount == 1 and not writer.in_transaction

    with (
        negative_control_single_read_connection(repo, single_connection),
        after_job(repo, commit_after_job),
    ):
        assert rejection(running, now) == "unique live job lease required"
    return {"same_read_connection": single_connection, "observed_external_autocommit": True}


def guarded_cancellation(directory):
    directory.mkdir()
    running = fixture.running.__wrapped__(directory)
    repo, job, _, _ = running
    writer = Repository(repo.database_path)
    now = datetime.now(UTC)
    tested_held_lock = Event()
    key = (os.getpid(), str(repo.database_path.resolve()))

    def cancel():
        lock = sqlite_repository._PUBLICATION_LOCKS[key]
        acquired = lock.acquire(blocking=False)
        if acquired:
            lock.release()
        assert not acquired, "independent writer unexpectedly entered the guarded join"
        tested_held_lock.set()
        return writer.request_cancel(job.job_id)

    with ThreadPoolExecutor(max_workers=1) as executor:
        pending = []

        def start_cancel():
            assert key in sqlite_repository._PUBLICATION_LOCAL.held
            future = executor.submit(cancel)
            pending.append(future)
            assert tested_held_lock.wait(timeout=5)
            assert not future.done()

        with after_job(repo, start_cancel):
            verified = fixture.read(running, now=now)
            assert verified.attempt == 1
        (future,) = pending
        assert future.result(timeout=5).cancel_requested
    assert rejection(running, now) == "worker job identity/status/lease source invalid"
    return {"writer_waited_on_publication_lock": True, "next_join_observed_cancel": True}


def main(output):
    sys.addaudithook(prohibit_network)
    os.sched_setaffinity(0, {max(os.sched_getaffinity(0))})
    verify_inputs()
    output.mkdir(mode=0o700)
    report = {
        "file_replacement": {
            "production_reader": file_replacement(output / "fresh", False),
            "coalesced_connection_negative_control": file_replacement(output / "held", True),
        },
        "external_autocommit": [
            committed_release(output / name, shared)
            for name, shared in (("direct", False), ("pooled", True))
        ],
        "guarded_cancellation": guarded_cancellation(output / "cancel"),
        "production_files_changed": False,
    }
    with (output / "result.json").open("x") as result:
        json.dump(report, result, indent=2, sort_keys=True)
        result.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    main(parser.parse_args().output)
