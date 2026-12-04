"""Read-only development probe for the legacy owner join and a test release row."""

from contextlib import ExitStack, closing
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import stat
import time

from cloud_edge_robot_arm.simulation_runtime import sqlite_repository as db
from cloud_edge_robot_arm.simulation_runtime.models import RuntimeJobStatus
from cloud_edge_robot_arm.vision import worker_owner as owner


RELEASE = Path("/release")
CLOCK = lambda: datetime.now(UTC)


class SourceRefusal(ValueError):
    pass


def canonical(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def read_identity(path, fds):
    fd = os.open(path, os.O_PATH | os.O_NOFOLLOW)
    fds.callback(os.close, fd)
    record = os.fstat(fd)
    kind = stat.S_IFMT(record.st_mode)
    if kind not in {stat.S_IFDIR, stat.S_IFREG}:
        raise SourceRefusal("guarded source is not a regular file or directory")
    mnt = next(line for line in Path(f"/proc/self/fdinfo/{fd}").read_text().splitlines()
               if line.startswith("mnt_id:"))
    return (kind, record.st_dev, record.st_ino, int(mnt.split()[1]))


def schema_identity(conn):
    version = conn.execute("PRAGMA schema_version").fetchone()[0]
    schema = conn.execute(
        "SELECT type,name,tbl_name,sql FROM sqlite_schema ORDER BY type,name"
    ).fetchall()
    return version, canonical([tuple(row) for row in schema])


def migration_rows(conn):
    rows = tuple(tuple(row) for row in conn.execute(
        "SELECT version, applied_at FROM schema_migrations ORDER BY version"
    ))
    return rows


def registered_migrations(conn):
    rows = migration_rows(conn)
    versions = {version for version, _ in rows}
    if db.SCHEMA_VERSION not in versions or any(
        type(version) is not int or not 1 <= version <= db.SCHEMA_VERSION
        or type(applied_at) is not str
        for version, applied_at in rows
    ):
        raise SourceRefusal("initial SQLite migration rows are not registered")
    for _, applied_at in rows:
        date = datetime.fromisoformat(applied_at)
        if date.utcoffset() != timedelta(0):
            raise SourceRefusal("initial SQLite migration timestamp is not UTC")
    return rows


@dataclass(frozen=True)
class Identity:
    job_id: str
    run_id: str
    worker_id: str
    lease_id: str

    def wanted(self):
        return self.job_id, self.run_id, self.worker_id, self.lease_id


def join_lease(job, all_leases, attempts, ids, now):
    if job is None:
        raise ValueError("worker job source missing")
    job_id, run_id, worker_id, lease_id = ids.wanted()
    if (
        job.run_id != run_id or job.worker_id != worker_id or job.lease_id != lease_id
        or job.status != RuntimeJobStatus.RUNNING or job.cancel_requested
        or job.lease_expires_at is None or owner._aware(job.lease_expires_at) <= now
        or type(job.attempt) is not int or job.attempt < 1
    ):
        raise ValueError("worker job identity/status/lease source invalid")
    leases = [l for l in all_leases if l.job_id == job_id and l.released_at is None
              and owner._aware(l.expires_at) > now]
    if len(leases) != 1:
        raise ValueError("unique live job lease required")
    lease = leases[0]
    if lease.lease_id != lease_id or lease.worker_id != worker_id:
        raise ValueError("live lease identity differs from worker/job")
    opened = [a for a in attempts if a.job_id == job_id and a.ended_at is None]
    if len(opened) != 1:
        raise ValueError("unique open job attempt required")
    attempt = opened[0]
    if (
        attempt.run_id != run_id or attempt.worker_id != worker_id or attempt.attempt != job.attempt
        or attempt.result != "RUNNING"
        or not owner._aware(lease.acquired_at) <= owner._aware(attempt.started_at) <= now
    ):
        raise ValueError("current job/lease/attempt join invalid")
    job_state = {k:getattr(job,k) for k in
                 ("job_id","run_id","worker_id","lease_id","attempt","status","cancel_requested","lease_expires_at")}
    lease_state = {k:getattr(lease,k) for k in
                   ("lease_id","job_id","worker_id","acquired_at","expires_at","heartbeat_at","released_at")}
    attempt_state = {k:getattr(attempt,k) for k in
                     ("job_id","run_id","attempt","worker_id","started_at","ended_at","result")}
    return owner.WorkerLeaseObservation(
        *ids.wanted(), job.attempt, lease.acquired_at, now,
        min(job.lease_expires_at, lease.expires_at),
        owner._digest(job_state), owner._digest(lease_state), owner._digest(attempt_state),
    )


class Fixture:
    def __init__(self, path, role, *, ttl=180):
        path.mkdir()
        self.path = path
        self.repository = db.SQLiteSimulationJobRepository(path / "jobs.sqlite")
        job = self.repository.create_job(
            run_id="software-" + path.name,
            batch_id="", backend="MUJOCO", scenario_id="S01_NORMAL_STATIC", control_mode="CLOUD",
            seed=0, manifest_id="software-owner-read", reproducibility_hash="a" * 64, draft={},
            timeout_seconds=180, max_attempts=2, artifact_root=str(path / "unused"),
            source_commit="416286920ece20bc7029e36eee42f25cef345a18", source_tree_hash="b" * 64,
        )
        assert self.repository.update_status_cas(
            job.job_id, expected=RuntimeJobStatus.CREATED, next_status=RuntimeJobStatus.QUEUED,
            reason_code="software_owner_read", worker_id="", lease_id="",
        )
        lease = self.repository.acquire_lease(
            worker_id="software-read-worker", backend="MUJOCO", lease_ttl_seconds=ttl,
        )
        assert lease is not None
        attempt = self.repository.start_attempt(job.job_id, worker_id=lease.worker_id)
        self.attempt = attempt.attempt
        self.lease_expires_at = lease.expires_at
        self.ids = Identity(job.job_id, job.run_id, lease.worker_id, lease.lease_id)
        for old, new in (("LEASED", "STARTING"), ("STARTING", "RUNNING")):
            assert self.repository.update_status_cas(
                job.job_id, expected=RuntimeJobStatus(old), next_status=RuntimeJobStatus(new),
                reason_code="software_owner_read", worker_id=lease.worker_id, lease_id=lease.lease_id,
                expected_lease_id=lease.lease_id,
            )
        self.db = Path(self.repository.database_path)
        self.keep_sidecars = sqlite3.connect(self.db, isolation_level=None)
        assert self.keep_sidecars.execute("PRAGMA journal_mode").fetchone() == ("wal",)
        self.release_generation = canonical({"scope":"fixture_release", "run":job.run_id} | role)
        self.role = role
        with self.repository.publication_guard():
            self.keep_sidecars.execute(
                "CREATE TABLE release_fixture (id INTEGER PRIMARY KEY CHECK(id=1), "
                "generation TEXT NOT NULL, role_sha TEXT NOT NULL, sources_sha TEXT NOT NULL, "
                "revoked INTEGER NOT NULL CHECK(revoked IN (0,1)))"
            )
            self.keep_sidecars.execute(
                "INSERT INTO release_fixture VALUES (1,?,?,?,0)",
                (self.release_generation, role["role_bundle_hash"], role["sources_sha256"]),
            )
        self.registered_schema = schema_identity(self.keep_sidecars)
        self.registered_migration_rows = registered_migrations(self.keep_sidecars)
        self.paths = (RELEASE, path, self.db, self.db.with_name(self.db.name + "-wal"),
                      self.db.with_name(self.db.name + "-shm"),
                      self.db.with_name(self.db.name + ".publication.lock"))
        with ExitStack() as fds:
            self.identities = self.source_ids(fds)
        if not os.statvfs(RELEASE).f_flag & os.ST_RDONLY:
            raise SourceRefusal("installed release is not read only")

    def close(self):
        self.keep_sidecars.close()

    def source_ids(self, fds):
        try:
            return tuple(read_identity(path, fds) for path in self.paths)
        except OSError as error:
            raise SourceRefusal("guarded path identity unavailable") from error

    def legacy(self, now, ids=None):
        selected = self.ids if ids is None else ids
        return owner.read_visual_worker_lease(
            self.repository, **vars(selected), now=now,
        )

    def observe(self, now, *, ids=None, after_snapshot=None, trace=None):
        ids = self.ids if ids is None else ids
        for value in ids.wanted():
            owner._identity_string(value)
        now = owner._aware(now)
        with self.repository.publication_guard(), ExitStack() as fds:
            checked = self.source_ids(fds)
            if checked != self.identities:
                raise SourceRefusal("registered path identity changed before read")
            try:
                with closing(sqlite3.connect(self.db.as_uri() + "?mode=ro",
                                             timeout=0.2, uri=True, isolation_level=None)) as conn:
                    conn.row_factory = sqlite3.Row
                    if trace is not None:
                        trace["connections"] += 1
                        conn.set_trace_callback(lambda line: trace["statements"].append(line.split()[0]))
                    conn.execute("PRAGMA query_only=ON")
                    conn.execute("BEGIN")
                    if schema_identity(conn) != self.registered_schema:
                        raise SourceRefusal("registered SQLite schema changed")
                    snapshot_ns = time.monotonic_ns()
                    if migration_rows(conn) != self.registered_migration_rows:
                        raise SourceRefusal("registered SQLite migration rows changed")
                    if after_snapshot is not None:
                        after_snapshot()
                    release = conn.execute("SELECT * FROM release_fixture WHERE id=1").fetchone()
                    if not release or tuple(release) != (
                        1, self.release_generation, self.role["role_bundle_hash"],
                        self.role["sources_sha256"], 0,
                    ):
                        raise SourceRefusal("fixture release missing, changed or revoked")
                    job = conn.execute("SELECT * FROM simulation_jobs WHERE job_id=?",
                                       (ids.job_id,)).fetchone()
                    leases = conn.execute(
                        "SELECT leases.* FROM simulation_job_leases AS leases "
                        "JOIN simulation_jobs AS jobs ON jobs.job_id=leases.job_id "
                        "WHERE jobs.run_id=? ORDER BY leases.acquired_at",
                        (ids.run_id,),
                    ).fetchall()
                    attempts = conn.execute(
                        "SELECT * FROM simulation_job_attempts WHERE run_id=? ORDER BY attempt",
                        (ids.run_id,),
                    ).fetchall()
                    outcome = join_lease(
                        None if job is None else db._job_from_row(job),
                        [db._lease_from_row(row) for row in leases],
                        [db._attempt_from_row(row) for row in attempts], ids, now,
                    )
                    if self.source_ids(fds) != checked:
                        raise SourceRefusal("registered path identity changed during read")
                    if CLOCK() >= outcome.expires_at:
                        raise SourceRefusal("lease elapsed before returning observation")
                    conn.execute("COMMIT")
                if self.source_ids(fds) != checked:
                    raise SourceRefusal("registered path identity changed before return")
            except sqlite3.Error as error:
                raise SourceRefusal("read-only SQLite snapshot unavailable") from error
            return outcome, snapshot_ns, time.monotonic_ns()
