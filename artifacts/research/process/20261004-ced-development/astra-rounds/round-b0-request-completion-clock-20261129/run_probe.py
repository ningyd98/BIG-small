"""Run the pinned previous native harness against the registered clock implementation."""
import hashlib
import json
from pathlib import Path

here=Path(__file__).resolve().parent
reg=json.loads((here/"live-registration.json").read_bytes())
assert hashlib.sha256((here/"plan.json").read_bytes()).hexdigest()==reg["plan_sha256"]
old=here.parent/"round-b0-native-plan-wait-clock-20261129"/"run_wait.py"
plan=json.loads((here/"plan.json").read_bytes())
assert hashlib.sha256(old.read_bytes()).hexdigest()==plan["evidence_sha256"][str(old.relative_to(Path.cwd()))]
s=old.read_text()
def substitute(a,b):
    global s
    assert s.count(a)==1
    s=s.replace(a,b)
substitute("o.check_inputs()",'''for path,h in reg["candidate_sha256"].items():
    assert o.digest(Path(path)) == h, path
    for group in ("source_sha256", "evidence_sha256"):
        if path in o.PLAN[group]:
            o.PLAN[group][path]=h
o.check_inputs()''')
substitute('o.PLAN["private_output"]+"-registered"', 'o.PLAN["private_output"]')
substitute('steps=[]; frames=[]; calls=[]; issued=[]','steps=[]; frames=[]; calls=[]; issued=[]; stamps=[]')
substitute('initial_capture=episode.recapture','''clock=episode.wait_clock
            advance=clock.advance_wait_until
            def timed(cutoff):
                before=time.monotonic()
                start=backend.total_physics_steps
                try:
                    return advance(cutoff)
                finally:
                    stamps.append(dict(cutoff=cutoff,start_mono=before,end_mono=time.monotonic(),
                                       start_step=start,end_step=backend.total_physics_steps))
            s.enter_context(patch.object(clock,"advance_wait_until",timed))
            initial_capture=episode.recapture''')
substitute('terminal=terminal,period_s=period','terminal=terminal,applied_waits=stamps,period_s=period')
exec(compile(s,str(old),"exec"),globals())
