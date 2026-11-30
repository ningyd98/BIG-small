"""Launch the sole registered development recovery through the normal CLI."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / ".git").exists())
plan = json.loads((HERE / "plan.json").read_bytes())
conditions = plan["conditions"]
environment = {"PATH": os.defpath, "LANG": "C.UTF-8", "MUJOCO_GL": "egl", "PYOPENGL_PLATFORM": "egl"}
with (ROOT / plan["shared_egl"]).open("rb") as lease:
    fcntl.flock(lease, fcntl.LOCK_EX)
    for name, expected in (plan["inputs"] | plan["source_hashes"]).items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"registered source drift: {name}")
    if any(os.path.lexists(conditions[key]) for key in ("allocation", "output")):
        raise ValueError("allocation or output has already started")
    if shutil.disk_usage(ROOT).free < conditions["budgets"]["min_free_bytes"]:
        raise ValueError("free space below frozen minimum")
    if time.clock_gettime_ns(time.CLOCK_BOOTTIME) <= 0:
        raise ValueError("missing boot clock")
    cmd = [sys.executable, "-I", "-B", str(ROOT / "scripts/generate_rgbd_protocol_evidence.py"),
           "--protocol", plan["generation"], "--assignment", conditions["assignment"],
           "--attempt", str(conditions["attempt"])]
    result = subprocess.run(cmd, cwd=ROOT, env=environment, capture_output=True, check=True)
    ready = json.loads(result.stdout)
    if not (ready["eligible"] is True and ready["status"] == "PREFLIGHT_ONLY"
            and ready["protocol_hash"] == plan["protocol_hash"] and ready["actual_calls"] == 0
            and ready["attempted"] == 1 and ready["budgets"] == conditions["budgets"]):
        raise ValueError("unexpected live preflight")
    with (HERE / "actual-cli.json").open("xb") as output, (HERE / "actual-stderr.log").open("xb") as err:
        run = subprocess.run(cmd + ["--execute-once", "--expected-protocol-hash", plan["protocol_hash"],
                                    "--output", conditions["output"]], cwd=ROOT, env=environment,
                             stdout=output, stderr=err, check=False)
    raise SystemExit(run.returncode)
