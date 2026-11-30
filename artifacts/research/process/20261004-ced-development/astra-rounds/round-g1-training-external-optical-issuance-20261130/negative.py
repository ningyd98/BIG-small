"""Corrupt only an independent scratch copy; never write the published tree."""
from copy import deepcopy
import hashlib,json,sys
from pathlib import Path
build=json.loads(Path(sys.argv[1]).read_bytes());root=Path(sys.argv[2]).resolve()
assert root.parent==Path("/tmp") and root.name.startswith("g1-optical-scope-repeat-")
tree=root/"builds"/build["generation"]/"runtime-source"
sys.path[:0]=[str(tree),str(tree/"src")]
from scripts.graduation.g1_training_candidate import prepare_candidate
from scripts.graduation.g1_training_external_prepare import encode,digest
r=Path(__file__).resolve().parent
batch=json.loads((r/"batch-final.json").read_bytes())
parent=json.loads((r/"external.json").read_bytes())
def reject(data,slot):
    addr=root/"optical-preparations"/(digest(data)+".json")
    if not addr.exists():addr.write_bytes(data)
    assert addr.read_bytes()==data
    try:prepare_candidate(tree,build["derivation"],slot,optical_batch_sha256=digest(data))
    except (ValueError,FileNotFoundError) as exc:return str(exc)
    raise AssertionError("invalid external batch accepted")
out={}
for k in ("fit-a","fit-b"):
    swapped=deepcopy(batch["batch"]);a,b=swapped["slots"]
    a["protocol_sha256"],b["protocol_sha256"]=b["protocol_sha256"],a["protocol_sha256"]
    out[k]=dict(swapped_child=reject(encode(swapped),k),old_batch=reject(encode(parent["batch"]),k))
# Even a requested fit-a must reject corruption limited to fit-b.
member=root/"optical-preparations"/(batch["batch"]["slots"][1]["allocation_sha256"]+".json")
before=member.read_bytes()
try:
    member.write_bytes(before+b" ")
    out["other_slot_corruption"]=reject(encode(batch["batch"]),"fit-a")
finally:member.write_bytes(before)
src=tree/"src/cloud_edge_robot_arm/simulation/mujoco/training_slot_meter.py"
before=src.read_bytes()
try:
    src.write_bytes(before+b"\n")
    out["changed_meter"]=reject(encode(batch["batch"]),"fit-a")
finally:src.write_bytes(before)
print(json.dumps(out,indent=2))
