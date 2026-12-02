"""Verify the original encrypted vault against isolated test-only paths."""

import argparse
import runpy
import socket
import stat
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SUITE = HERE.parent / "round-proposal-current-5191-full-regression-20261202"
DIAG = HERE.parent / "round-proposal-full-regression-dashboard-hang-20261202"
RUNNER = runpy.run_path(str(SUITE / "run_current_suite.py"))
BOUNDED = runpy.run_path(str(DIAG / "diagnose_dashboard_wait.py"))["bounded_run"]
ROOT, PRIVATE, PYTHON = (RUNNER[name] for name in ("ROOT", "PRIVATE", "PYTHON"))
read, write, sha, env_for = (RUNNER[name] for name in ("read", "write", "sha", "env_for"))
VAULT_RUN = PRIVATE.with_name("current-5191-full-regression-isolated-vault-01")
MODULE = "tests/test_dashboard_scan_responsiveness.py"
EXACT = MODULE + "::test_profile_save_completes_while_evidence_scan_is_blocked[summary]"
CHECK = """
import json, os, stat
from pathlib import Path
from cloud_edge_robot_arm.model_control.encrypted_secret_store import _check_ancestor
from cloud_edge_robot_arm.model_control.secret_store import SecretStoreError, create_secret_store

def ancestors(directory):
    rows = []
    for number, component in enumerate(reversed(directory.parents)):
        state = component.lstat()
        try:
            _check_ancestor(state)
            valid = True
        except SecretStoreError:
            valid = False
        rows.append({'index': number, 'mode': oct(stat.S_IMODE(state.st_mode)),
                     'uid': state.st_uid, 'trusted': valid})
    return rows

candidate = Path(os.environ['MODEL_CONTROL_SECRET_DIR'])
original = Path(os.environ['TEST_ORIGINAL_VAULT'])
database = Path(os.environ['MODEL_CONTROL_DB'])
profile = 'offline-hypothetical-profile'
rows_original, rows_candidate = ancestors(original), ancestors(candidate)
print(json.dumps({'euid': os.geteuid(), 'original_ancestors': rows_original,
                  'private_ancestors': rows_candidate}), flush=True)
assert not all(row['trusted'] for row in rows_original)
assert all(row['trusted'] for row in rows_candidate)
try:
    os.environ['MODEL_CONTROL_SECRET_DIR'] = str(original)
    create_secret_store(database).has_secret(profile)
    raise AssertionError('original unsafe ancestor unexpectedly accepted')
except SecretStoreError:
    pass
os.environ['MODEL_CONTROL_SECRET_DIR'] = str(candidate)
assert create_secret_store(database).has_secret(profile) is False
candidate.parent.chmod(0o775)
try:
    create_secret_store(database).has_secret(profile)
    raise AssertionError('private directory negative control unexpectedly accepted')
except SecretStoreError:
    pass
finally:
    candidate.parent.chmod(0o700)
assert create_secret_store(database).has_secret(profile) is False
assert not list(candidate.iterdir())
print(json.dumps({'original_rejected': True,
                  'private_empty_read': False, 'mode_negative_control_rejected': True}))
"""


def isolated_namespace():
    assert {name for _, name in socket.if_nameindex()} == {"lo"}
    assert len(Path("/proc/net/route").read_text().splitlines()) == 1
    for line in Path("/proc/net/ipv6_route").read_text().splitlines():
        assert line.split()[-1] == "lo", line


def private_test_root(env):
    isolated_namespace()
    directory = Path(tempfile.mkdtemp(prefix="bigsmall-suite-offline-", dir="/tmp"))
    vault = directory / "vault"
    vault.mkdir(mode=0o700)
    assert directory == directory.resolve() and stat.S_IMODE(directory.stat().st_mode) == 0o700
    env.update(TMPDIR=str(directory), MODEL_CONTROL_SECRET_DIR=str(vault))
    return directory


def verify_inputs():
    plan = read(HERE / "plan.json")
    assert RUNNER["git"]("rev-parse", "HEAD").decode().strip() == plan["head"]
    for path, digest in plan["input_sha256"].items():
        assert sha(ROOT / path) == digest, path


def run(directory):
    verify_inputs()
    isolated_namespace()
    directory.mkdir(mode=0o700, exist_ok=True)
    control = directory / "path-controls"
    control.mkdir(mode=0o700)
    env = env_for(control)
    env["TEST_ORIGINAL_VAULT"] = env["MODEL_CONTROL_SECRET_DIR"]
    private_test_root(env)
    with (
        (control / "stderr").open("xb") as err,
        (control / "vault-controls.json").open("xb") as out,
    ):
        result = subprocess.run(
            [str(PYTHON), "-c", CHECK], env=env, cwd=ROOT, stdout=out, stderr=err
        )
    assert result.returncode == 0
    for label, nodes in (("exact", [EXACT]), ("module", None)):
        lane = directory / label
        lane.mkdir(mode=0o700)
        selector = lane / "selectors.txt"
        if nodes:
            selector.write_text("\n".join(nodes) + "\n")
        env = env_for(lane, selector=selector if nodes else None)
        vault = private_test_root(env)
        write(lane / "isolation.json", {"private_temp_root": str(vault), "only_loopback": True})
        cmd = [
            str(PYTHON),
            "-m",
            "pytest",
            "-p",
            "no:cacheprovider",
            "-p",
            "current_suite_audit",
            "-q",
            "-ra",
            "--durations=20",
            "-o",
            "faulthandler_timeout=15",
            "--basetemp",
            str(lane / "tmp"),
            "--junitxml",
            str(lane / "junit.xml"),
            "@" + str(selector) if nodes else MODULE,
        ]
        BOUNDED(cmd, lane, env)
        assert read(lane / "terminal.json")["exit"] == 0, lane
        if nodes is None:
            selector.write_text("\n".join(read(lane / "collected.json")["node_ids"]) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--retry", choices=("trusted-root-01",))
    args = parser.parse_args()
    run(VAULT_RUN / args.retry if args.retry else VAULT_RUN)
