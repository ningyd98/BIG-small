"""Read the sealed hover command, exposure and physical step identities."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
from cold_database import read_database

HERE=Path(__file__).resolve().parent
PLAN=json.loads((HERE/"plan.json").read_bytes())
RAW=next(Path(f).parent for f in PLAN["inputs_sha256"] if f.endswith("/hover.json"))
V3=RAW/"raw_episode_v3"


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle,"sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def main():
    for file,pin in PLAN["inputs_sha256"].items():
        assert digest(Path(file))==pin,file
    db_results={}
    for file in PLAN["inputs_sha256"]:
        if file.endswith(".sqlite"):
            path=Path(file)
            db_results[path.name]=read_database(path,read(HERE/"preflight-amendment.json"),digest)
    artifacts=read(V3/"raw-artifacts.json")
    assert artifacts["source_consistency"]==read(V3/"raw-consistency.json")["status"]=="COMPLETE"
    for name,pin in artifacts["file_hashes"].items():
        assert digest(V3/name)==pin
    records=read(V3/"raw-records.json")
    ledger=read(V3/"allocation-ledger.json")
    times=read(RAW/"clock.json")
    ops={x["operation_id"]:x for x in ledger["backend_operation_ledger"] if x["phase"]=="BEGIN"}
    intervals={row["interval_id"]:row for row in records["intervals"]}
    joins=defaultdict(list)
    for j in records["joins"]:
        joins[j["acquisition_id"]].append(j)
    physical={r["physics_step"]:r for r in records["physics"]}
    reply_times=read(RAW/"reply-times.json")
    ordered=[]
    by_step=defaultdict(list)
    for frame in records["frames"]:
        fid=frame["acquisition_id"]
        interval=intervals[frame["interval_id"]]
        step=interval["start_step"]
        op_id=int(interval["interval_id"].removeprefix("operation-"))
        assert interval["end_step"]==ops[op_id]["physics_step"]==step and ops[op_id]["kind"]=="CAPTURE"
        obs=frame["observation_payload"]
        assert obs["sim_time_s"]==frame["camera_state_payload"]["sim_time_s"]
        if step:
            assert obs["sim_time_s"]==physical[step]["post_state_payload"]["sim_time_s"]
        for j in joins[fid]:
            assert j["observation_id"]==obs["observation_id"] and j["checksum_sha256"]==obs["checksum_sha256"]
        assert all(artifacts["file_hashes"][p]==h for p,h in frame["file_hashes"].items())
        ordered.append({"id":fid,"operation":op_id,"step":step,"role":frame["input_role"],
                        "span_joins":[j["relation"] for j in joins[fid]],"observation":obs["observation_id"],
                        "utc":obs["captured_at"],"monotonic_bracket_ns":[interval["start"]["mono_before_ns"],interval["end"]["mono_after_ns"]],
                        "observation_checksum":obs["checksum_sha256"],"files_sha256":frame["file_hashes"],
                        "pass_state_hashes":frame["pass_state_hashes"],"physics_join":frame["joined_physics_observation_hash"],
                        "reported_gates":[r["boundary"] for r in times["gates"] if r["observation_id"]==obs["observation_id"]],
                        "tracker_reads":sum(r["frame"]==obs["observation_id"] for r in times["tracker_reads"]),
                        "supervision_events":[r["event"] for r in reply_times if r["observation_id"]==obs["observation_id"]],
                        "transport_receipt":any(r["observation_id"]==obs["observation_id"] for r in times["transport_receipts"]),
                        "getter_trace":"UNAVAILABLE","raw_reader":"verified_member_bytes"})
        by_step[step].append(ordered[-1])
    assert [row["id"] for row in ordered]==ledger["allocated_acquisition_ids"]
    assert [row["step"] for row in ordered]==times["frames"]
    def validate_frame_order(frames):
        assert [f["id"] for f in frames]==ledger["allocated_acquisition_ids"]
        for f,source in zip(frames,records["frames"],strict=True):
            assert f["operation"]==int(source["interval_id"].removeprefix("operation-"))
            assert f["observation"]==source["observation_payload"]["observation_id"]
    validate_frame_order(ordered)
    moved=[dict(f) for f in ordered]
    assert moved[-1]["step"]==moved[-2]["step"]
    moved[-1]["operation"]=moved[-2]["operation"]
    for invalid in (ordered[:7]+ordered[8:],moved):
        try:
            validate_frame_order(invalid)
        except AssertionError:
            pass
        else:
            raise AssertionError("negative frame control accepted")
    commands=[]
    for cmd in records["commands"]:
        if cmd["command_payload"]["type"]!="joint_target":
            assert cmd["command_payload"]["type"]=="hold_current_joints" and cmd["command_seq"]==157
            continue
        first=cmd["effective_from_step"]
        steps=list(range(first,first+5))
        assert first==158+5*(cmd["command_seq"]-1)
        frames=[f for f in by_step[steps[-1]] if f["role"]=="SOURCE"]
        assert len(frames)==1
        frame=frames[0]
        physics_ids=[]
        for step in steps:
            row=physical[step]
            assert row["control_payload"]["applied_joint_targets_rad"]==cmd["command_payload"]["applied_target_positions_rad"]
            op=int(row["physics_interval_id"].removeprefix("operation-"))
            assert op<frame["operation"] and ops[op]["kind"]=="PHYSICS"
            physics_ids.append(op)
        commands.append({"seq":cmd["command_seq"],"interval":cmd["interval_id"],"action_span":cmd["owner_action_span_id"],
                         "steps":steps,"physics_operations":physics_ids,"cache_capture":frame["id"]})
    assert len(commands)==156 and len({c["cache_capture"] for c in commands})==156
    extras=[f["id"] for f in ordered if f["id"] not in {c["cache_capture"] for c in commands}]
    return {"schema":"b0.archived.hover.consumers.v1","driver_sha256":digest(Path(__file__)),
            "plan_sha256":digest(HERE/"plan.json"),"verified_raw_members":len(artifacts["file_hashes"]),
            "database_integrity":db_results,"frames":ordered,"commands":commands,"non_cache_endpoints":extras}


if __name__=="__main__":
    print(json.dumps(main(),ensure_ascii=False,separators=(",",":")))
