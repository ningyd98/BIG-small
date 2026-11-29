"""Join original online pose estimates to held, post-step labels; report each branch."""
from collections import defaultdict
import gzip
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree

import numpy as np
from cloud_edge_robot_arm.vision.observations import RGBDObservation


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def summarize(rows):
    valid = [r for r in rows if "top_mm" in r]
    return dict(gate_images=len(rows), valid=len(valid),
                top_p90_mm=float(np.percentile([r["top_mm"] for r in valid],90)) if valid else None,
                max_top_mm=max((r["top_mm"] for r in valid),default=None),
                max_center_mm=max((r["center_mm"] for r in valid),default=None),
                max_rotation_deg=max((r["rotation_deg"] for r in valid),default=None),
                beyond_center=sum(r["center_mm"]>r["center_bound_mm"] for r in valid),
                beyond_rotation=sum(r["rotation_deg"]>r["rotation_bound_deg"] for r in valid))


p = read(Path(__file__).with_name("plan.json"))
for f,h in p["inputs"].items():
    assert sha(Path(f))==h,f
geom=ElementTree.parse(p["asset"]).find(".//body[@name='object']/geom[@name='object_geom']")
assert geom.get("type")=="box" and geom.get("pos","0 0 0")=="0 0 0"
half_z=float(geom.get("size").split()[2])
results={}
for branch, path in p["cases"].items():
    root=Path(path)
    seal=read(root/"seal.json")
    def bound(name):
        key="g1-lift-grid-04/"+name
        f=root/key
        assert sha(f)==seal[key]
        return f
    idx=read(bound("rgbd-index.json"))
    labels=read(bound("offline-physics.json"))["frame_labels"]
    gates=read(bound("actual-gates.json"))
    receipt=read(bound("sensor-receipt.json"))
    assert receipt["index_sha256"]==sha(bound("rgbd-index.json"))
    groups=defaultdict(list)
    rows=[]
    seen=set()
    for row, label, gate in zip(idx["rows"],labels,gates["checks"],strict=True):
        enc=row["robot"]
        f=bound(row["file"])
        assert sha(f)==row["file_sha256"]
        im=RGBDObservation.model_validate_json(gzip.decompress(f.read_bytes()))
        assert im.frame_id==enc["frame_id"]==label["frame_id"]==gate["frame_id"] and im.frame_id not in seen
        seen.add(im.frame_id)
        assert im.checksum_sha256==enc["checksum_sha256"]==label["checksum_sha256"]==gate["checksum"]
        assert im.sim_time_s==enc["camera_encoder_sim_time_s"]==enc["sim_time_s"]
        assert im.scene_id==idx["scene_id"]==receipt["scene_id"]
        assert im.episode_id==idx["episode_id"]==receipt["episode_id"]
        assert (row["skill"],row["phase"])==(gate["stage"],gate["phase"])
        assert gate["step"]==enc["physics_step"]==label["physics_step"]
        v=gate["verdict"]
        pose=v.get("payload_observation",v).get("pose")
        r=dict(step=gate["step"],frame_id=im.frame_id,status=v.get("status"),phase=row["phase"],stage=row["skill"])
        if pose:
            assert pose["frame_id"]==im.frame_id and pose["checksum_sha256"]==im.checksum_sha256
            assert pose["ids"] and set(pose["ids"])<={7,8} and pose["dense_plane_samples"]>0 and pose["plane_inliers"]>0
            c=np.array(pose["center_m"])-label["center_m"]
            R=np.asarray(pose["rotation"])
            T=np.asarray(label["rotation"])
            angle=np.arccos(np.clip((np.trace(R.T@T)-1)/2,-1,1))
            r.update(top_mm=float(np.linalg.norm(c+half_z*(R[:,2]-T[:,2]))*1000),
                     center_mm=float(np.linalg.norm(c)*1000),rotation_deg=float(np.rad2deg(angle)),
                     center_bound_mm=pose["center_error_m"]*1000,
                     rotation_bound_deg=float(np.rad2deg(pose["rotation_error_rad"])))
        rows.append(r)
        groups[row["skill"]+"/"+row["phase"]].append(r)
    assert rows[-1]["status"]=="BLOCKED" and gates["first_refusal"]
    results[branch]=dict(exposures=len(receipt["camera_calls"]),all=summarize(rows),
                         phases={k:summarize(v) for k,v in groups.items()}, first_refusal=rows[-1],rows=rows)
print(json.dumps(results,indent=2))
