"""Launch two audited replay children with only sealed data mounted into the sandbox."""

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = Path("cache/research/proposal-all-tests-sol62-20261130")
PRIVATE_RELATIVE = CACHE / "g3-native-depth-invalid-20261204-03"
PRIVATE = ROOT / PRIVATE_RELATIVE
REGISTRATION = PRIVATE / "registration"
ISOLATED = Path("/project") / PRIVATE_RELATIVE
DEPTH_PAIR = HERE / "depth_pair.py"
OLD = ROOT / CACHE / "g3-live-nominal-01/probe/attempt-00"
OLD_RESULTS = ROOT / CACHE / "g3-native-depth-invalid-20261204-02"
TRACE_SEPARATOR = 'execve("/project/.venv/bin/python"'
IN = ("blind-input.json", "blind-seal.sha256")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_ro_file(path):
    assert path.is_file() and not path.is_symlink() and path == path.resolve()


def source_inventory():
    result = {}
    for name, expected in json.loads((HERE / "plan.json").read_bytes())["inputs_sha256"].items():
        if name.startswith("src/"):
            check_ro_file(ROOT / name)
            assert sha(ROOT / name) == expected
            result[name] = expected
    assert len(result) >= 7
    result[DEPTH_PAIR.relative_to(ROOT).as_posix()] = sha(DEPTH_PAIR)
    return result


def invocation(private_output, data_input):
    options = [
        "/usr/bin/bwrap", "--unshare-net", "--unshare-pid", "--die-with-parent", "--clearenv",
        "--setenv", "LANG", "C.UTF-8", "--setenv", "OPENBLAS_NUM_THREADS", "1",
        "--ro-bind", "/usr", "/usr", "--ro-bind", "/lib", "/lib",
        "--ro-bind", "/lib64", "/lib64", "--ro-bind", "/etc/ld.so.cache", "/etc/ld.so.cache",
        "--ro-bind", "/etc/localtime", "/etc/localtime", "--proc", "/proc", "--dev", "/dev",
        "--dir", "/project/.git", "--ro-bind", str(ROOT / "src"), "/project/src",
        "--ro-bind", str(ROOT / ".venv"), "/project/.venv",
        "--ro-bind", str(DEPTH_PAIR), str(Path("/project") / DEPTH_PAIR.relative_to(ROOT)),
    ]
    for name in IN:
        check_ro_file(data_input / name)
        options += ["--ro-bind", str(data_input / name), str(ISOLATED / "registration" / name)]
    options += ["--bind", str(private_output), str(ISOLATED / "isolated-output"),
                "--chdir", "/project"]
    return options


def verify_file_access(trace):
    scope = False
    data_opened = set()
    reads = set()
    for line in trace.read_text().splitlines():
        if TRACE_SEPARATOR in line:
            scope = True
        if not scope or not re.search(r"\bopen(at|at2)?\(", line):
            continue
        if re.search(r"= -1 ", line) or "<unfinished" in line:
            continue
        locator = re.search(r'"([^"]+)"', line)
        if locator is None:
            continue
        path = Path(locator.group(1))
        if not path.is_absolute():
            path = Path("/project") / path
        mode = "write" if "O_WRONLY" in line or "O_RDWR" in line else "read"
        if path.is_relative_to(ISOLATED):
            if path.is_relative_to(ISOLATED / "isolated-output"):
                assert mode == "write", line
            else:
                assert path in {ISOLATED / "registration" / name for name in IN}, line
                assert mode == "read"
                data_opened.add(path.name)
        else:
            if path == Path("/project") and "O_DIRECTORY" in line:
                continue
            assert path == Path("/project") / DEPTH_PAIR.relative_to(ROOT) or (
                path.is_relative_to("/project/src") or path.is_relative_to("/project/.venv")
            ) or (
                path.is_relative_to("/usr") or path.is_relative_to("/lib")
                or path.is_relative_to("/lib64") or path.is_relative_to("/etc")
                or path.is_relative_to("/proc") or path.is_relative_to("/dev")
            ), line
        if mode == "read":
            reads.add(str(path))
    assert scope and data_opened == set(IN)
    return {"resolved_successful_read_paths": sorted(reads), "data_files": sorted(data_opened),
            "trace_sha256": sha(trace)}


def traced_command(base, argv, traced):
    command = ["/usr/bin/strace", "-f", "-yy", "-s", "1024", "-e", "trace=%file",
               "-o", str(base / "trace.log"), *argv] if traced else argv
    return command


