"""Verify identical structural and migration diagnostics from two launch orders."""

import argparse
import hashlib
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sequence(root, order):
    parent=root/order
    host=read(parent/"host.json")
    assert host["exit"] == 0 and host["source_files"] == 674 and host["order"] == order
    assert not (parent/"stderr").read_bytes()
    output=read(parent/"stdout")
    assert output.pop("source_order") == order
    return output, sha(parent/"stdout")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("original",type=Path)
    parser.add_argument("corrected",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--reverse",action="store_true")
    a=parser.parse_args()
    labels=("BA","AB") if a.reverse else ("AB","BA")
    results={}
    for root in (a.original,a.corrected):
        first,d1=sequence(root,labels[0])
        second,d2=sequence(root,labels[1])
        assert first==second
        results[root.name]={"cases":first["cases"],"original_stdout_sha256":sorted((d1,d2)),
                            "role":first["role"]}
    red=results[a.original.name]["cases"]
    assert len(red) == 5
    assert red["delete_migration"]["mutation"]["before"]["schema"] == red["delete_migration"]["mutation"]["after"]["schema"]
    assert red["delete_migration"]["arms"]["candidate"]["result"]["same_owner_as_healthy"]
    assert red["delete_migration"]["arms"]["legacy"]["post"]["migration_versions"] == [1]
    assert red["delete_migration"]["arms"]["candidate"]["post"]["migration_versions"] == []
    assert all(not detail["arms"]["candidate"]["result"]["accepted"]
               for name,detail in red.items() if name!="delete_migration")
    green=results[a.corrected.name]["cases"]
    assert set(green) == {"delete_migration","add_migration","change_migration"}
    for detail in green.values():
        assert detail["mutation"]["before"]["schema"] == detail["mutation"]["after"]["schema"]
        assert detail["arms"]["legacy"]["result"]["same_owner_as_healthy"]
        assert detail["arms"]["candidate"]["result"]["reason"] == "registered SQLite migration rows changed"
    proof={"scope":"B0_OWNER_SCHEMA_FIXTURE", "runs":results, "formal_allocations":0,
           "cloud_requests":0,"production_changed":False}
    with a.out.open("x") as stream:
        json.dump(proof,stream,sort_keys=True,indent=2,allow_nan=False)
        stream.write("\n")


if __name__=="__main__":
    main()
