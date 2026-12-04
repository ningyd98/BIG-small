"""Construct two private read-only filesystem views in disposable namespaces."""

from contextlib import ExitStack
import argparse
import fcntl
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import select
import sqlite3
import subprocess
import sys
import tarfile
import time


REVISION = "416286920ece20bc7029e36eee42f25cef345a18"
TARGET = "src/cloud_edge_robot_arm/vision/worker_owner.py"
PROJECT_PATHS = ("src", "scripts", "configs", "assets", "pyproject.toml")
SEALS = fcntl.F_SEAL_WRITE | fcntl.F_SEAL_GROW | fcntl.F_SEAL_SHRINK | fcntl.F_SEAL_SEAL


def sha(value):
    return hashlib.sha256(value).hexdigest()


def store(path, data):
    with path.open("x") as f:
        json.dump(data, f, sort_keys=True, indent=2, allow_nan=False)
        f.write("\n")


def frozen_sources(tree):
    def git(*options):
        return subprocess.check_output(["git", "-C", tree, *options], timeout=15)

    assert git("rev-parse", "HEAD").decode().strip() == REVISION
    raw = git("archive", "--format=tar", REVISION, *PROJECT_PATHS)
    result = {}
    with tarfile.open(fileobj=io.BytesIO(raw)) as files:
        assert not files.pax_headers.get("comment") or files.pax_headers["comment"] == REVISION
        for member in files:
            if member.isdir():
                continue
            name = PurePosixPath(member.name)
            assert str(name) == member.name and not name.is_absolute() and ".." not in name.parts
            assert member.isfile() and member.name not in result
            actual = tree / member.name
            assert not any(path.is_symlink() for path in (actual, *actual.parents))
            fd = os.open(actual, os.O_RDONLY | os.O_NOFOLLOW)
            with os.fdopen(fd, "rb") as stream:
                from_disk = stream.read()
            with files.extractfile(member) as source:
                assert source.read() == from_disk, member.name
            result[member.name] = from_disk
    assert 54 < len(result) <= 800 and sum(map(len, result.values())) < 64 * 1024 * 1024
    return result


