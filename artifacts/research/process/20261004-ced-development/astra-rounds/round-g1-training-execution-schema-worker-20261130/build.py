"""Rebuild the previous prepare-only candidate, including pinned verifier dependencies."""
import json,sys
from pathlib import Path
from importlib.metadata import distribution
from scripts.graduation.g1_visibility_runtime import assemble_build
from scripts.graduation.g1_formal_runtime import check_tree
from scripts.graduation.perception_io import pinned
from scripts.graduation.g1_training_external_prepare import encode,digest
from scripts.graduation.g1_training_candidate import INDEX,PARENT

r=Path(__file__).resolve().parent
parent=json.loads((r.parent/"round-g1-training-execution-contract-preflight-20261130/build.json").read_bytes())
tree=Path("experiments/results/g1-training-execution-contract-preflight-20261130/builds")/parent["generation"]/"runtime-source"
lock=pinned(tree/"runtime-build.json",parent["generation"])
check_tree(tree,lock["runtime_files_sha256"])
private=Path(sys.argv[1]).resolve()
sources=["src/cloud_edge_robot_arm/research/"+name+".py" for name in
         ("native_collection_application","native_collection_resources","native_calibration_collection","training_execution_release")]
changes={name:Path(name).read_bytes() for name in sources}
crypto=distribution("cryptography")
if crypto.version!="50.0.2":
    raise ValueError("reviewed verifier version changed")
for path in crypto.files:
    if path.parts[0]=="cryptography" and path.suffix not in (".pyc",".pyo"):
        changes["training/site/"+str(path)]=crypto.locate_file(path).read_bytes()
cffi=distribution("cffi")
if cffi.version!="2.1.1":
    raise ValueError("reviewed CFFI extension version changed")
ext,=[p for p in cffi.files if len(p.parts)==1 and p.name.startswith("_cffi_backend.") and p.suffix==".so"]
changes["training/site/"+str(ext)]=cffi.locate_file(ext).read_bytes()
inventory={**lock["runtime_files_sha256"],**{k:digest(v) for k,v in changes.items()}}
generation=assemble_build(private,tree,changes,{**lock,"assembly_input_sha256":parent["generation"],"runtime_files_sha256":inventory})
idx=pinned(tree/"training/issuance/startup-protocols/train-supervised-fit/index.json",INDEX)
data=encode(dict(schema="g1.training.nonexecuting-derivation.v1",candidate_sha256=generation,parent_sha256=PARENT,index_sha256=INDEX,slots=idx["cases"]))
dest=private/"derivations";dest.mkdir(exist_ok=True);f=dest/(digest(data)+".json")
try:
    with f.open("xb") as out:out.write(data)
except FileExistsError:pass
assert f.read_bytes()==data
print(json.dumps(dict(generation=generation,derivation=digest(data),files=len(inventory),crypto_version=crypto.version),sort_keys=True))
