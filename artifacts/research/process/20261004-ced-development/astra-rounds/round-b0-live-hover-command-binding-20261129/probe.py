"""Observe the production grounding candidate; stop before the first publication."""
import json
from pathlib import Path
from unittest.mock import patch

import mujoco
import numpy as np
from cloud_edge_robot_arm.vision import owner_registration

here = Path(__file__).resolve().parent
previous = here.parent / "round-b0-live-hover-state-binding-20261129"
config = json.loads((here / "plan.json").read_bytes())
import hashlib
old = previous / "probe.py"
assert hashlib.sha256(old.read_bytes()).hexdigest() == config["evidence_sha256"][str(old.relative_to(Path.cwd()))]


class PreviewFinished(Exception):
    pass


def collect_candidate(episode, backend, out, draft, step):
    result = {}
    bind = owner_registration.bind_step_grounding

    def inspected(original, **kw):
        candidate = kw["grounded_step"]
        result.update(step=candidate.model_dump(mode="json"), inputs=kw["grounding_inputs"].to_payload(),
                      policy_digest=kw["grounding_policy"].digest(), input_digest=kw["grounding_inputs"].digest(),
                      source_step=original.requirements[step.step_id].original_step.model_dump(mode="json"))
        binding = bind(original, **kw)
        result["binding_hash"] = binding.binding_hash
        raise PreviewFinished

    def state_digest():
        mask = mujoco.mjtState.mjSTATE_INTEGRATION
        values = np.empty(mujoco.mj_stateSize(backend._model, mask))
        mujoco.mj_getState(backend._model, backend._data, values, mask)
        return hashlib.sha256(values.tobytes()).hexdigest()

    result["before"] = state_digest()
    with patch.object(owner_registration, "bind_step_grounding", inspected):
        try:
            type(episode).prepare_worker_step(episode, step, draft)
        except PreviewFinished:
            result["outcome"] = "bound_before_publication"
        except Exception as exc:
            result.update(outcome="first_refusal", error=repr(exc))
        else:
            raise AssertionError("unexpected publication")
    result["after"] = state_digest()
    with (out / "candidate.json").open("x") as stream:
        json.dump(result, stream, indent=2)


driver = old.read_text()
start = driver.index('    ("o.check_inputs()"')
end = driver.index("    ('o.PLAN", start)
driver = driver[:start] + driver[end:]
driver = driver.replace('return original(contract, step, boundary=boundary)',
                        'collect_candidate(episode, backend, out, drafts[0], step)\n        return original(contract, step, boundary=boundary)')
driver = driver.replace('s.enter_context(patch.object(episode,"require_native_action_evidence"',
'''run_worker=episode.run_worker_online
            def remember(draft):
                drafts.append(draft)
                return run_worker(draft)
            s.enter_context(patch.object(episode,"run_worker_online",remember))
            s.enter_context(patch.object(episode,"require_native_action_evidence"''')
drafts = []
exec(compile(driver, str(old), "exec"), globals())