def run_logged(base, argv, *, traced):
    command = traced_command(base, argv, traced)
    (base / "argv.json").write_text(json.dumps(command, indent=2) + "\n")
    with (base / "stdout").open("xb") as out, (base / "stderr").open("xb") as err:
        result = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                                close_fds=True, timeout=45, check=False)
    (base / "exit").write_text(f"{result.returncode}\n")
    return result.returncode


def run():
    registration = json.loads((REGISTRATION / "registration.json").read_bytes())
    digest = registration["blind_input_sha256"]
    assert sha(REGISTRATION / "blind-input.json") == digest
    assert (REGISTRATION / "blind-seal.sha256").read_text() == digest + "\n"
    stable_sources = source_inventory()
    reports = {}
    for arm in ("a", "b"):
        directory = PRIVATE / f"sandbox-{arm}"
        prior_finished = (directory / "exit").is_file()
        if not prior_finished:
            directory.mkdir(mode=0o700)
        result = directory / "result"
        if not prior_finished:
            result.mkdir(mode=0o700)
        sandbox = invocation(result, REGISTRATION)
        output = ISOLATED / "isolated-output/blind"
        registered = ISOLATED / "registration"
        entry = [str(Path("/project") / DEPTH_PAIR.relative_to(ROOT)), "replay",
                 "--registration", str(registered), "--out", str(output),
                 "--expected-blind-sha256", digest]
        argv = [*sandbox, "/project/.venv/bin/python", "-I", "-B", *entry]
        if prior_finished:
            # A prior child may have finished before its audit reader was corrected.
            assert json.loads((directory / "argv.json").read_bytes()) == traced_command(directory, argv, True)
            rc = int((directory / "exit").read_text())
        else:
            rc = run_logged(directory, argv, traced=True)
        if rc:
            raise RuntimeError((directory / "stderr").read_text())
        paths = verify_file_access(directory / "trace.log")
        reports[arm] = {**paths, "output_sha256": sha(result / "blind/gate-replay.json")}

    assert reports["a"]["output_sha256"] == reports["b"]["output_sha256"]
    assert reports["a"]["output_sha256"] == sha(OLD_RESULTS / "blind-a/gate-replay.json")
    assert stable_sources == source_inventory()

    denied_dir = PRIVATE / "sandbox-denied"
    denied_dir.mkdir(mode=0o700)
    out = denied_dir / "result"
    out.mkdir(mode=0o700)
    paths = [str(OLD / name) for name in ("instance_geom_ids.i32", "response.raw", "response.json")]
    paths += [str(ISOLATED / "registration/registration.json"), str(OLD_RESULTS / "score/summary.json")]
    program = """import sys
from pathlib import Path
for name in sys.argv[1:]:
    try:
        Path(name).read_bytes()
    except OSError:
        print(Path(name).name)
    else:
        raise AssertionError(name)
"""
    sandbox = invocation(out, REGISTRATION)
    rc = run_logged(denied_dir, [*sandbox, "/project/.venv/bin/python", "-I", "-B",
                                  "-c", program, *paths], traced=True)
    assert rc == 0
    assert len((denied_dir / "stdout").read_text().splitlines()) == len(paths)
    tamper = PRIVATE / "sandbox-tamper"
    tamper.mkdir(mode=0o700)
    tampered_input, tampered_output = (tamper / name for name in ("input", "result"))
    tampered_input.mkdir(mode=0o700)
    tampered_output.mkdir(mode=0o700)
    (tampered_input / "blind-seal.sha256").write_text(digest + "\n")
    (tampered_input / "blind-input.json").write_bytes(b'{"fault":"changed"}\n')
    wrong = invocation(tampered_output, tampered_input)
    rc = run_logged(tamper, [*wrong, "/project/.venv/bin/python", "-I", "-B", *entry], traced=True)
    assert rc != 0 and not (tampered_output / "blind/gate-replay.json").exists()
    assert reports["a"]["data_files"] == reports["b"]["data_files"] == sorted(IN)
    report = {
        "source_file_hashes": stable_sources, "blind_input_sha256": digest, "replays": reports,
        "denied_controls": [Path(path).name for path in paths], "changed_payload_rejected": True,
        "matches_previous_functional_replay": True, "network_namespace_isolated": True,
    }
    (PRIVATE / "sandbox-audit.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"replays": 2, "denied_controls": len(paths), "same": True}))


if __name__ == "__main__":
    run()
