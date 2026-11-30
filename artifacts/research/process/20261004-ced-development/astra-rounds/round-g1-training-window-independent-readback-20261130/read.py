"""Independent post-run diagnostic. No backend, renderer, authorizer or worker is constructed."""
import argparse
import ast
import hashlib
import json
from pathlib import Path

import mujoco
import numpy as np
from cloud_edge_robot_arm.research.native_full_horizon_originals import _restore_frame
from cloud_edge_robot_arm.simulation.mujoco.training_slot_journal import read_slot_evidence

HERE = Path(__file__).resolve().parent
TOL = np.repeat([.10, .10, .003, .030, .025, .035], [7, 7, 2, 2, 3, 3])
COSINE = np.cos(np.deg2rad(18))


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def load(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def model_and_refs():
    pins = load(HERE / "plan.json")["inputs"]
    paths = [Path(next(k for k in pins if k.endswith(ext))) for ext in (".xml", ".npz")]
    for path in paths:
        require(sha(path) == pins[str(path)], "frozen kinematic source changed")
    with np.load(paths[1], allow_pickle=False) as f:
        refs = {k: f[k] for k in f if k.endswith("__clamped_spline")}
    return mujoco.MjModel.from_xml_path(str(paths[0])), refs


def vectors(model, rows):
    data = mujoco.MjData(model)
    site = model.site("tcp").id

    def fk(q):
        data.qpos[:7] = q
        mujoco.mj_kinematics(model, data)
        return data.site_xpos[site].copy()

    out = []
    for state in rows:
        q, v, fingers, df, center, tcp = [np.asarray(state[k], dtype=float) for k in
            ("joint_positions_rad", "joint_velocities_rad_s", "finger_positions_m",
             "finger_velocities_m_s", "object_geom_position_m", "tcp_position_m")]
        require([a.shape for a in (q,v,fingers,df,center,tcp)] ==
                [(7,),(7,),(2,),(2,),(3,),(3,)], "invalid mechanical dimensions")
        p = fk(q)
        require(np.allclose(tcp, p, rtol=0, atol=1e-6), "recorded TCP and frozen FK disagree")
        out.append(np.r_[q,v,fingers,df,p-center,(fk(q+v/240)-p)*240])
    matrix = np.array(out)
    require(matrix.shape == (9,24) and np.isfinite(matrix).all(), "invalid nine endpoint matrix")
    return matrix


def motion(a):
    v = a[:,-3:]
    speed = np.linalg.norm(v,axis=1)
    return dict(speed_mm_s=(1000*speed).tolist(), vz_mm_s=(1000*v[:,2]).tolist(),
                band=bool(((speed>.0025)&(speed<=.020)).all()), down=bool((v[:,2]<0).all()),
                direction=bool((speed>0).all() and (v@v[0]>=COSINE*speed*speed[0]).all()))


def endpoint_results(a, rows, opens):
    m=motion(a)
    vel=a[:,-3:]
    out=[]
    for i,(state,opened) in enumerate(zip(rows,opens,strict=True)):
        sp=m["speed_mm_s"][i]
        cosine=None if sp==0 or not np.linalg.norm(vel[0]) else float(np.clip(
            np.dot(vel[i],vel[0])/(np.linalg.norm(vel[i])*np.linalg.norm(vel[0])),-1,1))
        angle=None if cosine is None else float(np.rad2deg(np.arccos(cosine)))
        reasons=[]
        if sp<=2.5: reasons.append("speed_at_or_below_2.5_mm_s")
        if sp>20: reasons.append("speed_above_20_mm_s")
        if vel[i,2]>=0: reasons.append("not_downward")
        if cosine is None: reasons.append("direction_undefined")
        elif cosine<COSINE: reasons.append("direction_exceeds_18_deg")
        if opened is not True: reasons.append("command_open_unknown" if opened is None else "command_closed")
        if min(state["finger_positions_m"])<.035: reasons.append("finger_below_35_mm")
        if any(sorted(pair)!=["object_geom","table"] for pair in state["contact_pairs"]):
            reasons.append("precontact_or_forbidden_contact")
        out.append(dict(step=state["physics_step"],offset=i,speed_mm_s=sp,vz_mm_s=m["vz_mm_s"][i],
                        angle_to_trigger_deg=angle,reasons=reasons))
    return out


def match(a,b):
    v,w=a[:,-3:],b[:,-3:]
    s,t=np.linalg.norm(v,axis=1),np.linalg.norm(w,axis=1)
    return bool((np.abs(a-b)<=TOL).all() and (s>.0025).all() and (t>.0025).all()
                and ((v*w).sum(1)>=COSINE*s*t).all())


def first_window(trace, raw, evidence, meter):
    states=trace["states"]
    origin=trace["identity"]["physics_step"]
    ep=trace["identity"]["episode_id"]
    require(states and not trace["errors"], "missing states or trace error")
    by_step={}
    mechanical={}
    for r in raw["physics"]:
        k=r["physics_step"]
        require(k not in mechanical, "duplicate independent physics step")
        mechanical[k]=r["post_state_payload"]
    for i,s in enumerate(states):
        k=s["physics_step"]
        require(k==origin+i and s["episode_id"]==ep and
                abs(s["sim_time_s"]-trace["identity"]["sim_time_s"]-i/240)<1e-9,
                "state clock or episode differs")
        require(k in mechanical and all(mechanical[k].get(key)==val for key,val in s.items()),
                "trace differs from independent mechanical original")
        by_step[k]=s
    last=max(by_step)
    terminal=trace["terminal"]
    require(terminal["physics_step"]==last==max(mechanical)==raw["total_physics_steps"]
            and terminal["episode_id"]==ep and terminal["sim_time_s"]==by_step[last]["sim_time_s"]
            and meter["returned"]["physics"]==last,"trace tail differs from physical, terminal or meter clock")
    expected=set(range(origin,last,8))
    recorded={f["physics_step"] for f in trace["feedback"]}
    require(trace["feedback"] and expected<=recorded<=expected|{last},"empty or missing feedback grid")
    anchor=None
    distances=[]
    frames=set()
    for i,f in enumerate(trace["feedback"]):
        k=f["physics_step"]
        require(k==origin+i*8 and k in by_step and f["episode_id"]==ep and
                f["sim_time_s"]==by_step[k]["sim_time_s"], "feedback clock differs")
        if f["outcome"]!="returned":
            require(f["outcome"]=="rejected" and k==last,"unexplained terminal sample")
            require(i==len(trace["feedback"])-1,"feedback after rejection")
            break
        require(f["frame_id"] and f["frame_id"] not in frames,"repeated feedback frame")
        frames.add(f["frame_id"])
        dist=np.linalg.norm(np.array(by_step[k]["tcp_position_m"])-[f["target"][axis] for axis in "xyz"])
        require(np.isfinite(dist),"nonfinite feedback distance")
        distances.append([k,float(dist)])
        if anchor is None and dist<=.015:
            anchor=k
    end=meter["window_end"]
    require(end==(None if anchor is None else anchor+8),"meter differs from reconstructed first window")
    require(evidence["first_stop"]==meter["stop"] and bool(meter["stop"]), "stop reason differs")
    if end is None or max(by_step)<end:
        return dict(status="REFUSAL_BEFORE_WINDOW" if end is None else "REFUSAL_IN_WINDOW",
                    stop=meter["stop"], distances=distances), []
    require(max(by_step)==end and trace["terminal"]["physics_step"]==end,"continued past boundary or wrong terminal")
    status="WINDOW_BOUNDARY" if meter["stop"]=="first training window complete" else "OTHER_REFUSAL_AT_ENDPOINT"
    return dict(status=status,stop=meter["stop"],distances=distances,start=anchor,end=end),[by_step[k] for k in range(anchor,end+1)]


def slot(paths, expected, model, refs):
    cleanup, inventory, journal, recipe_path, allocation, tree = map(Path,paths)
    root=inventory.parent
    inventory_data=load(inventory)["files"]
    def verified(name):
        path=(root/name).resolve()
        require(path.is_relative_to(root.resolve()) and sha(path)==inventory_data[name]["sha256"],"original changed: "+name)
        return load(path)
    raw=verified("partial-originals.json")
    progress=load(cleanup)["progress"]
    meter=progress["training_resource_receipt"]
    journal_state=read_slot_evidence(journal)
    with journal.open() as stream:
        identity=json.loads(next(stream))["identity"]
        journal_last=next((line for line in reversed(stream.readlines()) if line.strip()),None)
    require(journal_last and json.loads(journal_last).get("reason")==meter["stop"],"original journal stop differs")
    require(journal.name==identity["allocation_sha256"]+".jsonl" and identity["slot"]==expected==meter["slot"],
            "ledger slot or allocation differs")
    require(journal_state["terminal"] and not journal_state["partial_tail"] and
            journal_state["retained_requests"]==meter["used"] and journal_state["retained_returns"]==meter["returned"]
            and journal_state["reserved"]==meter["reserved"] and not meter["journal_error"],"incomplete ledger or resource conflict")
    e=progress.get("training_approach_result")
    if not e or "trace" not in e:
        return dict(status="NO_APPROACH_TRACE",stop=meter["stop"],identity=identity,eligible=False)
    t=e["trace"]; ident=t["identity"];ep=ident["episode_id"]
    require(ident["case"]==expected==e["slot"] and ident["role"]=="train" and ident["requested_episode"]==ep,
            "foreign trace or slot")
    owner=raw["identity"]["owner_identity"]
    for field,key in (("job_id","job"),("run_id","run"),("worker_id","worker"),("lease_id","lease"),("attempt","attempt")):
        require(owner[field]==identity[key],"worker lease identity differs")
    require(raw["identity"]["episode_id"]==owner["episode_id"]==ep and raw["identity"]["assignment_id"]==identity["run"]
            and raw["reset_count"]==1 and raw["reset_metadata"]["scenario"]["seed"]=={"fit-a":90101,"fit-b":90102}[expected],
            "foreign raw episode, slot seed or reset")
    r,rows=first_window(t,raw,e,meter)
    r.update(identity=identity,episode=ep,files={str(p):sha(p) for p in (cleanup,inventory,journal)},eligible=False)
    expected_frames={f["frame_id"]:f for f in t["feedback"] if f["outcome"]=="returned"}
    optical=verified("training-optical-actions.json")
    gates=[v for v in optical["events"] if v.get("skill")=="APPROACH" and "gate_ms" in v]
    live_feedback=[g for g in gates if g["phase"]=="FEEDBACK" and g["status"]=="CLEAR" and g.get("reason") is None]
    trace_feedback=[f for f in t["feedback"] if f["outcome"]=="returned"]
    require([(g["physics_step"],g["frame_id"]) for g in live_feedback]==
            [(f["physics_step"],f["frame_id"]) for f in trace_feedback],
            "independent optical events differ from trace feedback sequence")
    original_pre=[v for v in gates if v["phase"]=="PRE"]
    require(len(original_pre)==1 and original_pre[0]["physics_step"]==ident["physics_step"]
            and original_pre[0]["status"]=="CLEAR" and original_pre[0].get("reason") is None,"missing original PRE")
    pre=original_pre[0]
    native=e["native_pre"]
    require(native["job_id"]==identity["job"] and native["lease_id"]==identity["lease"]
            and native["step"]==ident["physics_step"] and native["episode_id"]==ep
            and native["frame_id"]==pre["frame_id"] and native["checksum_sha256"]==pre["checksum_sha256"],
            "foreign native PRE or lease")
    require(pre["frame_id"] not in expected_frames,"reused PRE frame")
    expected_frames[pre["frame_id"]]=pre
    seen=set()
    for aid,name in raw["frame_sources"].items():
        meta=verified(name); payload=meta["frame"].get("observation_payload") or {}
        fid=payload.get("frame_id")
        if fid not in expected_frames:continue
        observation=_restore_frame(root,meta)["observation_payload"]
        f=expected_frames[fid]
        if fid==pre["frame_id"]:
            require(aid==native["acquisition_id"] and observation["calibration_version"]==native["calibration_version"],
                    "foreign PRE acquisition or calibration")
        feedback=verified(f"frames/{aid}/feedback.json")
        require(fid not in seen and observation["episode_id"]==ep and observation["sim_time_s"]==f["sim_time_s"]
                and observation["checksum_sha256"]==f["checksum_sha256"]==feedback["checksum_sha256"]
                and feedback["physics_step"]==f["physics_step"] and feedback["acquisition"]["sha256"]==inventory_data[name]["sha256"],
                "wrong acquisition, clock, checksum or repeated frame")
        enc=verified(f"frames/{aid}/exposure-encoders.json")
        gate=[g for g in gates if g["frame_id"]==fid]
        require(len(gate)==1 and gate[0]["status"]=="CLEAR" and gate[0].get("reason") is None
                and gate[0]["physics_step"]==f["physics_step"] and gate[0]["sim_time_s"]==f["sim_time_s"]
                and gate[0]["checksum_sha256"]==f["checksum_sha256"] and enc["frame_id"]==fid
                and enc["physics_step"]==f["physics_step"] and enc["checksum_sha256"]==f["checksum_sha256"],
                "acquisition lacks bound clearance or exposure encoders")
        seen.add(fid)
    require(seen==set(expected_frames),"missing original exposure")
    if rows:
        a=vectors(model,rows);r.update(motion=motion(a),rows24=a.tolist(),templates=[k for k,b in refs.items() if match(a,b)])
        r["open_fingers"]=all(min(s["finger_positions_m"])>=.035 for s in rows)
        r["precontact"]=all(all(sorted(pair)==["object_geom","table"] for pair in s["contact_pairs"]) for s in rows)
        cmds=[c["command_payload"] for c in raw["commands"]]
        require([c["command_seq"] for c in cmds]==list(range(1,len(cmds)+1)) and
                all(c["episode_id"]==ep for c in cmds), "incomplete command sequence or foreign command")
        backend_path=tree/"src/cloud_edge_robot_arm/simulation/mujoco/backend.py"
        recipe_for_reset=load(recipe_path)
        require(sha(backend_path)==recipe_for_reset["source_hashes"]["src/cloud_edge_robot_arm/simulation/mujoco/backend.py"],
                "reset command source hash differs")
        reset_impl=next(n for n in ast.walk(ast.parse(backend_path.read_bytes()))
                        if isinstance(n,ast.FunctionDef) and n.name=="reset" and
                        any(isinstance(z,ast.Assign) and ast.unparse(z)=="self._gripper_open = True" for z in n.body))
        reset_open=bool(reset_impl and raw["reset_count"]==1)
        open_states=[]
        for s in rows:
            prev=[c for c in cmds if c["episode_id"]==ep and c.get("accepted") and c.get("type")=="gripper"
                  and c["physics_step"]<s["physics_step"]]
            open_states.append(prev[-1].get("target_open") if prev else reset_open)
        r["endpoints"]=endpoint_results(a,rows,open_states)
        r["first_failed_endpoint"]=next((point for point in r["endpoints"] if point["reasons"]),None)
        r["prior_open_command"]=open_states
        r["mechanical_window_pass"]=bool(r["status"]=="WINDOW_BOUNDARY" and all(r["motion"][g] for g in ("band","down","direction"))
                                         and r["open_fingers"] and r["precontact"] and all(x is True for x in open_states))
        r["command_open_unknown"]=any(x is None for x in open_states)
    from cloud_edge_robot_arm.research.training_execution_release import verify_consumed
    recipe=load(recipe_path)
    r["release_verified"]=False
    try:
        require(recipe["settings"]["registered_training_slot"]==expected,"release slot differs")
        verify_consumed(recipe,cleanup.parent)
        r["release_verified"]=True
    except (ValueError,OSError,KeyError,RuntimeError) as exc:
        r["release_reason"]=str(exc)
    settings=recipe["settings"]
    from scripts.graduation.g1_complete_worker import native_reset_ids
    from scripts.graduation.g1_training_clearance_factory import clearance_sources
    from scripts.graduation.g1_complete_cv_optical_identity import bind_allocation
    generation,asset,cal=clearance_sources(tree.resolve(),allocation.read_bytes(),identity["allocation_sha256"])
    cfg=load(allocation);scene=cfg["case"]["scene_id"]
    scene,reset_ep=native_reset_ids(load(cleanup.parent/"reset-observed.json"), scene, ep)
    opt=bind_allocation(allocation.read_bytes(),allocation_sha256=identity["allocation_sha256"],
                       generation_sha256=generation,calibration_sha256=sha(cal/"manifest.json"),
                       asset_sha256=sha(asset),reset_scene_id=scene,reset_episode_id=reset_ep)
    frozen_xml=next(x for x in load(HERE/"plan.json")["inputs"] if x.endswith(".xml"))
    require(sha(asset)==sha(Path(frozen_xml)) and recipe["runtime_build_sha256"]==generation==identity["runtime_generation"]
            and settings["registered_training_execution_request"]==identity["protocol_sha256"]
            and recipe["calibration_sha256"]==opt.calibration_sha256 and cfg["case"]["seed"]==raw["reset_metadata"]["scenario"]["seed"]
            and native["calibration_version"]==opt.calibration_version,"optical registration or asset source mismatch")
    require(not raw["observer_failures"] and not raw["audit_failures"], "original recorder or observer failure")
    r["registered_optical_identity"]=dict(scene=scene,episode=reset_ep,calibration_sha256=opt.calibration_sha256,
                                           generation=generation,marker_family=opt.marker_family)
    r["unverified"]=["individual clearance geometry is represented by original CLEAR decision; no new image-based certification"]
    r["eligible"]=bool(r.get("mechanical_window_pass") and r["templates"] and r["release_verified"])
    return r


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for k in ("a","b"):
        parser.add_argument("--fit-"+k,required=True,nargs=6,metavar=("BODY","INVENTORY","JOURNAL","ISSUED_RECIPE","ALLOCATION","RUNTIME_TREE"))
    args=parser.parse_args();model,refs=model_and_refs();out={}
    for name,paths in (("fit-a",args.fit_a),("fit-b",args.fit_b)):
        try:out[name]=slot(paths,name,model,refs)
        except (ValueError,KeyError,OSError,TypeError,IndexError,RuntimeError,StopIteration) as ex:
            out[name]=dict(status="UNVERIFIABLE",reason=str(ex),eligible=False)
    a,b=out.values()
    if "rows24" in a and "rows24" in b:
        out["pair"]=dict(both_mechanical=all(x["mechanical_window_pass"] for x in (a,b)),distinct_episode=a["episode"]!=b["episode"],
                         direct24=match(np.array(a["rows24"]),np.array(b["rows24"])),
                         shared_templates=sorted(set(a["templates"])&set(b["templates"])))
    passed=bool(a["eligible"] and b["eligible"] and out["pair"]["direct24"] and out["pair"]["distinct_episode"]
                and out["pair"]["shared_templates"] and a["identity"]["allocation_sha256"]!=b["identity"]["allocation_sha256"]
                and a["identity"]["runtime_generation"]==b["identity"]["runtime_generation"])
    out["training_measurement_readback_pass"]=passed
    print(json.dumps(out,indent=2,allow_nan=False))
    return 0 if passed else 3


if __name__=="__main__":
    raise SystemExit(main())
