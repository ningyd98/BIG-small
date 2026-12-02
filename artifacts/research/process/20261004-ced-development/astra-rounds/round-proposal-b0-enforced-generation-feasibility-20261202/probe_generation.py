"""Exercise enforced source objects and a test-only synchronized receiver."""

import errno
import fcntl
import hashlib
import json
import mmap
import multiprocessing
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
OUTPUT = CACHE / "b0-enforced-generation-feasibility-01"
SEALED = fcntl.F_SEAL_SEAL | fcntl.F_SEAL_SHRINK | fcntl.F_SEAL_GROW | fcntl.F_SEAL_WRITE
FUTURE_WRITE = 0x10  # Linux F_SEAL_FUTURE_WRITE from linux/fcntl.h.
SOURCE_A = b'VALUE = "ordinary-a"\n'
SOURCE_B = b'VALUE = "ordinary-b"\n'
ENV = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"}

sys.path.insert(0, str(ROOT / "src"))
from cloud_edge_robot_arm.simulation_runtime.models import RuntimeJobStatus  # noqa: E402
from cloud_edge_robot_arm.simulation_runtime.sqlite_repository import (  # noqa: E402
    SQLiteSimulationJobRepository,
)
from cloud_edge_robot_arm.vision.worker_owner import (  # noqa: E402
    pin_worker_source_inventory,
    read_visual_worker_lease,
)


def sha(content):
    return hashlib.sha256(content).hexdigest()


def mem(name, content):
    fd = os.memfd_create(name, os.MFD_ALLOW_SEALING | os.MFD_CLOEXEC)
    assert os.write(fd, content) == len(content)
    return fd


def seals(fd):
    return fcntl.fcntl(fd, fcntl.F_GET_SEALS)


def descriptor(fd):
    info = os.fstat(fd)
    return {
        "dev": info.st_dev,
        "inode": info.st_ino,
        "size": info.st_size,
        "seals": seals(fd),
        "sha256": sha(os.pread(fd, info.st_size, 0)),
    }


def error(operation):
    try:
        operation()
    except OSError as exc:
        return exc.errno
    raise AssertionError("expected the kernel to refuse")


def generation(objects, expected):
    if set(objects) != set(expected):
        raise ValueError("incomplete generation")
    snapshots = {name: descriptor(fd) for name, fd in objects.items()}
    if any(
        row["sha256"] != expected[name] or row["seals"] != SEALED for name, row in snapshots.items()
    ):
        raise ValueError("source is not part of the sealed generation")
    return snapshots


def rejects(operation):
    try:
        operation()
    except ValueError:
        return True
    raise AssertionError("invalid source or active lease was accepted")


def mutate(path, left, database, lease, connection):
    fd = left["module"]  # Inherited with writable flags before the publisher seals it.
    while (command := connection.recv()) != "EXIT":
        start = time.monotonic_ns()
        if command == "ATTEMPT_WRITES":
            size = os.fstat(fd).st_size
            actual = {
                "write": error(lambda: os.write(fd, b"x")),
                "pwrite": error(lambda: os.pwrite(fd, b"x", 0)),
                "shrink": error(lambda size=size: os.ftruncate(fd, size - 1)),
                "grow": error(lambda size=size: os.ftruncate(fd, size + 1)),
                "map_shared_write": error(
                    lambda size=size: mmap.mmap(fd, size, access=mmap.ACCESS_WRITE)
                ),
            }
            assert all(value == errno.EPERM for value in actual.values())
            with mmap.mmap(fd, size, access=mmap.ACCESS_COPY) as private:
                private[0] = ord("x")
                actual["private_copy_writable"] = private[0] != os.pread(fd, 1, 0)[0]
        elif command == "REPLACE_PATH":
            new = path.with_suffix(".new")
            new.write_bytes(SOURCE_B)
            os.replace(new, path)
            actual = {"path_sha256": sha(path.read_bytes()), "sealed": descriptor(fd)}
        else:
            assert command == "RELEASE_LEASE"
            repository = SQLiteSimulationJobRepository(database)
            repository.release_lease(lease)
            actual = {"release": True, "sqlite_path": database.name}
        connection.send(
            {"pid": os.getpid(), "start_ns": start, "finish_ns": time.monotonic_ns()} | actual
        )


def consume(path, left, connection):
    while (command := connection.recv()) != "EXIT":
        start = time.monotonic_ns()
        if command == "FD_AND_PATH":
            raw = os.pread(left["module"], len(SOURCE_A), 0)
            restricted = {"__builtins__": {}}
            exec(compile(raw, "sealed-probe", "exec"), restricted)
            loader = (
                "import hashlib, json, sys; from pathlib import Path; "
                "sys.path.insert(0, sys.argv[1]); import example_probe; "
                "p=Path(example_probe.__file__); print(json.dumps({'value': example_probe.VALUE, "
                "'origin': str(p), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()}))"
            )
            loaded = subprocess.run(
                [sys.executable, "-I", "-B", "-c", loader, str(path.parent)],
                env=ENV,
                capture_output=True,
                check=True,
                text=True,
            )
            result = {
                "ordinary": json.loads(loaded.stdout),
                "sealed_value": restricted["VALUE"],
                "sealed": descriptor(left["module"]),
            }
        else:
            assert command == "WAIT_FOR_COMMIT"
            result = {"request_waits_on_broker": True}
        connection.send(
            {"pid": os.getpid(), "start_ns": start, "finish_ns": time.monotonic_ns()} | result
        )


