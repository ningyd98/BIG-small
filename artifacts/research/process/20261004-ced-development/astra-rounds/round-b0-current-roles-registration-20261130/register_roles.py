"""Generate and independently check local preflight evidence before registering the inherited slot."""
import hashlib
import json
import os
import shutil
import socket
import sys
from collections import Counter, defaultdict
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = Path.cwd()
PLAN = HERE / "plan.json"
PUBLIC = HERE / "b0-preflight.public.json"
REG = HERE / "registration"
DRY = ROOT / "cache/research/raw/20261126-b0-role-preflight/current-wire-01/selection"


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    with path.open("x") as out:
        json.dump(value, out, indent=2, sort_keys=True)
        out.write("\n")


def dry_summary():
    assignments, results = [read(DRY / f) for f in ("assignments.json", "results.json")]
    by_id = {a["assignment_id"]:a for a in assignments}
    assert len(assignments) == len(results) == len(by_id) == len({r["assignment_id"] for r in results}) == 480
    groups = defaultdict(list)
    for row in results:
        a = by_id[row["assignment_id"]]
        assert row["status"] == "NOT_EXECUTED" and row["cloud_requests"] == 0
        groups[a["group_id"]].append(a["period_s"])
    assert len(groups) == 120 and all(sorted(p)==[.5,1,2,5] for p in groups.values())
    assert read(DRY / "summary.json")["b0_period_s"] is None
    return dict(actual_cloud_requests=0, case_status_counts=dict(Counter(r["status"] for r in results)),
                assignment_file_sha256=sha(DRY / "assignments.json"), distinct_groups=len(groups))


def run(mode):
    from scripts import probe_rgbd_roles as roles
    from cloud_edge_robot_arm.research.freeze_evidence import verify_role_probe_evidence
    p = read(PLAN)
    parent_path = ROOT / p["parent_plan"]
    parent = read(parent_path)
    for path, value in (p["registered_inputs"] | p["inherited_source_pins"]).items():
        assert sha(ROOT / path) == value, path
    old = read(ROOT / parent["current_preflight_public"])["active_role_fingerprints"]
    current = {role:{name:sha(ROOT / name) for name in paths} for role,paths in old.items()}
    delta = {role:{name:{"expected":before,"actual":current[role][name]} for name,before in paths.items()
                   if before != current[role][name]} for role,paths in old.items()}
    assert delta == p["expected_role_deltas"]
    config = roles.read_role_config(ROOT / "configs/research/ced_roles.yaml")
    actual = {"cloud":roles.source_fingerprints(),
              "edge":roles._hash_sources(config["edge"]["source_paths"]),
              "device":roles._hash_sources(config["device"]["source_paths"])}
    assert current == actual
    hist = ROOT / parent["original_historical_probe"]
    report = read(hist / "role-probe-report.json")
    assert not os.path.lexists(ROOT / p["real_output"])
    assert not list((ROOT / p["real_output"]).parent.glob("current-source-*"))
    for name,member in read(ROOT / parent["historical_manifest"])["files"].items():
        path=(hist / name).resolve()
        assert path.is_relative_to(hist.resolve()) and sha(path)==member["sha256"]
        assert "bytes" not in member or path.stat().st_size==member["bytes"]
    assert report["request_settings"]==report["final_request_settings"] and report["request_settings"]["model"]==parent["authorized_model_if_later_approved"]
    assert report["probe_config"]==config["probe"] and len(report["attempts"])==4
    assert all(x["transport_two_images"] for x in report["attempts"])
    original={"cloud":report["bundle"]["cloud_snapshot"]["source_hashes"],
              "edge":report["edge_snapshot"]["source_hashes"],"device":report["device_source_hashes"]}
    diff={role:sorted(k for k in older.keys()|current[role].keys() if older.get(k)!=current[role].get(k))
          for role,older in original.items()}
    assert diff["edge"]==[]
    expected = dict(scope="SOFTWARE_ONLY",active_role_fingerprints=current,
                    historical_changes=diff, historical_role_qualified=False,
                    planning_sha256=sha(PLAN), **dry_summary())
    assert expected["assignment_file_sha256"]==p["assignment_sha256"]
    if mode=="produce":
        audit=verify_role_probe_evidence(hist)
        assert not audit["available"] and any("rejected source/settings/wire" in e for e in audit["errors"])
        write(PUBLIC,expected)
        return
    assert read(PUBLIC)==expected
    for wrong in [expected | {"active_role_fingerprints":old}, expected | {"actual_cloud_requests":1},
                  expected | {"assignment_file_sha256":"0"*64}]:
        assert read(PUBLIC)!=wrong
    if mode=="register":
        REG.mkdir()
        pins=parent["source_sha256"] | {str(PUBLIC.relative_to(ROOT)):sha(PUBLIC),
                                      str(PLAN.relative_to(ROOT)):sha(PLAN)}
        for changes in delta.values():
            for name, hashes in changes.items():
                pins[name]=hashes["actual"]
        for name,h in parent["reader_rebinding"]["unchanged_entry_sha256"].items():
            source=parent_path.with_name(name)
            assert sha(source)==h
            shutil.copyfile(source,REG/name)
            pins[str((REG/name).relative_to(ROOT))]=h
        write(REG/"plan.json",parent | dict(source_sha256=pins, execution_base=p["baseline"],
                    current_preflight_public=str(PUBLIC.relative_to(ROOT)),
                    replay_output="cache/research/raw/20261130-b0-current-roles/fixture-01"))
    else:
        assert mode=="validate"
        sys.path.insert(0,str(REG))
        import probe_scope as scope
        assert scope.PLAN_PATH==REG/"plan.json" and scope.MAX_SENDS==4
        scope.preflight_inputs()
        assert actual==read(ROOT / scope.PLAN["current_preflight_public"])["active_role_fingerprints"]
        for k in parent:
            if k not in ("source_sha256","execution_base","current_preflight_public","replay_output"):
                assert scope.PLAN[k]==parent[k]
        assert parent["source_sha256"].items() <= scope.PLAN["source_sha256"].items()
        print("current role maps, new receipt and inherited slot validated")


if __name__=="__main__":
    assert os.environ["B0_OUTER_NET_NS"] != os.readlink("/proc/self/ns/net")
    assert {s.split(":")[0].strip() for s in Path("/proc/net/dev").read_text().splitlines()[2:]}=={"lo"}
    def deny(*args, **kwargs):
        raise AssertionError("offline role validation attempted network access")
    with patch.multiple(socket.socket,connect=deny,connect_ex=deny):
        run(sys.argv[1])