def materialize_probe(root, inventory, manifest, data, args, mode, cpu):
    capsule = root / mode
    capsule.mkdir()
    source_command = [
        "/usr/bin/taskset", "-c", str(cpu), "/usr/bin/bwrap",
        "--unshare-net", "--unshare-user", "--disable-userns", "--assert-userns-disabled",
        "--uid", "0", "--gid", "0", "--unshare-pid", "--new-session", "--die-with-parent",
        "--cap-drop", "ALL", "--ro-bind", "/usr", "/usr", "--ro-bind", "/etc", "/etc",
        "--symlink", "usr/bin", "/bin", "--symlink", "usr/lib", "/lib",
        "--symlink", "usr/lib64", "/lib64", "--proc", "/proc", "--dev", "/dev",
        "--tmpfs", "/tmp", "--ro-bind", str(args.project / ".venv"), str(args.project / ".venv"),
        "--ro-bind", str(Path(__file__).with_name("probe_release.py")), "/tools/probe_release.py",
        "--ro-bind", str(inventory), "/control/inventory.json",
        "--clearenv", "--setenv", "HOME", "/nonexistent", "--setenv", "PATH", "/usr/bin:/bin",
        "--setenv", "PYTHONPATH", "/release/src:/release",
        "--setenv", "PYTHONDONTWRITEBYTECODE", "1",
        "--setenv", "OPENBLAS_NUM_THREADS", "1", "--setenv", "OMP_NUM_THREADS", "1",
        "--size", "67108864", "--tmpfs", "/release",
    ]
    if mode != "partial":
        ordinary = capsule / "ordinary"
        ordinary.mkdir()
        for name, expected in manifest.items():
            target = ordinary / name
            target.parent.mkdir(parents=True, exist_ok=True)
            assert sha(data[name]) == expected
            target.write_bytes(data[name])
        fixture = capsule / "fixture"
        fixture.mkdir()
        generation = sha(json.dumps(manifest, sort_keys=True).encode())
        (capsule / "generation").write_text(generation + "\n")
        with sqlite3.connect(fixture / "release.sqlite") as db:
            db.execute("CREATE TABLE release(singleton INTEGER PRIMARY KEY, generation TEXT, revoked INTEGER)")
            db.execute("INSERT INTO release VALUES (1, ?, 0)", (generation,))
        source_command.extend([
            "--ro-bind", str(ordinary), "/ordinary",
            "--ro-bind", str(args.registration), "/control/registration.json",
            "--ro-bind", str(args.nominal), "/nominal",
            "--ro-bind", str(fixture), "/fixture",
            "--ro-bind", str(capsule / "generation"), "/control/generation",
        ])

    members = sorted(manifest if mode == "partial" else data)
    with ExitStack() as lifetime:
        fds = []
        start = time.perf_counter_ns()
        for name in members:
            fd = os.memfd_create("b0-release-file", flags=os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
            lifetime.callback(os.close, fd)
            fds.append(fd)
            original = data[name]
            with os.fdopen(os.dup(fd), "wb") as out:
                out.write(original)
            fcntl.fcntl(fd, fcntl.F_ADD_SEALS, SEALS)
            assert fcntl.fcntl(fd, fcntl.F_GET_SEALS) == SEALS
            assert os.pread(fd, len(original) + 1, 0) == original
            os.lseek(fd, 0, os.SEEK_SET)
            source_command.extend(["--perms", "0444", "--file", str(fd), "/release/" + name])
        assembly_ns = time.perf_counter_ns() - start
        tail = ["--remount-ro", "/release", "--remount-ro", "/",
                "--chdir", "/release", str(args.project / ".venv/bin/python"),
                "-B", "/tools/probe_release.py", mode]

        before = time.perf_counter_ns()
        with (capsule / "stderr").open("xb") as error, (capsule / "stdout").open("x") as output:
            process = subprocess.Popen(source_command + tail, pass_fds=tuple(fds),
                                       stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                       stderr=error, text=True)
            try:
                if mode != "partial":
                    assert select.select([process.stdout], [], [], 90)[0], "worker readiness deadline"
                    ready = process.stdout.readline()
                    output.write(ready)
                    if ready:
                        assert json.loads(ready) == {"event": "READY_FOR_INDEPENDENT_WRITER"}
                        activate_writer(capsule, manifest[TARGET])
                        rest, _ = process.communicate("committed\n", timeout=25)
                    else:
                        rest, _ = process.communicate(timeout=10)
                else:
                    rest, _ = process.communicate(timeout=25)
                output.write(rest)
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait(timeout=5)
                store(capsule / "host.json", dict(
                    exit=process.returncode, proc_wall_ns=time.perf_counter_ns()-before,
                    fd_preparation_ns=assembly_ns, fd_members=len(members),
                    bytes=sum(len(data[name]) for name in members), cpu=cpu,
                ))
            assert process.returncode == 0, f"{mode} failed. Review its original stderr."


def activate_writer(capsule, expected):
    target = capsule / "ordinary" / TARGET
    before = target.stat().st_ino
    assert sha(target.read_bytes()) == expected
    call = """
import os,sqlite3,sys
from pathlib import Path
f=Path(sys.argv[1])
with f.open('r+b') as raw:
 data=raw.read()
 raw.seek(0)
 raw.write((b'!' if data[:1] != b'!' else b'#')+data[1:])
 raw.flush()
 os.fsync(raw.fileno())
with sqlite3.connect(sys.argv[2]) as db:
 assert db.execute('UPDATE release SET revoked=1 WHERE singleton=1').rowcount==1
"""
    writer = subprocess.run([sys.executable, "-B", "-c", call, str(target),
                             str(capsule/"fixture/release.sqlite")], check=True,
                            capture_output=True, timeout=10)
    assert target.stat().st_ino == before
    actual = sha(target.read_bytes())
    assert actual != expected
    store(capsule / "writer.json", dict(same_inode=True, before=expected, after=actual,
                                      process_exit=writer.returncode, dry_sqlite_revoked=True))


def main():
    os.umask(0o077)
    p = argparse.ArgumentParser()
    for name in ("project", "tree", "plan", "inventory", "registration", "nominal", "out"):
        p.add_argument("--"+name, type=Path, required=True)
    p.add_argument("--modes", default="partial,AB,BA")
    args = p.parse_args()
    cpu = min(os.sched_getaffinity(0))
    args.out.mkdir()
    planned = json.loads(args.plan.read_bytes())
    for name, expected in planned["inputs"].items():
        path = args.project / name
        assert sha(path.read_bytes()) == expected, name
    source = frozen_sources(args.tree)
    required = json.loads(args.inventory.read_bytes())["actual"]
    assert planned["actual"] == required
    assert len(required) == 54 and all(sha(source[n]) == h for n, h in required.items())
    store(args.out / "frozen-files.json", {name:sha(value) for name, value in source.items()})
    for mode in args.modes.split(","):
        assert mode in ("partial", "AB", "BA")
        materialize_probe(args.out, args.inventory, required, source, args, mode, cpu)


if __name__ == "__main__":
    main()
