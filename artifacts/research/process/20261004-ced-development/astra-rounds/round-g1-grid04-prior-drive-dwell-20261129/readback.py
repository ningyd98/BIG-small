"""Score the sealed per-step observations without importing a simulator."""
import hashlib
import json
import math
from itertools import groupby
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


plan = read(HERE/"plan.json")
plan["output"] = plan["mechanical"]
raw = Path(plan["output"])
attempt = read(raw/"attempt.json")
assert attempt == dict(plan_sha256=sha(HERE/"plan.json"), driver_sha256=sha(HERE/"recover.py"))
capture = Path(plan["capture"])
seals = read(capture/"capture-seal.json")["sealed_sha256"]
summary = {}
for slot, cut in plan["cutoffs"].items():
    folder = raw/slot
    source = capture/("g1-lift-grid-"+slot)
    paths = [source/name for name in ("native-resets.json","native-commands.json","rgbd-index.json")]
    for path in paths:
        assert sha(path) == seals[str(path.relative_to(capture))]
    resets, commands, index = map(read, paths)
    feedback = [row["robot"] for row in index["rows"] if row["skill"]=="LIFT"]
    gate, = [r for r in feedback if r["physics_step"]==cut]
    receipt = read(folder/"receipt.json")
    counts = read(folder/"sensor-counts.json")
    seq = gate["native_last_command_seq"]
    candidate=read(folder/"candidate.json")
    assert candidate["prior_target"]==commands[seq-1]["applied_target_positions_rad"]!=receipt["retained_target"]
    assert candidate["optical"]["source_seq"]==seq-1==339 and candidate["optical"]["source_step"]==commands[seq-2]["physics_step"]
    assert receipt["retained_target"]==commands[seq-2]["applied_target_positions_rad"]==candidate["command"]["applied_target_positions_rad"]
    assert receipt["last_seq"]==candidate["command"]["command_seq"]==seq+1==341 and receipt["cut"]==cut
    entry = feedback[0]["tcp_position_m"]
    assert entry == receipt["tcp_entry"]
    z0 = resets[-1]["result"]["physics_state"]["object_position_m"][2]
    assert z0 == receipt["reset_z"] and sha(folder/"hold.jsonl")==receipt["hold_sha256"]
    states = [json.loads(line) for line in (folder/"hold.jsonl").read_bytes().splitlines()]
    assert len(states) == receipt["hold_steps"]+1
    assert counts == dict(capture_attempts=0,updates=cut+len(states))
    heights, drifts, speeds, good = [], [], [], []
    reason = "window_complete"
    for i,s in enumerate(states):
        assert s["physics_step"]==cut+i and abs(s["sim_time_s"]-(cut+i)/240)<1e-9
        pairs = {tuple(sorted(p)) for p in s["contact_pairs"]}
        contact_ok = pairs == {tuple(sorted((side+"_finger_geom","object_geom"))) for side in ("left","right")}
        heights.append(s["object_position_m"][2]-z0)
        drifts.append(math.dist(entry[:2],s["tcp_position_m"][:2]))
        speeds.append(math.hypot(*s["object_linear_velocity_m_s"]))
        omega = math.hypot(*s["object_angular_velocity_rad_s"])
        if not contact_ok or s["gripper_open"] or s["estop_engaged"]:
            reason = "contact_gripper_or_estop"
        elif drifts[-1]>.001:
            reason = "corridor"
        if reason!="window_complete":
            assert i==len(states)-1
        good.append(reason=="window_complete" and heights[-1]>=.05 and speeds[-1]<=.02 and omega<=.5)
    assert receipt["reason"]==reason and (reason!="window_complete" or len(states)==241)
    runs = [list(run) for state,run in groupby(range(len(good)),key=good.__getitem__) if state]
    first = next((run[0]+120 for run in runs if len(run)>=121),None)
    prior=[json.loads(line) for line in Path(plan["old_hold"]).read_bytes().splitlines()]
    assert len(states)==len(prior)
    assert {k:v for k,v in states[0].items() if k!="episode_id"}=={k:v for k,v in prior[0].items() if k!="episode_id"}
    max_delta=max(math.dist(a["tcp_position_m"],b["tcp_position_m"]) for a,b in zip(states,prior,strict=True))
    summary[slot] = dict(trigger=cut,terminal=reason,max_tcp_change_mm=1000*max_delta,prefix_commands=seq,checked_shutters=receipt["anchors"],
                         hold_steps=len(states)-1,first_half_second_offset=first,
                         longest_stable_s=max((len(r)-1 for r in runs),default=0)/240,
                         min_height_mm=1000*min(heights),max_xy_mm=1000*max(drifts),
                         final_speed_mm_s=1000*speeds[-1],
                         files={p.name:sha(p) for p in sorted(folder.iterdir())})
print(json.dumps(dict(attempt_sha256=sha(raw/"attempt.json"),cases=summary),indent=2))
