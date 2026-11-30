"""Check the evidence bytes produced by the only registered B03 attempt."""
from pathlib import Path
import json
import hashlib
import math

HERE=Path(__file__).resolve().parent
ROOT=Path.cwd()
P=ROOT/"experiments/results/g1-b03-q-normal-prefix-20261130"
I=P/"batch/b03-q/instance"
def read(p):
    return json.loads(p.read_bytes())
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    reg=read(HERE/"registration.public.json")
    receipt=read(I/"receipt.json")
    claim=I.parent/"attempt.json"
    assert sha(claim)==receipt["claim_sha256"]
    assert read(claim)["attempt"]==1 and receipt["id"]=="b03-q"
    assert receipt["allocation_sha256"]==reg["allocation_sha256"]==sha(I.parent/"allocation.json")
    assert receipt["batch_sha256"]==reg["batch_sha256"]==sha(P/"batch/allocation.json")
    for name,key in [("acquisition-seal","capture"),("backend-commands","full_commands"),("reset-observed","reset"),("imports","imports"),("started","started"),("camera-setup","camera_setup")]:
        assert sha(I/(name+".json"))==receipt[key+"_sha256"]
    seal=read(I/"acquisition-seal.json")
    for name,key in [("run","run"),("online-audit","audit"),("pixel-index","index"),("offline-truth","truth")]:
        assert sha(I/(name+".json"))==seal[key+"_sha256"]
    idx=read(I/"pixel-index.json")
    for row in idx["frames"]:
        frame=read(I/row["file"])
        assert sha(I/row["file"])==row["file_sha256"]
        assert all(frame[k]==row[k] for k in ("frame_id","checksum_sha256"))
        assert frame["episode_id"]==idx["episode"] and frame["scene_id"]==idx["scene"]
    truth=read(I/"offline-truth.json")
    assert truth["episode"]==idx["episode"] and truth["scene"]==idx["scene"]
    assert [s["physics_step"] for s in truth["samples"]]==list(range(121))
    assert truth["samples"][0]["object_geom_position_m"]==[.4462,.00855,.035]
    rot=truth["samples"][0]["object_geom_rotation_row_major"]
    yaw=math.degrees(math.atan2(rot[3],rot[0]))
    assert abs(yaw+1.49)<1e-10
    r=read(I/"run.json"); commands=read(I/"backend-commands.json")
    assert r["stop"]==receipt["stop"] and r["safe_stop"]["success"] and r["safe_stop"]["details"]["physics_steps"]==0
    assert all(x["status"]=="NOT_RUN" for x in r["actions"])
    assert [(x["type"],x["physics_step"]) for x in commands]==[("hold_current_joints",120),("emergency_stop",120)]
    assert receipt["action_commands"]==[] and r["lease_summary"]["lease_released"] is True
    owner=read(P/"owner-evidence.json")
    assert owner["claim_sha256"]==sha(claim) and owner["resets"]==1 and owner["grasp"]==[None]
    stack=next(x["stop_stack"] for x in read(I/"online-audit.json") if "stop_stack" in x)
    assert [x["function"] for x in stack[-2:]]==["frozen_red_geometry","pinned"]
    summary=dict(episode=idx["episode"],scene=idx["scene"],reset_center_m=truth["samples"][0]["object_geom_position_m"],
        yaw_deg=yaw,reset_count=1,steps=receipt["actual_physics_steps"],states=len(truth["samples"]),
        frame_roles=[(x["label"],x["physics_step"]) for x in idx["frames"]],camera_requests=owner["requests"],
        stop=receipt["stop"],command_types=[x["type"] for x in commands],dispatches=0,
        first_return_held=None,first_eight=None,stop_stack=stack,safe_stop_zero_steps=True,
        lease=r["lease_summary"],formal=0,independent_scores=0,hardware=0,
        sources_sha256={str(p.relative_to(P)):sha(p) for p in sorted([*I.glob("*.json"),*I.glob("frames/*.json"),claim,P/"owner-evidence.json"])})
    print(json.dumps(summary,sort_keys=True,indent=2))
if __name__=="__main__": main()
