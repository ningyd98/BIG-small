"""Two preregistered historical training inputs, zero captures."""
import gzip, hashlib, json,sys
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'round-g1-continuous-payload-observation-20261125'))
from read_dense_payload import bind_fixture, SOURCE
from read_pose_coverage import native_marker
from cloud_edge_robot_arm.vision.observations import RGBDObservation
from scripts.graduation.g1_training_live_session import _same_exposure
from scripts.graduation.g1_complete_cv_handoff_optics import rigid_pose
import cv2
cv2.setNumThreads(1)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def inputs():
    measure, detector = native_marker(SOURCE)
    for slot in ("dense-fit-01","dense-fit-02"):
        d=Path("experiments/results/g1-continuous-payload-observation-20261125/physical-03")/slot
        receipt=json.loads((d/"sensor-receipt.json").read_bytes())
        index=d/"rgbd-index.json"
        assert sha(index)==receipt["index_sha256"]==json.loads((here/"plan.json").read_bytes())["inputs"][str(index)]
        identity, geometry=bind_fixture(d,receipt)
        rows=json.loads(index.read_bytes())["rows"]
        candidates=[r for r in rows if r["skill"]=="APPROACH" and r["phase"] in ("PRE","FEEDBACK")]
        for row in (candidates[:2] or rows[:1]):
            p=d/row["file"];assert sha(p)==row["file_sha256"]
            f=RGBDObservation.model_validate_json(gzip.decompress(p.read_bytes()))
            robot=row["robot"]; marker=measure(f,geometry)
            valid=identity.matches(f,marker,geometry,robot["physics_step"])
            assert valid
            gate_input=dict(frame_id=f.frame_id,checksum_sha256=f.checksum_sha256,physics_step=robot["physics_step"],sim_time_s=f.sim_time_s,robot=robot)
            _same_exposure(f,robot,gate_input)
            pose=rigid_pose(f,marker,geometry,identity=identity,physics_step=robot["physics_step"])
            yield f,robot,gate_input,dict(slot=slot,approach_rows=len(candidates),stage=row["skill"],phase=row["phase"],raw_sha256=sha(p),source=str(p),frame_id=f.frame_id,step=robot["physics_step"],detector=detector,identity=valid,pose=pose.get("method") if pose else None)
if __name__=="__main__":print(json.dumps([v[-1] for v in inputs()],indent=2))
