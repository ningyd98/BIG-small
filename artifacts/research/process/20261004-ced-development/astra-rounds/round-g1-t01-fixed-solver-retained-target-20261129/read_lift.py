"""Read continuous support, pose, joint limits and contacts from the full mechanical path."""
import hashlib
import json
from pathlib import Path
import numpy as np

here = Path(__file__).resolve().parent
plan = json.loads((here/"plan.json").read_bytes())
out = Path(plan["output"])
seal = json.loads((out/"seal.json").read_bytes())
data = (out/"3072/trajectory.json").read_bytes()
assert hashlib.sha256(data).hexdigest()==seal["3072"]
tape=json.loads(data)
prior_root=Path(plan["prior"])
prior_data=(prior_root/"3072/trajectory.json").read_bytes()
prior_seal=json.loads((prior_root/"seal.json").read_bytes())
assert hashlib.sha256(prior_data).hexdigest()==prior_seal["3072"]
prior=json.loads(prior_data)
assert prior["rows"][:1441] == tape["rows"][:1441]
assert prior["hold"]["type"]=="hold_current_joints" and tape["hold"]["type"]=="joint_target"
assert prior["hold"]["command_seq"]==tape["hold"]["command_seq"]

rows=tape["rows"]
assert [r["step"] for r in rows]==list(range(1632,3313))
assert tape["hold"]["physics_step"]==3072 and tape["hold"]["accepted"] and all(r["closed"] for r in rows)
rt=Path(plan["runtime"])
entry=json.loads((rt/"scripts/graduation/g1_t01_fixed_solver_entry.json").read_bytes())
goal=np.array([entry["target"][k] for k in "xyz"])
tcp=np.array([r["tcp"] for r in rows])
center=np.array([r["center"] for r in rows])
bottom=np.array([r["bottom_m"]-r["table_m"] for r in rows])
# Rotation matrix of the original registered WXYZ quaternion (sqrt(1/2),0,sqrt(1/2),0).
down=np.array([[0,0,1],[0,1,0],[-1,0,0]])
def angles(rotations):
    return np.degrees(np.arccos(np.clip((np.trace(rotations,axis1=-2,axis2=-1)-1)/2,-1,1)))
orientation=angles(np.array([r["tcp_rotation"] for r in rows])@down.T)
error=np.linalg.norm(tcp-goal,axis=1)
contacts=[{tuple(sorted(x)) for x in r["contacts"]} for r in rows]
fingers={tuple(sorted(("object_geom",f))) for f in ("left_finger_geom","right_finger_geom")}
table=("object_geom","table")
allowed=fingers|{table}
q=np.array([r["q"][:7] for r in rows])
limits=np.array(rows[0]["joint_ranges"])
assert limits.shape==(7,2)
def first(mask):
    hits=np.flatnonzero(mask)
    return int(hits[0])+1632 if len(hits) else None
def sustained(mask):
    failures=np.flatnonzero(~np.array(mask,dtype=bool))
    i=int(failures[-1])+1 if len(failures) else 0
    return 1632+i if i<len(rows) else None
def summary(step):
    i=step-1632
    return dict(step=step,object_rise_mm=1000*(center[i,2]-center[0,2]),bottom_clearance_mm=1000*bottom[i],
        tcp_error_mm=1000*error[i],orientation_error_deg=orientation[i],bilateral=fingers<=contacts[i],
        table_contact=table in contacts[i],object_speed_mm_s=1000*np.linalg.norm(rows[i]["object_speed"]))
release=np.array([table not in c and bottom[i]>0 and fingers<=c for i,c in enumerate(contacts)])
joint_margin=np.minimum(q-limits[:,0],limits[:,1]-q)
hold=center[1440:]
print(json.dumps(dict(seal=seal,prior_seal=prior_seal,matched_entry_through_terminal_samples=1441,terminal_command_seq=tape["hold"]["command_seq"],physical_steps=3312,matched_live_lift_steps=96,lift_reference_ticks=1320,settle_ticks=120,hold_ticks=240,
    sustained_off_table_with_bilateral_step=sustained(release),first_missing_bilateral=first([not fingers<=c for c in contacts]),
    unexpected_contacts=sorted(set.union(*contacts)-allowed),first_unexpected_contact=first([bool(c-allowed) for c in contacts]),
    minimum_joint_margin_rad=float(joint_margin.min()),first_outside_joint_range=first((joint_margin<0).any(axis=1)),
    within_pose_tolerances_until_hold_from=sustained(((error<=.005)&(orientation<=5))[:1441]),
    first_hold_step_outside_pose_tolerances=first((np.arange(len(rows))>=1440)&((error>.005)|(orientation>5))),
    sustained_within_original_pose_tolerances=sustained((error<=.005)&(orientation<=5)), first_50mm_rise_step=first(center[:,2]-center[0,2]>=.05),
    milestones=[summary(k) for k in (1632,1728,2280,2952,3072,3312)],
    maximum_center_excursion_during_hold_mm=float(1000*np.linalg.norm(hold-hold[0],axis=1).max()),
    formal=0,independent_score=0,new_exposures=0,remote=0,hardware=0),indent=2))
