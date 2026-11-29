"""Read the original state and directional criteria on two transport trajectories."""
import json
import sys
from pathlib import Path
import numpy as np
from scripts.graduation import g1_complete_cv_payload as gate
from scripts.graduation.g1_complete_cv_clearance import LocalClearance

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/"round-g1-same-episode-held-dwell-20261129"))
from run import dense,identity_for,read,sha
p=read(here/"plan.json")
for f,h in p["inputs"].items():
    assert sha(Path(f))==h,f
results=[]
for root in map(Path,p["raw"]):
    seal=read(root/"seal.json")
    def bound(name):
        key="g1-lift-grid-04/"+name
        assert sha(root/key)==seal[key]
        return read(root/key)
    reset=bound("native-resets.json")[-1]
    identity,g=identity_for(reset["parameters"]["requested"]["scenario_id"],reset["episode_id"])
    cert=LocalClearance(g,Path(p["asset"]),dense.ROOT/dense.PRIVATE/"calibration-gpu-01",calibration_sha256=identity.calibration_sha256,isolated_scene=True,optical_identity=identity)
    try:
        model=cert.payload_gate.motion
        data=cert.payload_gate.data["MOVE_TO_REGION"]
        refs=data["references"]
        for row,c in zip(bound("rgbd-index.json")["rows"],bound("actual-gates.json")["checks"],strict=True):
            if c["step"] not in (2224,2232):continue
            robot=row["robot"];v=c["verdict"];pose=v["payload_observation"]["pose"]
            assert c["frame_id"]==pose["frame_id"]==robot["frame_id"] and c["checksum"]==pose["checksum_sha256"]==robot["checksum_sha256"]
            q,f,dq,df=[np.array(robot[k]) for k in ("joint_positions_rad","finger_positions_m","joint_velocities_rad_s","finger_velocities_m_s")]
            h=robot["handoff"];act=np.r_[h["effective_joint_target_rad"],h["effective_finger_target_m"]]
            cen,rot,anchor,e,basis=[np.array(pose[k]) for k in ("center_m","rotation","anchor_object_m","anchor_error_object_m","basis_error_object")]
            state=gate.state_features(model,np.r_[q,f][None],np.r_[dq,df][None],act[None],cen[None],rot[None])[0]
            wrist=model.solids(q[None],f[None],cen[None],rot[None])[-1][0]
            axes=abs(wrist.T@rot); err=np.zeros_like(state)
            err[-12:-9]=axes@(e+basis@abs(anchor));err[-9:]=(axes@basis).ravel()
            rate,drive=gate.tcp_directions(model,state[None]);rates,drives=data["vectors"]
            a=gate.direction_compatible(rate[0],rates,.0025);b=gate.direction_compatible(drive[0],drives,.00025)
            groups=np.split((abs(refs-state)+err)/gate.SCALES,np.cumsum(gate.GROUPS)[:-1],axis=1)
            norms=sum(x.max(axis=1)**2 for x in groups);near=norms<=1
            chosen=gate.match(state,err,refs,a&b)
            assert chosen==v["short_motion"].get("reference") and ((chosen is None)==(v["short_motion"]["reason"]=="payload_state_outside_continuous_training_domain"))
            results.append(dict(source=root.name,step=c["step"],rate_mm_s=(1000*rate[0]).tolist(),drive_mm=(1000*drive[0]).tolist(),refs=len(refs),state=int(near.sum()),state_rate=int((near&a).sum()),state_drive=int((near&b).sum()),all=int((near&a&b).sum()),reference=chosen))
    finally:
        cert.close()
assert len(results)==4
print(json.dumps(results,indent=2))
