"""Probe our own disposable release tree using the existing production verifier."""

from __future__ import annotations

import argparse
from dataclasses import asdict
import errno
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import time


RELEASE = Path("/release")
SHARED = Path("/ordinary")
TARGET = "src/cloud_edge_robot_arm/vision/worker_owner.py"
ALLOWED_REFUSALS = {errno.EACCES, errno.EPERM, errno.EROFS}
NAMESPACES = ("mnt", "user", "net", "pid")


def sha(value):
    return hashlib.sha256(value).hexdigest()


def event(data):
    print(json.dumps(data, sort_keys=True, allow_nan=False), flush=True)


def forbidden(operation):
    try:
        operation()
    except OSError as error:
        if error.errno in ALLOWED_REFUSALS:
            return error.errno
        raise
    raise AssertionError("operation unexpectedly changed the disposable release")


def refuse_value(operation, reason):
    try:
        operation()
    except ValueError as error:
        assert reason in str(error)
        return str(error)
    raise AssertionError("production verifier accepted a negative control")


def ensure_ro_status():
    fields = {}
    for line in Path("/proc/self/status").read_text().splitlines():
        key, _, value = line.partition(":")
        if key in {"CapEff", "CapPrm", "CapBnd", "CapAmb", "NoNewPrivs", "Seccomp"}:
            fields[key] = value.strip()
    assert all(int(fields[k], 16) == 0 for k in ("CapEff", "CapPrm", "CapBnd", "CapAmb"))
    assert fields["NoNewPrivs"] == "1"
    mounts = {}
    for row in Path("/proc/self/mountinfo").read_text().splitlines():
        line = row.split()
        if line[4] in {"/", str(RELEASE), str(SHARED)} or line[4].startswith("/release/"):
            index = line.index("-")
            mounts[line[4]] = dict(
                id=int(line[0]), device=line[2], options=line[5].split(","),
                fs=line[index + 1], super_options=line[index + 3].split(","),
                propagation=line[6:index],
            )
    private = mounts[str(RELEASE)]
    shared = mounts.get(str(SHARED))
    assert private["fs"] == "tmpfs" and "ro" in private["options"]
    assert {"nodev", "nosuid"} <= set(private["options"])
    assert "ro" in mounts["/"]["options"]
    assert not any(p.startswith("/release/") for p in mounts)
    assert not any(value.startswith(("shared:", "master:")) for value in private["propagation"])
    if shared:
        assert "ro" in shared["options"] and private["device"] != shared["device"]
    namespaces = {name: os.readlink(f"/proc/self/ns/{name}") for name in NAMESPACES}
    inherited = [int(fd) for fd in os.listdir("/proc/self/fd")
                 if os.path.lexists(f"/proc/self/fd/{fd}")]
    assert sorted(inherited) == [0, 1, 2]
    return dict(mounts=mounts, namespaces=namespaces, uid=os.getuid(), proc_status=fields,
                inherited_fds=sorted(inherited))


def mk_userns_receipt(completed):
    platform_messages = {
        "unshare: unshare failed: No space left on device\n": "ENOSPC",
        "unshare: unshare failed: Operation not permitted\n": "EPERM",
    }
    assert completed.returncode == 1 and completed.stdout == ""
    assert completed.stderr in platform_messages, completed.stderr
    return dict(code=completed.returncode, stdout=completed.stdout, stderr=completed.stderr,
                classification=platform_messages[completed.stderr], source="unshare child stderr")


def negative_filesystem_controls():
    target = RELEASE / TARGET

    def write_exact(path):
        fd = os.open(path, os.O_WRONLY | os.O_TRUNC)
        os.close(fd)

    def run_userns():
        invocation = ["/usr/bin/unshare", "--user", "--map-root-user", "--"]
        checks = [
            mk_userns_receipt(subprocess.run(invocation + command, capture_output=True,
                              timeout=3, text=True, env={"LC_ALL": "C", "PATH": "/usr/bin"}))
            for command in (["/usr/bin/true"], ["/usr/bin/printf", "B0_SUBCOMMAND_WAS_STARTED"])
        ]
        assert checks[0] == checks[1]
        return {"unshare": checks[0], "subcommand_marker": checks[1]}

    return dict(
        truncate=forbidden(lambda: write_exact(target)),
        rename_leaf=forbidden(lambda: target.rename(target.with_suffix(".moved"))),
        rename_parent=forbidden(lambda: target.parent.rename(target.parent.with_name("moved"))),
        parent_alias=forbidden(lambda: target.parent.with_name("alias").symlink_to("/tmp", target_is_directory=True)),
        nested_userns=run_userns(),
    )


