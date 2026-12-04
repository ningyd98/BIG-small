"""Independently summarize terminal receipts from the two real software cases."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from statistics import median, quantiles


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def result(folder, order):
    host = read(folder / "host.json")
    assert host["exit"] == 0 and host["order"] == order and host["source_files"] == 674
    assert (folder / "stderr").read_bytes() == b""
    out = read(folder / "stdout")
    assert out["source_control"] == {
        "scope":"COOPERATIVE_SOFTWARE_FIXTURE", "order":order, "source_mount_read_only":True,
        "source_files":674, "worker_files":54,
    }
    assert out["role"]["production_required"] == 35
    assert not any(out[k] for k in ("formal_samples","physical_steps","cloud_requests"))
    timing={}
    for name, samples in out["batches_ns"].items():
        assert len(samples) == 12 and min(samples)>0
        timing[name] = {
            "batch_count":len(samples), "reads_per_batch":18,"cold_ms":out["cold_ns"][name]/1e6,
            "median_ms":median(samples)/1e6, "p95_ms":quantiles(samples,n=100,method="inclusive")[94]/1e6,
            "max_ms":max(samples)/1e6, "median_batch_average_read_ms":median(samples)/18e6,
        }
    sql={mode:{"connections":r["connections"],"statements":dict(Counter(r["statements"]))}
         for mode,r in out["sql_trace"].items()}
    assert sql["snapshot"]["connections"]==1 and sql["snapshot"]["statements"]["SELECT"]==5
    assert sql["legacy"]["connections"]>1 and sql["legacy"]["statements"]["SELECT"]==3
    cooperative = {}
    for mode,item in out["cooperative"].items():
        assert item["snapshot_ns"] <= item["writer_row"]["start_ns"] <= item["guarded_before_return_ns"]
        assert item["guarded_before_return_ns"] < item["writer_row"]["commit_ns"]
        cooperative[mode] = {
            "legacy_next":item["legacy_next"], "snapshot_next":item["snapshot_next"],
            "writer_committed_after_guard_check":True,
        }
    assert len(cooperative)==5 and cooperative["heartbeat"]["snapshot_next"] is None
    assert all(cooperative[k]["snapshot_next"] for k in ("revoke","cancel","release","finish"))
    assert cooperative["revoke"]["legacy_next"] is None
    paths={kind:{"current":value["at_read"],"next":value["next_read"]}
           for kind,value in out["path_controls"].items()}
    assert len(paths)==6
    assert all(paths[k]["current"] for k in ("replace","lock_replace","wal_replace","root_rename"))
    assert paths["root_rename"]["next"]["errno"]==2
    assert paths["aba"]=={"current":None,"next":None}
    assert paths["uncoordinated"]["current"] is None and paths["uncoordinated"]["next"]
    assert len(out["identity_and_expiry"])==10
    ddl=out["ddl"]
    assert ddl["drop_table"]["table_post"]==[True,False]
    assert all(row["legacy"] is None and row["candidate"] for row in ddl.values())
    stable=dict(role=out["role"],sql=sql,identity_controls=out["identity_and_expiry"],
                cooperative=cooperative,path_controls=paths,ddl=ddl)
    return dict(stable=stable,timing=timing,host=host,
                originals={name:sha(folder/name) for name in ("stdout","stderr","host.json")})


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--reverse",action="store_true")
    args=parser.parse_args()
    order=("BA","AB") if args.reverse else ("AB","BA")
    rows={name:result(args.root/name,name) for name in order}
    assert rows["AB"]["stable"]==rows["BA"]["stable"]
    assert rows["AB"]["host"]["host_pid"]!=rows["BA"]["host"]["host_pid"]
    assert rows["AB"]["host"]["finished_ns"]<=rows["BA"]["host"]["started_ns"]
    proof=dict(
        scope="B0_OWNER_RELEASE_SOFTWARE_FIXTURE",source_release=rows["AB"]["stable"]["role"],
        read_benchmarks={k:r["timing"] for k,r in rows.items()},
        process_original_hashes={k:r["originals"] for k,r in rows.items()},
        stable_controls=rows["AB"]["stable"],
        formal_allocations=0,actual_cloud_requests=0,physical_steps=0,
        live_events_cancellation_tested_here=False,whole_wait_certified=False,
    )
    with args.out.open("x") as out:
        json.dump(proof,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()
