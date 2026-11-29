"""Check seals, every camera frame, the witnessed feedback and the actual stop."""
import json
from pathlib import Path
from hashlib import sha256
from cloud_edge_robot_arm.vision.observations import RGBDObservation

here=Path(__file__).resolve().parent
def read(path,expected=None):
    blob=path.read_bytes()
    if expected:
        assert sha256(blob).hexdigest()==expected
    return json.loads(blob)
plan=read(here/'plan.json')
for path,digest in plan['inputs'].items():
    assert sha256(Path(path).read_bytes()).hexdigest()==digest
root=Path('experiments/results/g1-complete-cv-repair-20261125')
case=root/'batches'/plan['label']/'cvfix-t01'
raw=case/'instance'
receipt=read(raw/'receipt.json')
a=read(case/'allocation.json',receipt['allocation_sha256'])
assert read(case/'attempt.json',receipt['claim_sha256'])['attempt']==1
tree=root/'builds'/a['runtime_build_sha256']/'runtime-source'
lock=read(tree/'runtime-build.json',a['runtime_build_sha256'])
file='scripts/graduation/g1_t01_fixed_solver_entry.json'
old=read(tree/file,lock['runtime_files_sha256'][file])
seal=read(raw/'acquisition-seal.json',receipt['capture_sha256'])
run=read(raw/'run.json',seal['run_sha256'])
idx=read(raw/'pixel-index.json',seal['index_sha256'])
for item in idx['frames']:
    f=RGBDObservation.model_validate(read(raw/item['file'],item['file_sha256']))
    assert f.frame_id==item['frame_id'] and f.checksum_sha256==item['checksum_sha256']
local=read(raw/'local-clearance-seal.json')
assert local['acquisition_seal_sha256']==receipt['capture_sha256']
rows=read(raw/'local-clearance.json',local['local_clearance_sha256'])['rows']
repaired,=[r for r in rows if r['physics_step']==184 and r['phase']=='FEEDBACK']
witness, = [r for r in rows if (r["physics_step"],r["phase"],r["skill"]) == (1640,"FEEDBACK","LIFT")]
expected = read(here.parent/"round-g1-t01-cross-edge-clearance-20261129/candidate.public.json")["selected"][0]
motion = witness["evidence"]["short_motion"]
assert witness["status"] == expected["status"] == "CLEAR"
assert motion["reference"] == expected["reference"] == 315
assert motion["minimum_gap_m"] == expected["gap_m"]
assert not any(r.get("evidence",{}).get("short_motion",{}).get("reference")==315
               for r in rows if r["frame_id"] != witness["frame_id"] and r["skill"]=="LIFT" and r["evidence"].get("short_motion"))
reached=[r for r in rows if (r["physics_step"],r["phase"],r["skill"])==(2672,"FEEDBACK","LIFT")]
if reached:
    recovered,=reached
    expected_pose=read(here.parent/"round-g1-t01-cross-edge-clearance-20261129/candidate.public.json")["selected"][-1]
    assert recovered["status"]==expected_pose["status"]=="CLEAR"
    assert recovered["evidence"]["short_motion"]["minimum_gap_m"]==expected_pose["gap_m"]
    assert recovered["evidence"]["payload_observation"]["pose"]["method"]=="id8_cross_validated_edges"
else:
    assert receipt["actual_physics_steps"] < 2672
trace=read(case/'lift-qualification-trace.json')
assert trace['entry_observable_source_sha256']==old['source_sha256']
frames=trace['frames']
assert frames and frames[0]["phase"] == "PRE"
assert frames[0]["state"] == old["native_entry_state"]
assert run["safe_stop"]["success"] and run["safe_stop"]["details"]["physics_steps"] == 0
rows = read(Path(plan["packet"]).with_name("trajectory.json"))["rows"]
steps = trace["before_integrations"]
ref_hold=read(Path(plan["packet"]).with_name("trajectory.json"))["hold"]["physics_step"]
assert ref_hold == 2944
first_difference=None
matched=0
for i,state in enumerate(steps):
    assert state["physics_step"] == rows[i]["step"]
    same = state["integration"][1:17] == rows[i]["q"]
    if state["physics_step"] <= ref_hold:
        assert same, state["physics_step"]
        matched += 1
    elif not same and first_difference is None:
        first_difference=state["physics_step"]
assert receipt["actual_physics_steps"] == 1504 + len(steps)
post=run["actions"][3]["post"]
vision_seal=read(raw/"online-vision-seal.json")
assert vision_seal["acquisition_sha256"]==receipt["capture_sha256"]
vision=read(raw/"online-vision.json",vision_seal["online_vision_sha256"])
measurement=vision["frames"][post["frame_id"]]["measurement"]
assert measurement["checksum"]==post["checksum_sha256"]
post_measurement={k:measurement[k] for k in ("frame_id","checksum","observed_ids","selected_id","usable","reason","object_center_world_m")}
print(json.dumps(dict(post_measurement=post_measurement,receipt_sha256=sha256((raw/"receipt.json").read_bytes()).hexdigest(),
    generation=a["runtime_build_sha256"], calibration=a["calibration_sha256"], acquisition=receipt["capture_sha256"],
    steps=receipt["actual_physics_steps"],camera=read(case/"qualification-native-camera.json"),stored=len(idx["frames"]),
    actions=[(r["skill"],r["status"]) for r in run["actions"]], clearance_at_184=repaired["status"],
    recovered_frame=reached[0]["frame_id"] if reached else None,reached_candidate=bool(reached),return_evidence=run["actions"][3]["return_evidence"],
    witnessed_frame=witness["frame_id"],witnessed_reference=motion["reference"],witnessed_gap_m=motion["minimum_gap_m"],
    new_entry_step=old["step"],exact_entry_state=True, matched_preintegration_qpos=matched, reference_hold_step=ref_hold, first_postbranch_q_difference=first_difference, post_conditions=run["actions"][3]["post"]["conditions"],
    lift_feedback_count=sum(f["phase"]=="FEEDBACK" for f in frames),
    last_feedback=[{k:f[k] for k in ("frame_id","phase","status","reason","motion")} for f in frames[-2:]],
    stop=receipt["stop"],safe_stop=run["safe_stop"]["details"], formal=0, hardware=0,remote=0),indent=2))