def role_inventory(expected):
    from scripts import probe_rgbd_roles

    from cloud_edge_robot_arm.research.pilot_worker import PILOT_WORKER_SOURCE_PATHS
    from cloud_edge_robot_arm.vision.worker_owner import pin_worker_source_inventory

    cfg = probe_rgbd_roles.read_role_config(RELEASE / "configs/research/ced_roles.yaml")
    groups = (
        probe_rgbd_roles.source_fingerprints(),
        probe_rgbd_roles._hash_sources(cfg["edge"]["source_paths"]),
        probe_rgbd_roles._hash_sources(cfg["device"]["source_paths"]),
    )
    role = {}
    for group in groups:
        for path, value in group.items():
            assert path not in role or role[path] == value
            role[path] = value
    required = sorted(PILOT_WORKER_SOURCE_PATHS)
    discovered = role | {path: sha((RELEASE / path).read_bytes()) for path in required}
    assert len(discovered) == 54 and discovered == expected
    return list(map(len, groups)), required, groups, pin_worker_source_inventory


def scene_receipt(groups):
    from cloud_edge_robot_arm.research import pilot_worker
    from cloud_edge_robot_arm.research.freeze_evidence import verify_role_probe_evidence
    from cloud_edge_robot_arm.simulation.config import SimulatorConfig

    registration = json.loads(Path("/control/registration.json").read_bytes())
    scene = pilot_worker.SceneSpec.model_validate(registration["scene"])
    cfg = SimulatorConfig(seed=scene.seed, domain_randomization=False,
                          model_path=str(RELEASE / "assets/robots/franka_panda/scene.xml"))
    xml, physical = pilot_worker.compile_pilot_scene(scene, cfg)
    compiled = sha(xml.encode())
    assert compiled == registration["scene_xml_sha256"]
    physical_dict = asdict(physical)
    for pose in ("object_pose", "target_region_pose"):
        physical_dict[pose] = physical_dict[pose].model_dump(mode="json")

    archived = verify_role_probe_evidence(Path("/nominal"))
    record_file = Path("/nominal/role-probe-report.json")
    record = json.loads(record_file.read_bytes())
    frozen = [record["bundle"]["cloud_snapshot"]["source_hashes"],
              record["edge_snapshot"]["source_hashes"], record["device_source_hashes"]]
    mismatch = [sorted(path for path in set(old) | set(new) if old.get(path) != new.get(path))
                for old, new in zip(frozen, groups, strict=True)]
    return dict(
        source_role_mismatch=mismatch, archived_wire_replay_available=archived["available"],
        archived_wire_replay_error_count=len(archived.get("errors", [])),
        archived_role_report_sha256=sha(record_file.read_bytes()), compiled_xml_sha256=compiled,
        scene_sha256=sha(json.dumps(physical_dict, sort_keys=True, allow_nan=False).encode()),
        current_role_bound=bool(archived["available"] and not any(mismatch)),
        module=pilot_worker.__file__,
    )


def role_files():
    prefix = "cloud_edge_robot_arm"
    imported = set()
    for k, module in tuple(sys.modules.items()):
        if k == prefix or k.startswith((prefix + ".", "scripts.")):
            p = getattr(module, "__file__", None)
            if p:
                assert Path(p).is_relative_to(RELEASE), (k, p)
                imported.add(str(Path(p).relative_to(RELEASE)))
    return sorted(imported)


def measure(order, verify):
    stages = {"A": SHARED, "B": RELEASE}

    def once(tree):
        start = time.perf_counter_ns()
        for _ in range(18):
            assert len(verify(tree)) == 54
        return time.perf_counter_ns() - start

    cold = {mode: once(stages[mode]) for mode in order}
    for _ in range(3):
        for mode in order:
            once(stages[mode])
    times = {mode: [] for mode in order}
    for _ in range(12):
        for mode in order:
            times[mode].append(once(stages[mode]))
    return dict(cold_ns=cold, batches_ns=times)


def read_process_marker():
    path = Path("/proc/self/ns/mnt")
    return os.readlink(path)


