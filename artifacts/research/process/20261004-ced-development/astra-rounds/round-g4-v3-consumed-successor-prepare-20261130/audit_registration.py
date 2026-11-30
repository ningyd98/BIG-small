"""Independently join deployed source bytes, immutable generations and the two real allocations."""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / ".git").exists())
OLD = HERE.parent / "round-g4-recovery-v3-development-0002-20261130"
NEW = ROOT / "cache/research/raw/20261130-g4-consumed-v3-successor-01/protocol"

def read(path):
    return json.loads(path.read_bytes())

def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def canonical(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()).hexdigest()

anchor = read(OLD / "preflight.json")
prior = read(OLD / "independent-readback.json")
ledger = Path(anchor["allocation_directory"])
originals = {}
versions = {}
for version, entries in prior["assignments_by_version"].items():
    for entry in entries:
        name = entry["assignment"]
        a = ledger / f"{name}-attempt-{entry['attempt']}.json"
        assert sha(a) == entry["allocation_sha256"]
        original = read(a)
        folder = Path(original["output"])
        terminal = read(folder/"result.json")
        assert terminal["status"] == entry["status"] and terminal["assignment_id"] == name
        if version == "v3":
            assert sha(folder/"result.json") == prior["original_result_sha256"]
        originals[str(a)] = sha(a)
        members = {str(p.relative_to(folder)):sha(p) for p in folder.rglob("*") if p.is_file()}
        originals.update({str(folder/k):v for k,v in members.items()})
        members.pop("result.json")
        assert members == terminal["payload_hashes"]
        assert sum((folder/k).stat().st_size for k in members) == terminal["retained_bytes"]
        versions[version] = {"assignment":name,"status":terminal["status"],"payload_members":len(members)}
assert len(list(ledger.glob("*.json"))) == 2
assert not (ledger/"recovery-0003-attempt-1.json").exists()
assert not (Path(read(OLD/"plan.json")["conditions"]["output"]).parent.parent/"recovery-0003").exists()
summary = {"consumed":versions,"remaining":198,"original_files":len(originals),"originals_binding":canonical(originals)}
if sys.argv[1] == "after":
    header = read(NEW/"generation.json")
    registered = read(HERE/"prepare.json")
    actual = read(HERE/"preflight.json")
    assert read(HERE/"before.json") == summary
    assert header["predecessor_evidence_hashes"] == originals
    archive = {str(p.relative_to(NEW/"source-archive")):sha(p) for p in (NEW/"source-archive").rglob("*") if p.is_file()}
    assert header["source_archive_hashes"] == archive
    assert all(v == sha(ROOT/k) for k,v in archive.items())
    assert canonical(header) == registered["protocol_hash"] == actual["protocol_hash"]
    assert actual["execution_enabled"] is False and actual["actual_calls"] == 0
    assert actual["attempted"] == 2 and actual["unattempted"] == 198 and actual["eligible"] is True
    v3 = Path(header["predecessor_directory"])/"generation.json"
    assert sha(v3) == sha(NEW/"predecessor-generation.json") == header["predecessor_manifest_sha256"]
    old = read(v3)
    assert header["reviewed_ancestor_hashes"] == [old["origin_protocol_hash"],old["predecessor_protocol_hash"],canonical(old)]
    assert header["predecessor_protocol_hash"] == anchor["protocol_hash"]
    delta = {k:{"old":old["source_hashes"].get(k),"new":v} for k,v in header["source_hashes"].items() if old["source_hashes"].get(k)!=v}
    assert set(old["source_hashes"]) <= set(header["source_hashes"])
    summary.update(protocol_hash=canonical(header), generation_sha256=sha(NEW/"generation.json"),
                   reviewed_ancestor_hashes=header["reviewed_ancestor_hashes"],source_delta=delta,
                   source_members=len(header["source_hashes"]),archive_members=len(archive),execution_enabled=False,actual_calls=0)
print(json.dumps(summary,indent=2,sort_keys=True))