def provision(directory):
    db = directory / "test-lease.sqlite"
    repo = SQLiteSimulationJobRepository(db)
    job = repo.create_job(
        run_id="probe-run",
        batch_id="",
        backend="MUJOCO",
        scenario_id="S01_NORMAL_STATIC",
        control_mode="CLOUD",
        seed=0,
        manifest_id="source-manifest",
        reproducibility_hash="a" * 64,
        draft={},
        timeout_seconds=120,
        max_attempts=2,
        artifact_root="software-attempt",
        source_commit="software-only",
        source_tree_hash="b" * 64,
    )
    assert repo.update_status_cas(
        job.job_id,
        expected=RuntimeJobStatus.CREATED,
        next_status=RuntimeJobStatus.QUEUED,
        reason_code="software",
        worker_id="",
        lease_id="",
    )
    lease = repo.acquire_lease(worker_id="probe-worker", backend="MUJOCO", lease_ttl_seconds=60)
    assert lease is not None
    repo.start_attempt(job.job_id, worker_id=lease.worker_id)
    for before, after in (
        (RuntimeJobStatus.LEASED, RuntimeJobStatus.STARTING),
        (RuntimeJobStatus.STARTING, RuntimeJobStatus.RUNNING),
    ):
        assert repo.update_status_cas(
            job.job_id,
            expected=before,
            next_status=after,
            reason_code="software",
            worker_id=lease.worker_id,
            lease_id=lease.lease_id,
            expected_lease_id=lease.lease_id,
        )
    identity = dict(
        job_id=job.job_id, run_id=job.run_id, worker_id=lease.worker_id, lease_id=lease.lease_id
    )
    return db, repo, identity


def receiver(pub_epoch, earlier_epoch):
    decisions, seen = [], set()
    current, next_seq, active = "A", 1, True
    expires = time.monotonic_ns() + 2_000_000_000

    def commit(epoch, version, seq, *, connected=True):
        nonlocal next_seq
        boundary = time.monotonic_ns()
        ok = (
            connected
            and active
            and epoch == pub_epoch
            and version == current
            and (version, seq) not in seen
            and seq == next_seq
            and boundary < expires
        )
        if ok:
            next_seq += 1
            seen.add((version, seq))
        decisions.append(
            {
                "op": "COMMIT",
                "time_ns": boundary,
                "generation": version,
                "epoch": epoch,
                "sequence": seq,
                "accepted": ok,
                "expires_ns": expires,
                "connected": connected,
            }
        )
        return ok

    assert commit(pub_epoch, "A", 1)
    assert not commit(pub_epoch, "A", 1)
    active = False
    decisions.append({"op": "REVOKE_ACK", "time_ns": time.monotonic_ns(), "generation": "A"})
    assert not commit(pub_epoch, "A", 2)
    current, next_seq, active = "B", 1, True
    decisions.append({"op": "PUBLISH", "time_ns": time.monotonic_ns(), "generation": "B"})
    assert not commit(pub_epoch, "A", 2)  # A held permit after a lost notification.
    assert not commit(pub_epoch, "B", 1, connected=False)
    assert not commit(earlier_epoch, "B", 1)
    expires = time.monotonic_ns() + 2_000_000
    time.sleep(0.004)
    assert not commit(pub_epoch, "B", 1)
    expires = time.monotonic_ns() + 2_000_000_000  # Fresh bounded receiver authorization.
    assert commit(pub_epoch, "B", 1)
    return decisions


