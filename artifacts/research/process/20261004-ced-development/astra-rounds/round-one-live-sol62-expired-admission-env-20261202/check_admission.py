"""Check both values of the ordinary Sol admission switch with transport disabled."""

import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
RECOVERY = HERE.parent / "round-one-live-sol62-expired-refusal-20261202"
sys.path.insert(0, str(RECOVERY))
from run_expired import PRIVATE, forbid_network, original  # noqa: E402


def main():
    assert sys.flags.isolated and sys.dont_write_bytecode and Path.cwd() == ROOT
    sys.addaudithook(forbid_network)
    condition = os.environ.get("BIGSMALL_VLM_ALLOW_PAID_CALL", "").lower() == "true"
    assert os.environ.get("REAL_MOTION_DISPATCH_ENABLED", "false").lower() == "false"
    digests = json.loads((HERE / "plan.json").read_bytes())["inputs_sha256"]
    assert all(
        hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == value
        for name, value in digests.items()
    )
    assert not (PRIVATE / "paid" / "raw").exists() and not (PRIVATE / "paid.claim").exists()
    base = original.pair.base
    path = Path("data/model_control.db").resolve()
    service = base.ModelControlService(
        repository=base.SQLiteModelProfileRepository(path),
        secret_store=base.create_secret_store(path),
    )
    identifier = service.repository.get_active_profile_id()
    profile = service.get_profile(identifier)
    planner = service.visual_planner()
    expected = {"reasoning_effort": "low", "max_completion_tokens": 4096}
    observed = dict(planner.model_snapshot.generation_parameters)
    assert observed == expected
    try:
        ready = base.load_planner()
    except base.Refusal as exc:
        assert not condition and str(exc) == "SINGLE_CLOUD_REQUEST_NOT_ADMITTED"
        allowed = False
    else:
        assert (
            condition
            and ready.allow_paid
            and ready.model_snapshot.digest() == planner.model_snapshot.digest()
        )
        allowed = True
    assert condition == allowed == planner.allow_paid
    print(
        json.dumps(
            {
                "configured_switch": condition,
                "planner_allow_paid": planner.allow_paid,
                "original_admission_passed": allowed,
                "profile_identifier": identifier,
                "enabled": profile.enabled,
                "secret_present": profile.secret_present,
                "model": profile.model_name,
                "endpoint": profile.base_url,
                "path": profile.chat_completions_path,
                "generation": observed,
                "snapshot_sha256": planner.model_snapshot.digest(),
                "requests": 0,
            },
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
