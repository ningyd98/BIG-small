"""Permit precisely the first owned reobservation in the original bounded worker."""
from pathlib import Path
import traceback
import hashlib
import json

here = Path(__file__).resolve().parent
plan = json.loads((here / "plan.json").read_bytes())
source = here.parent / "round-b0-native-plan-wait-clock-20261129/run_wait.py"
assert hashlib.sha256(source.read_bytes()).hexdigest() == plan["evidence_sha256"][str(source.relative_to(Path.cwd()))]
import mujoco
import numpy as np
from unittest.mock import patch
from cloud_edge_robot_arm.vision import owner_registration

def registered_file(suffix):
    filename, = [f for f in plan["evidence_sha256"] if f.endswith(suffix)]
    path = Path(filename)
    assert hashlib.sha256(path.read_bytes()).hexdigest() == plan["evidence_sha256"][filename]
    return path

helper = registered_file("/round-b0-live-hover-command-binding-20261129/probe.py").read_text()
helper = helper[helper.index("class PreviewFinished"):helper.index("driver = old.read_text()")]
helper = helper.replace('result["binding_hash"] = binding.binding_hash', 'result.update(binding_hash=binding.binding_hash, created=binding.created_at.isoformat(), expires=binding.valid_until.isoformat())')
exec(compile(helper, "sealed_candidate_preview", "exec"))
reference = json.loads(registered_file("/acquisition-8/source-frame.json").read_bytes())["observation"]
drafts = []
driver = source.read_text()
for old, new in [
    ("backend.observe_physics_steps(lambda _: episode.monitor_physics_state())",
     "backend.observe_physics_steps(lambda _: episode.monitor_physics_state(), after_step_capture=episode.poll_step_supervision)"),
    ('terminal=dict(type=type(ex).__name__,reason=str(ex),cause=str(ex.__cause__))',
     'terminal=dict(type=type(ex).__name__,reason=str(ex),cause=str(ex.__cause__),stack=[dict(file=f.filename,name=f.name,line=f.lineno) for f in traceback.extract_tb(ex.__traceback__)])'),
    ('o.PLAN["private_output"]+"-registered"', 'o.PLAN["private_output"]'),
    ("initial_capture=episode.recapture", """orig_worker=episode.run_worker_online
            def remember(draft):
                drafts.append(draft)
                return orig_worker(draft)
            s.enter_context(patch.object(episode,"run_worker_online",remember))
            initial_capture=episode.recapture"""),
    ("if episode.observation is not None:", "if episode.count >= 2:"),
    ("return initial_capture(*args,**kwargs)", """if episode.observation is None:
                    return initial_capture(*args,**kwargs)
                assert kwargs == {"advance_steps": 1} and not args
                before = backend.total_physics_steps
                obs = initial_capture(*args,**kwargs)
                raw_obs=obs.model_dump(mode="json")
                for key in ("source","scene_id","calibration_version","intrinsics","camera_to_world","width","height","depth_convention","rgb_png_base64","depth_float32_base64","valid_mask_base64"):
                    assert raw_obs[key] == reference[key], key
                assert obs is episode.observation and obs.episode_id == backend._episode_id == issued[0][2]
                assert obs.observation_id != issued[0][0] and obs.episode_id != reference["episode_id"]
                assert obs.captured_at > runtime.original.registered_at and not backend.command_records
                issued.append((obs.observation_id,obs.checksum_sha256,obs.episode_id))
                collect_candidate(episode,backend,out,drafts[0],runtime.original.contract.steps[0])
                o.write(out/"reobserve.json",dict(start_step=before,end_step=backend.total_physics_steps,
                    registered_at=runtime.original.registered_at.isoformat(),observation_id=obs.observation_id,
                    captured_at=obs.captured_at.isoformat(),source_binding=episode.tracker._binding_reason(obs)))
                return obs"""),
]:
    assert driver.count(old) == 1
    driver = driver.replace(old, new)
exec(compile(driver, str(source), "exec"), globals())
