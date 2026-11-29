"""Compare the original loaded-motion gate with the first proposed integration input."""
import json
from pathlib import Path
import sys
import numpy as np
from scripts.graduation.g1_complete_cv_clearance import LocalClearance,_covers

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/"round-g1-same-episode-held-dwell-20261129"))
from run import dense,identity_for,read,sha,legacy

p=read(here/"plan.json")
for f,h in p["inputs"].items():
    assert sha(Path(f))==h
raw=Path(p["old_live"])
seal=read(raw/"seal.json")
def bound(name):
    key="g1-lift-grid-04/"+name
    assert sha(raw/key)==seal[key]
    return read(raw/key)
idx=bound("rgbd-index.json")
reset=bound("native-resets.json")[-1]
identity,g=identity_for(reset["parameters"]["requested"]["scenario_id"],reset["episode_id"])
row,=[r for r in idx["rows"] if r["robot"]["physics_step"]==p["trigger"]]
enc=row["robot"]
check,=[r for r in bound("actual-gates.json")["checks"] if r["frame_id"]==enc["frame_id"]]
assert check["verdict"]["status"]=="CLEAR" and check["two_consecutive"]
held=check["verdict"]["payload_observation"]
assert held["relation"]=="held" and held["pose"]["checksum_sha256"]==enc["checksum_sha256"]
folder=Path(p["mechanical"])/"04"
files=read(here/"mechanical.public.json")["cases"]["04"]["files"]
for f,h in files.items():
    assert sha(folder/f)==h
first=read(folder/"first-control.json")
assert first["tick"]==check["step"] and first["seq"]==enc["native_last_command_seq"]+1
q,f,dq,df=[np.array(enc[k]) for k in ("joint_positions_rad","finger_positions_m","joint_velocities_rad_s","finger_velocities_m_s")]
assert first["q"]==np.r_[q,f].tolist()
h=enc["handoff"]
candidate=h|dict(effective_joint_target_rad=first["ctrl"][:7],effective_finger_target_m=first["ctrl"][7:])
cert=LocalClearance(g,Path(p["xml"]),dense.ROOT/dense.PRIVATE/"calibration-gpu-01",
                    calibration_sha256=identity.calibration_sha256,isolated_scene=True,optical_identity=identity)
try:
    def volume(box,pad):
        assert not np.any(pad)
        return any(_covers(box.corners(),*cert.maps[k],0.) for k in ("panel-primary","panel-start"))
    entry=next(r["robot"]["tcp_position_m"] for r in idx["rows"] if r["skill"]=="LIFT")
    target=np.array([entry[0],entry[1],max(.16,entry[2]+.1)])
    def assess(hand):
        return legacy.plain(cert.payload_gate.check("LIFT",q,f,dq,df,hand,held,volume,
                            allow_grasp_station_contact=False,native_target=target))
    original=assess(h)
    assert original==check["verdict"]["short_motion"]
    result=assess(candidate)
    assert assess(None)["reason"]=="missing_active_payload_drive"
finally:
    cert.close()
print(json.dumps(dict(original=original,candidate_motion_only=result,source=check["frame_id"],sequence=[340,341]),indent=2))
