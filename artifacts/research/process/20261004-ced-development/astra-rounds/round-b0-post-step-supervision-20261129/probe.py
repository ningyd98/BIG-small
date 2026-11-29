"""Permit precisely the first owned reobservation in the original bounded worker."""
from pathlib import Path
import traceback
import hashlib
import json

here = Path(__file__).resolve().parent
plan = json.loads((here / "plan.json").read_bytes())
source = here.parent / "round-b0-native-plan-wait-clock-20261129/run_wait.py"
assert hashlib.sha256(source.read_bytes()).hexdigest() == plan["evidence_sha256"][str(source.relative_to(Path.cwd()))]
driver = source.read_text()
for old, new in [
    ("o.check_inputs()", """reg=o.read(here/'candidate.json')
assert o.digest(here/'plan.json') == reg['plan_sha256']
for group in ('source_sha256','evidence_sha256'):
    for filename, expected in reg['candidate_sha256'].items():
        if filename in o.PLAN[group]:
            o.PLAN[group][filename] = expected
o.check_inputs()"""),
    ("backend.observe_physics_steps(lambda _: episode.monitor_physics_state())",
     "backend.observe_physics_steps(lambda _: episode.monitor_physics_state(), after_step_capture=episode.poll_step_supervision)"),
    ('terminal=dict(type=type(ex).__name__,reason=str(ex),cause=str(ex.__cause__))',
     'terminal=dict(type=type(ex).__name__,reason=str(ex),cause=str(ex.__cause__),stack=[dict(file=f.filename,name=f.name,line=f.lineno) for f in traceback.extract_tb(ex.__traceback__)])'),
    ('o.PLAN["private_output"]+"-registered"', 'o.PLAN["private_output"]'),
    ("if episode.observation is not None:", "if episode.count >= 2:"),
    ("return initial_capture(*args,**kwargs)", """if episode.observation is None:
                    return initial_capture(*args,**kwargs)
                assert kwargs == {"advance_steps": 1} and not args
                before = backend.total_physics_steps
                obs = initial_capture(*args,**kwargs)
                o.write(out/"reobserve.json",dict(start_step=before,end_step=backend.total_physics_steps,
                    registered_at=runtime.original.registered_at.isoformat(),observation_id=obs.observation_id,
                    captured_at=obs.captured_at.isoformat(),source_binding=episode.tracker._binding_reason(obs)))
                return obs"""),
]:
    assert driver.count(old) == 1
    driver = driver.replace(old, new)
exec(compile(driver, str(source), "exec"), globals())
