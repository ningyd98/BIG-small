"""Observe the registered owner's first evidence gate without changing its verdict."""
from pathlib import Path

import hashlib
import json
import mujoco
import numpy as np

round_dir = Path(__file__).resolve().parent
config = json.loads((round_dir / "plan.json").read_bytes())
source = round_dir.parent / "round-b0-native-plan-wait-clock-20261129" / "run_wait.py"
assert hashlib.sha256(source.read_bytes()).hexdigest() == config["evidence_sha256"][str(source.relative_to(Path.cwd()))]


def observe_gate(episode, backend, out):
    original = episode.require_native_action_evidence

    def measured(contract, step, *, boundary):
        model, data = backend._model, backend._data
        flags = mujoco.mjtState.mjSTATE_INTEGRATION
        state = np.empty(mujoco.mj_stateSize(model, flags))
        mujoco.mj_getState(model, data, state, flags)
        observation = episode.observation
        record = dict(
            boundary=boundary, physics_step=backend.total_physics_steps,
            state_sha256=hashlib.sha256(state.tobytes()).hexdigest(),
            state_width=len(state), commands=len(backend.command_records),
            pending=len(backend._pending_joint_targets),
            backend_episode=backend._episode_id, observation_episode=observation.episode_id,
            observation_id=observation.observation_id, observation_checksum=observation.checksum_sha256,
            step=step.model_dump(mode="json"), contract_step=contract.steps[0].model_dump(mode="json"),
        )
        with (out / "gate-state.json").open("x") as stream:
            json.dump(record, stream, indent=2)
        return original(contract, step, boundary=boundary)

    return measured


driver = source.read_text()
for old, new in [
    ("o.check_inputs()", """amendment=json.loads((here/'plan-amendment.json').read_bytes())
assert o.digest(here/'plan.json') == amendment['plan_sha256']
assert o.PLAN['evidence_sha256'][amendment['file']] == amendment['old']
o.PLAN['evidence_sha256'][amendment['file']] = amendment['new']
o.check_inputs()"""),
    ('o.PLAN["private_output"]+"-registered"', 'o.PLAN["private_output"]'),
    ('initial_capture=episode.recapture', '''s.enter_context(patch.object(episode,"require_native_action_evidence",observe_gate(episode,backend,out)))
            initial_capture=episode.recapture'''),
]:
    assert driver.count(old) == 1
    driver = driver.replace(old, new)
exec(compile(driver, str(source), "exec"), globals())
