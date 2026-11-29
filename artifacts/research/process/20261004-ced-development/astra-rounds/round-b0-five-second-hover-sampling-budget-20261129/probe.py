"""Use the previous bounded hover driver and observe actual publication decisions."""
import hashlib
import json
from pathlib import Path
from cloud_edge_robot_arm.repositories.event_autonomy import visual_supervision

here = Path(__file__).resolve().parent
plan = json.loads((here/"plan.json").read_bytes())
driver, = [Path(p) for p in plan["evidence_sha256"] if p.endswith("/round-b0-hover-supervision-live-clock-20261129/probe.py")]
assert hashlib.sha256(driver.read_bytes()).hexdigest() == plan["evidence_sha256"][str(driver)]
native_observer_decision = visual_supervision.current_supervision_publication
observer_refusals = []

def observed_publication(prior, original, *args, **kwargs):
    accepted = native_observer_decision(prior, original, *args, **kwargs)
    if not accepted:
        observer_refusals.append(dict(at=kwargs["now"].isoformat(), revision=prior.owner_revision,
                                      publication_end=prior.effective_deadline_at.isoformat(),
                                      original_end=original.effective_deadline_at.isoformat()))
    return accepted

import yaml
registered = yaml.safe_load(Path("configs/research/baselines.yaml").read_bytes())["b0"]
assert plan["period_s"] == 5.0 and plan["period_s"] in registered["periods_s"]
assert registered["selected_period_s"] is None
source_text = driver.read_text()
insertion = 'for old, new in ['
assert source_text.count(insertion) == 1
source_text = source_text.replace(insertion, insertion + '\n    ("period=1.0", "period=5.0"),')
limit_code = """    ('assert len(frames)<64', 'assert len(frames) < plan["limits"]["max_camera_calls"]\\n        if hover["active"]:\\n            assert len(frames) - hover.setdefault("camera_count_at_entry", len(frames)) < plan["limits"]["max_in_action_camera_calls"]\\n        else:\\n            assert len(frames) < plan["limits"]["max_pre_action_camera_calls"]'),
"""
source_text = source_text.replace(insertion, insertion + "\n" + limit_code)
needle = 's.enter_context(patch.object(visual_supervision,"derive_supervision",measured_derive))'
assert source_text.count(needle) == 1
source_text = source_text.replace(needle, 's.enter_context(patch.object(visual_supervision,"current_supervision_publication",observed_publication))\n            '+needle)
needle = 'terminal=terminal,supervision_transactions='
assert source_text.count(needle) == 1
source_text = source_text.replace(needle, 'terminal=terminal,observer_refusals=observer_refusals,supervision_transactions=')
exec(compile(source_text, str(driver), "exec"), globals())
