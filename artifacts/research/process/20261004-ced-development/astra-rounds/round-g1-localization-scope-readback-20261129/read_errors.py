"""Rebuild the registered top-centre metric and retain unavailable exposures."""
import base64
from collections import defaultdict
import hashlib
import json
import math
import struct
from pathlib import Path
import numpy as np

def read(path,digest=None):
    data=path.read_bytes()
    if digest and hashlib.sha256(data).hexdigest()!=digest:
        raise ValueError(str(path))
    return json.loads(data)

plan=read(Path(__file__).with_name("plan.json"))
for path,h in plan["inputs"].items():
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==h
blind=Path(plan["blind"])
bs=read(blind/"seal.json")
other=blind.parent/"blind-two"
assert bs==read(other/"seal.json")
packets={}
for key,h in bs["packets"].items():
    name=key+".json"
    packet=read(blind/name,h)
    assert read(other/name,h)==packet
    for row in packet:
        assert row["frame_id"] not in packets
        packets[row["frame_id"]]=row
assert len(packets)==bs["n_frames"]
def stats(rows):
    values=[x for x in rows if x is not None]
    return dict(captured=len(rows),valid=len(values),coverage=len(values)/len(rows) if rows else None,
                p90_mm=float(np.quantile(values,.9)) if values else None,
                above_10mm=sum(x>10 for x in values))
arms=defaultdict(list)
out={}
for k,path in enumerate(plan["cases"]):
    raw=Path(path)
    receipt=read(raw/"receipt.json")
    acq=read(raw/"acquisition-seal.json",receipt["capture_sha256"])
    idx=read(raw/"pixel-index.json",acq["index_sha256"])
    truth=read(raw/"offline-truth.json",acq["truth_sha256"])
    assert idx["allocation_sha256"]==truth["allocation_sha256"]==receipt["allocation_sha256"]
    assert idx["episode"]==truth["episode"]==receipt["physical_reset"]["episode_id"]
    assert idx["scene"]==truth["scene"]
    if k>=8:
        s=read(raw/"online-vision-seal.json")
        assert s["acquisition_sha256"]==receipt["capture_sha256"]
        measurements=read(raw/"online-vision.json",s["online_vision_sha256"])["frames"]
        allocation=read(raw.parent/"allocation.json",receipt["allocation_sha256"])
    groups=defaultdict(list)
    reasons=defaultdict(int)
    for f in idx["frames"]:
        fid=f["frame_id"]
        frame=read(raw/f["file"],f["file_sha256"])
        state=truth["samples"][f["physics_step"]]
        assert frame["frame_id"]==fid and frame["checksum_sha256"]==f["checksum_sha256"]
        assert state["physics_step"]==f["physics_step"] and state["sim_time_s"]==frame["sim_time_s"]
        assert state["episode_id"]==frame["episode_id"]==truth["episode"] and frame["scene_id"]==truth["scene"]
        if k<8:
            r=packets.pop(fid)
            assert all(r[key]==f[key] for key in ("file_sha256","physics_step","checksum_sha256"))
            assert r["time"]==frame["sim_time_s"]
            xyz=r["top_m"] if r["usable"] else None
            if xyz is not None:
                assert r["selected_id"] in r["usable_ids"] and str(r["selected_id"]) in r["per_id"]
            reason=r["reason"]
        else:
            item=measurements.get(fid)
            r=item["measurement"] if item else {}
            xyz=r.get("object_top_world_m") if r.get("usable") else None
            reason=r.get("reason","no_online_measurement")
            if item:
                assert r["checksum"]==f["checksum_sha256"] and r["episode_id"]==truth["episode"] and r["sim_time_s"]==frame["sim_time_s"]
                assert r["scene_id"]==truth["scene"] and r["asset_sha256"]==allocation["asset_sha256"]
            if xyz is not None:
                selected=r["selected_id"]
                assert selected in r["usable_ids"] and str(selected) in allocation["geometry"]["development_dual"]["markers"]
                src=next(x for x in r["by_id"][str(selected)]["depth_samples"] if x["valid"])
                x,y=src["pixel"]
                depth=struct.unpack_from("<f",base64.b64decode(frame["depth_float32_base64"]),4*(y*frame["width"]+x))[0]
                assert math.isfinite(depth) and depth==src["optical_z_m"] and depth>0
        err=None
        if xyz is None:
            reasons[reason]+=1
        else:
            rot=np.array(state["object_geom_rotation_row_major"]).reshape(3,3)
            target=state["object_geom_position_m"]+rot[:,2]*state["object_half_extent_m"][2]
            err=1000*math.dist(xyz,target)
            assert math.isfinite(err)
        groups["all"].append(err)
        groups[f["label"].split("/")[0]].append(err)
    label=raw.parent.name
    out[label]=dict(all=stats(groups["all"]),lift=stats(groups["LIFT"]),unavailable=reasons)
    if k<8:
        arms[receipt["arm"]].extend(groups["all"])
assert not packets
pooled={k:stats(v) for k,v in arms.items()}
assert sorted((s["captured"],s["valid"],round(s["p90_mm"],3)) for s in pooled.values())==[(384,376,2.676),(394,386,2.765)]
print(json.dumps(dict(formal_by_arm=pooled,by_case=out),indent=2))
