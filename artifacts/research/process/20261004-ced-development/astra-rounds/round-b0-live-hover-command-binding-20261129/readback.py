"""Check exact motion parameters, original frame binding refusal, and the sealed branch."""
import hashlib
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

here = Path(__file__).resolve().parent
parent = here.parent / "round-b0-live-hover-state-binding-20261129"
plan = json.loads((here / "plan.json").read_bytes())
for path, expected in (plan["evidence_sha256"] | plan["source_sha256"]).items():
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == expected, path
# Execute the hash-pinned state/frame reader with this run's own plan and raw directory.
reader = (parent / "readback.py").read_text()
prior_checks = subprocess.check_output(
    [sys.executable, "-c", "__file__=" + repr(str(here / "readback.py")) + "\n" + reader],
    text=True,
)
report = json.loads(prior_checks)
out = Path(plan["private_output"])
candidate_file = out / "candidate.json"
candidate = json.loads(candidate_file.read_bytes())
clock = json.loads((out / "clock.json").read_bytes())
i = clock["routes"][0]["source_record"]["input"]
endpoint, = [Path(p) for p in plan["evidence_sha256"] if p.endswith("/endpoint.public.json")]
params = json.loads(endpoint.read_bytes())["params"]
s = candidate["step"]
assert s["parameters"] == params and s["timeout_ms"] == 5000
assert s["skill"] == candidate["source_step"]["skill"] == "MOVE_ABOVE"
assert candidate["before"] == candidate["after"] == report["matched_integration_state"]
obs = i["online"]["observation"]
inputs = candidate["inputs"]
for k, obs_key in (("observation_id","observation_id"), ("observation_checksum_sha256","checksum_sha256"),
                   ("episode_id","episode_id"), ("calibration_version","calibration_version")):
    assert inputs[k] == obs[obs_key]
assert candidate["outcome"] == "first_refusal" and "binding_hash" not in candidate
assert candidate["error"] == "ValueError('original absolute/frame deadline expired or future')"
registered = datetime.fromisoformat(i["original"]["registered_at"])
captured = datetime.fromisoformat(obs["captured_at"])
assert captured < registered and i["publication"]["grounding"] is None
report.update(candidate_sha256=hashlib.sha256(candidate_file.read_bytes()).hexdigest(),
              candidate_parameters=params, timeout_ms=s["timeout_ms"],
              candidate_input_digest=candidate["input_digest"], policy_digest=candidate["policy_digest"],
              candidate_bound=False, binding_failure=candidate["error"],
              registered_after_capture_s=(registered-captured).total_seconds())
print(json.dumps(report, indent=2))
