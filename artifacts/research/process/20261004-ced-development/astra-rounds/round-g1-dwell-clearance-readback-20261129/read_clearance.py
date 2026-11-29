"""Offline evaluation of the original current-image and motion checks, with no drive imputation."""
from collections import Counter
import gzip
import json
from pathlib import Path
import subprocess
import sys

from cloud_edge_robot_arm.simulation.mujoco.skill_robot import _DOWNWARD
from cloud_edge_robot_arm.vision.observations import RGBDObservation
from scripts.graduation.g1_complete_cv_clearance import LocalClearance
from scripts.graduation.g1_visibility_trials import device

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"round-g1-same-episode-held-dwell-20261129"))
from run import dense, identity_for, read, sha


def summarize(rows):
    counts=Counter(row["reason"] for row in rows)
    return dict(count=len(rows),reasons=dict(counts),depth_complete=sum(
        r["unknown_pixels"]==0 and r["lost_pixels"]==0 for r in rows),
        first_refusal=next((r for r in rows if r["status"]!="CLEAR"),None),
        first_depth_refusal=next((r for r in rows if r["unknown_pixels"] or r["lost_pixels"]),None))


def replay(plan, case, measure):
    folder=Path(plan["raw"])/case
    rec=read(folder/"sensor-receipt.json")
    reset=read(folder/"native-resets.json")[-1]
    assert reset["phase"]=="END" and reset["error"] is None and reset["episode_id"]==rec["episode_id"]
    identity,g=identity_for(reset["parameters"]["requested"]["scenario_id"],reset["episode_id"])
    template,=[Path(n) for n in plan["inputs"] if n.endswith("/cvfix-t02/allocation.json")]
    alloc=read(template)
    cert=LocalClearance(g,Path(g["asset_path"]),alloc["calibration_directory"],
        calibration_sha256=alloc["calibration_sha256"],isolated_scene=True,optical_identity=identity)
    rows=[]
    index=read(folder/"rgbd-index.json")["rows"]
    entry=next(r["robot"] for r in index if r["skill"]=="LIFT")
    x,y,z=entry["tcp_position_m"]
    target=[x,y,max(.16,z+.10)]
    try:
        for row in index:
            m=row["robot"]
            assert "handoff" not in m
            f=folder/row["file"]
            assert sha(f)==row["file_sha256"]
            im=RGBDObservation.model_validate_json(gzip.decompress(f.read_bytes()))
            marker=measure(im,g)
            assert identity.matches(im,marker,g,m["physics_step"])
            skill,phase=row["skill"],row["phase"]
            if skill=="GRASP" and phase=="POST":
                observed=cert.observe_payload_frame(im,marker,m,skill,phase)
                assert observed["relation"]=="held"
                continue
            # Native grasp has no Cartesian dispatch target. The LIFT reference
            # is the vertical target used by the captured original skill.
            verdict=cert.check(im,marker,m,skill,target if skill=="LIFT" else None,_DOWNWARD,phase=phase)
            depth=verdict.get("depth",{})
            carried=depth.get("carried_surface_evidence") or {}
            rows.append(dict(skill=skill,phase=phase,step=m["physics_step"],status=verdict["status"],
                    reason=verdict["reason"],unknown_pixels=depth.get("unknown_pixels"),
                    near_pixels=depth.get("nearer_returns"),lost_pixels=depth.get("lost_or_farther_static"),
                    unmatched_uv=depth.get("unmatched_pixels_uv"),raster_pixels=depth.get("robot_raster_surface_pixels"),
                    carried_projection=bool(carried),relation=(verdict.get("payload_observation") or {}).get("relation")))
    finally:
        cert.close()
    return dict(rows=rows,groups={phase:summarize([r for r in rows if r["phase"]==phase])
                                 for phase in ("PRE","FEEDBACK","DWELL")})


if __name__=="__main__":
    plan=read(HERE/"plan.json")
    assert subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()==plan["baseline"]
    for name,digest in plan["inputs"].items():
        assert sha(Path(name))==digest,name
    raw=Path(plan["raw"])
    for name,digest in read(raw/"seal.json").items():
        assert sha(raw/name)==digest,name
    measure,_=dense.native_marker(dense.SOURCE)
    with device(Path("experiments/results/g1-visibility-pose-repair-20261124")):
        results={key:replay(plan,"g1-lift-grid-"+key,measure) for key in ("04","05","06")}
    assert sum(len(v["rows"])+1 for v in results.values())==320
    print(json.dumps(results,sort_keys=True,allow_nan=False))
