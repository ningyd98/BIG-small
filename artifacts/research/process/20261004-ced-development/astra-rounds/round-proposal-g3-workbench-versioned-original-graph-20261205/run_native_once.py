"""Run one isolated native graph fixture with a time and output bound."""

import argparse
import json
import os
import signal
import subprocess
import time
from pathlib import Path

MAX_BYTES = 512 * 1024**2
TIME_LIMIT_S = 120


def usage(root):
    return sum(path.stat().st_size for path in root.rglob("*") if path.is_file())


def main(workspace, case, checkout):
    case.mkdir(mode=0o700)
    started = time.monotonic()
    script = Path(__file__).with_name("native_v4.py")
    runner_env = {
        "PATH": "/usr/bin:/bin",
        "LANG": "C.UTF-8",
        "PYTHONDONTWRITEBYTECODE": "1",
        "LIBGL_ALWAYS_SOFTWARE": "1",
        "PYTHONPATH": os.pathsep.join((str(checkout / "src"), str(checkout))),
    }
    with (case / "native.stdout").open("xb") as stdout, (case / "native.stderr").open("xb") as stderr:
        child = subprocess.Popen(
            [str(workspace / ".venv" / "bin" / "python"), str(script), str(workspace), str(case / "native")],
            cwd=checkout, env=runner_env, stdout=stdout, stderr=stderr, start_new_session=True,
        )
        exceeded = None
        while child.poll() is None:
            if time.monotonic() - started >= TIME_LIMIT_S:
                exceeded = "wall_time"
            elif usage(case) >= MAX_BYTES:
                exceeded = "output_limit"
            if exceeded:
                os.killpg(child.pid, signal.SIGTERM)
                try:
                    child.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    os.killpg(child.pid, signal.SIGKILL)
                    child.wait()
                break
            time.sleep(0.05)
    total = usage(case)
    elapsed = time.monotonic() - started
    if total > MAX_BYTES:
        exceeded = exceeded or "output_limit"
    if elapsed > TIME_LIMIT_S:
        exceeded = exceeded or "wall_time"
    receipt = {
        "native_exit_code": child.returncode,
        "output_bytes": total,
        "elapsed_s": elapsed,
        "output_limit_bytes": MAX_BYTES,
        "wall_limit_s": TIME_LIMIT_S,
        "limit_reached": exceeded,
    }
    (case / "run-limits.json").write_text(json.dumps(receipt, sort_keys=True, indent=2) + "\n")
    return 1 if exceeded else child.returncode


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("case", type=Path)
    parser.add_argument("checkout", type=Path)
    args = parser.parse_args()
    raise SystemExit(main(args.workspace, args.case, args.checkout))