def broker(directory, previous):
    module = directory / "example_probe.py"
    with module.open("xb") as out:
        out.write(SOURCE_A)
    left = {"module": mem("source-A", SOURCE_A), "fixed": mem("aux-A", b"a")}
    right = {"module": mem("source-B", SOURCE_B), "fixed": mem("aux-B", b"b")}
    originals = {
        "A": {"module": sha(SOURCE_A), "fixed": sha(b"a")},
        "B": {"module": sha(SOURCE_B), "fixed": sha(b"b")},
    }
    db, repo, identity = provision(directory)
    context = multiprocessing.get_context("fork")
    parent_r, child_r = context.Pipe()
    parent_w, child_w = context.Pipe()
    writer = context.Process(target=mutate, args=(module, left, db, identity["lease_id"], child_r))
    reader = context.Process(target=consume, args=(module, left, child_w))
    writer.start()
    reader.start()
    assert len({os.getpid(), writer.pid, reader.pid}) == 3
    try:
        assert rejects(lambda: generation(left, originals["A"]))
        for fd in (*left.values(), *right.values()):
            fcntl.fcntl(fd, fcntl.F_ADD_SEALS, SEALED)
        a, b = generation(left, originals["A"]), generation(right, originals["B"])
        assert rejects(lambda: generation({"module": left["module"]}, originals["A"]))
        assert rejects(lambda: generation(left | {"fixed": right["fixed"]}, originals["A"]))
        assert rejects(lambda: generation(left, originals["B"]))
        pinned = {module.name: sha(SOURCE_A)}
        pin_worker_source_inventory(directory, pinned, required_paths={module.name})
        parent_r.send("ATTEMPT_WRITES")
        write_controls = parent_r.recv()
        assert write_controls["private_copy_writable"]
        parent_r.send("REPLACE_PATH")
        replacement = parent_r.recv()
        assert replacement["path_sha256"] == sha(SOURCE_B)
        assert rejects(
            lambda: pin_worker_source_inventory(directory, pinned, required_paths={module.name})
        )
        parent_w.send("FD_AND_PATH")
        loader = parent_w.recv()
        assert loader["sealed"] == replacement["sealed"] == a["module"]
        assert (
            loader["sealed_value"] == "ordinary-a" and loader["ordinary"]["value"] == "ordinary-b"
        )
        assert loader["ordinary"]["origin"] == str(module)
        parent_w.send("WAIT_FOR_COMMIT")
        waiting = parent_w.recv()
        local_work = time.monotonic_ns()
        initial = read_visual_worker_lease(repo, **identity)
        lease_before_ns = time.monotonic_ns() - local_work
        parent_r.send("RELEASE_LEASE")
        released = parent_r.recv()
        stale_permission = bool(initial.digest())
        local_work = time.monotonic_ns()
        fresh_rejected = rejects(lambda: read_visual_worker_lease(repo, **identity))
        lease_after_ns = time.monotonic_ns() - local_work
        assert stale_permission and fresh_rejected
        noisy = mem("held-map", b"test")
        try:
            with mmap.mmap(noisy, 4, access=mmap.ACCESS_WRITE) as writable:
                busy = error(lambda: fcntl.fcntl(noisy, fcntl.F_ADD_SEALS, SEALED))
                assert busy == errno.EBUSY
                fcntl.fcntl(noisy, fcntl.F_ADD_SEALS, FUTURE_WRITE)
                writable[0] = ord("b")
                assert os.pread(noisy, 1, 0) == b"b"
                assert rejects(lambda: generation({"module": noisy}, {"module": sha(b"best")}))
        finally:
            os.close(noisy)
        boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
        epoch = f"{boot}/{os.getpid()}/{time.monotonic_ns()}"
        return {
            "publisher_pid": os.getpid(),
            "worker_pid": reader.pid,
            "revoker_pid": writer.pid,
            "boot_id": boot,
            "receiver_epoch": epoch,
            "old_receiver_epoch": previous,
            "generations": {"A": a, "B": b},
            "write_controls": write_controls,
            "ordinary_loader_counterexample": loader,
            "writable_mapping_errno": busy,
            "future_only_writable_mapping_changed_bytes": True,
            "path_change_rejected_by_original_checker": True,
            "receiver_events": receiver(epoch, previous),
            "consumer_wait": waiting,
            "sqlite_revoke": released
            | {
                "normal_check_wall_ns": lease_before_ns,
                "fresh_reject_wall_ns": lease_after_ns,
                "cached_permission_after_release": stale_permission,
                "ordinary_recheck_rejected": fresh_rejected,
            },
            "kernel": platform.release(),
        }
    finally:
        for channel in (parent_w, parent_r):
            channel.send("EXIT")
        for process in (writer, reader):
            process.join(timeout=5)
            assert process.exitcode == 0
        for fd in (*left.values(), *right.values()):
            os.close(fd)


def main(mode):
    assert mode in {"A", "B"} and sys.flags.isolated and sys.dont_write_bytecode

    def deny_network(event, _values):
        if event in {"socket.connect", "socket.getaddrinfo", "socket.bind"}:
            raise RuntimeError("the private test must not use network transport")

    sys.addaudithook(deny_network)
    pins = json.loads((HERE / "plan.json").read_bytes())["input_sha256"]
    assert all(sha((ROOT / name).read_bytes()) == value for name, value in pins.items())
    directory = OUTPUT / mode
    directory.mkdir(mode=0o700)
    previous = (
        json.loads((OUTPUT / "A/result.json").read_bytes())["receiver_epoch"]
        if mode == "B"
        else "no-prior-epoch"
    )
    result = broker(directory, previous)
    with (directory / "result.json").open("x") as stream:
        json.dump(result, stream, sort_keys=True, indent=2)
        stream.write("\n")
    print(
        json.dumps(
            {
                "mode": mode,
                "sealed": True,
                "ordinary_load_mixed": True,
                "sqlite_stale_guard_counterexample": True,
            }
        )
    )


if __name__ == "__main__":
    main(sys.argv[1])