def lower_bound(identity, observe_edit):
    """Use a test-only publisher row. No production lease or dispatch depends on it."""
    fd = os.open(RELEASE, os.O_RDONLY | os.O_DIRECTORY)
    connection = sqlite3.connect("file:/fixture/release.sqlite?mode=ro", uri=True, timeout=1)
    try:
        baseline = os.fstat(fd)
        mount_line = next(line for line in Path(f"/proc/self/fdinfo/{fd}").read_text().splitlines()
                          if line.startswith("mnt_id:"))
        assert int(mount_line.split()[1]) == identity["mounts"][str(RELEASE)]["id"]
        namespace = read_process_marker()

        def observe():
            fd_stat = os.fstat(fd)
            live = os.stat(RELEASE, follow_symlinks=False)
            if (fd_stat.st_dev, fd_stat.st_ino) != (live.st_dev, live.st_ino):
                return False
            if read_process_marker() != namespace:
                return False
            status = connection.execute(
                "SELECT generation, revoked FROM release WHERE singleton = 1"
            ).fetchone()
            return status == (Path("/control/generation").read_text().strip(), 0)

        assert baseline.st_ino > 0
        samples = []
        for index in range(15):
            start = time.perf_counter_ns()
            for _ in range(18):
                assert observe()
            if index >= 3:
                samples.append(time.perf_counter_ns() - start)
        observe_edit()
        assert not observe(), "an independently committed revocation stayed authorized"
        return dict(accepted_before=15 * 18, revoked_on_first_new_query=True, test_batch_ns=samples)
    finally:
        connection.close()
        os.close(fd)


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("mode", choices=("partial", "AB", "BA"))
    args = cli.parse_args()
    expected = json.loads(Path("/control/inventory.json").read_bytes())["actual"]
    info = ensure_ro_status()
    if args.mode == "partial":
        found = sorted(str(p.relative_to(RELEASE)) for p in RELEASE.rglob("*") if p.is_file())
        assert found == sorted(expected)
        assert {p: sha((RELEASE / p).read_bytes()) for p in found} == expected
        try:
            from cloud_edge_robot_arm.research import pilot_worker
        except ModuleNotFoundError as error:
            event(dict(scope="EXACT_54_ONLY", namespace=info, files=len(found),
                       missing_module=error.name))
            return
        raise AssertionError(f"expected to record incomplete dependency closure: {pilot_worker!r}")

    selected, required, groups, pin = role_inventory(expected)

    def verify(tree):
        return dict(pin(tree, expected, required_paths=set(required)))

    assert verify(RELEASE) == verify(SHARED) == expected
    receipt = scene_receipt(groups)
    negative = negative_filesystem_controls()
    broken = dict(expected)
    broken[TARGET] = "0" * 64
    negative["bad_hash"] = refuse_value(
        lambda: pin(RELEASE, broken, required_paths=set(required)), "source bytes differ"
    )
    broken = dict(expected)
    del broken[TARGET]
    negative["missing_required"] = refuse_value(
        lambda: pin(RELEASE, broken, required_paths=set(required)), "inventory missing"
    )
    broken = dict(expected)
    missing_current = dict(expected)
    del missing_current["src/cloud_edge_robot_arm/repositories/event_autonomy/visual_capture_only.py"]
    negative["missing_current_capture_only"] = refuse_value(
        lambda: pin(RELEASE, missing_current, required_paths=set(required)), "inventory missing"
    )
    broken["../release/foreign"] = "0" * 64
    try:
        pin(RELEASE, broken, required_paths=set(required))
    except ValueError as error:
        assert type(error) is ValueError and str(error) == "source names must be registered relative paths"
        negative["bad_lexical_name"] = str(error)
    else:
        raise AssertionError("noncanonical name accepted by production source guard")
    stable = dict(
        role_sources=selected, production_required_members=required,
        production_inventory_sha256=sha(json.dumps(expected, sort_keys=True).encode()),
        scene=receipt, actual_python_members=role_files(), mutation_controls=negative,
    )
    timing = measure(args.mode, verify)

    def after_ready():
        event(dict(event="READY_FOR_INDEPENDENT_WRITER"))
        assert sys.stdin.readline() == "committed\n"
        assert verify(RELEASE) == expected
        assert sha((SHARED / TARGET).read_bytes()) != expected[TARGET]
        stable["shared_bind_writer_refusal"] = refuse_value(
            lambda: verify(SHARED), "source bytes differ"
        )
        stable["private_after_writer_matches"] = True

    if receipt["current_role_bound"]:
        conditional = lower_bound(info, after_ready)
    else:
        after_ready()
        conditional = {"tested": False, "reason": "current_role_source_binding_unavailable"}
    event(dict(scope="PRODUCTION_SOURCE_GUARD_READ_ONLY", stable=stable,
               mount_evidence=info, timing=timing, authority_probe=conditional))


if __name__ == "__main__":
    main()
