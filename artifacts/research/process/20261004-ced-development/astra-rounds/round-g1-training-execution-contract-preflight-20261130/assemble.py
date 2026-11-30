"""Install a prepare-only version of the two changed worker sources over verified c44."""
import hashlib,json,sys
from pathlib import Path
from scripts.graduation.g1_visibility_runtime import assemble_build
from scripts.graduation.g1_formal_runtime import check_tree
from scripts.graduation.perception_io import pinned,sha
from scripts.graduation.g1_training_external_prepare import encode,digest
from scripts.graduation.g1_training_candidate import INDEX,PARENT
r=Path(__file__).resolve().parent
b=json.loads((r.parent/"round-g1-training-external-optical-issuance-20261130/build-final.json").read_bytes())
t=Path("experiments/results/g1-training-external-optical-issuance-20261130/builds")/b["generation"]/"runtime-source"
lock=pinned(t/"runtime-build.json",b["generation"]);check_tree(t,lock["runtime_files_sha256"])
root=Path(sys.argv[1]).resolve()
changes={x:Path(x).read_bytes() for x in ("scripts/graduation/g1_training_execution_contract.py","src/cloud_edge_robot_arm/research/native_collection_resources.py","src/cloud_edge_robot_arm/research/native_collection_application.py","src/cloud_edge_robot_arm/simulation/mujoco/training_slot_meter.py","scripts/graduation/g1_training_live_session.py","src/cloud_edge_robot_arm/simulation/mujoco/skill_robot.py","scripts/graduation/g1_training_task_factory.py","scripts/graduation/g1_training_startup_transaction.py","scripts/graduation/g1_training_signing_source.py","scripts/graduation/g1_training_verified_owner.py")}
from mount_entry import mount
entry="artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-training-visual-reference-update-20261130/entry_v2.py"
assert sha(t/entry)==json.loads((r/"plan.json").read_bytes())["inputs"][str(t/entry)]
changes[entry]=mount((t/entry).read_bytes())
inv={**lock["runtime_files_sha256"],**{x:digest(v) for x,v in changes.items()}}
g=assemble_build(root,t,changes,{**lock,"assembly_input_sha256":b["generation"],"runtime_files_sha256":inv})
i=pinned(t/"training/issuance/startup-protocols/train-supervised-fit/index.json",INDEX)
data=encode(dict(schema="g1.training.nonexecuting-derivation.v1",candidate_sha256=g,parent_sha256=PARENT,index_sha256=INDEX,slots=i["cases"]))
dest=root/"derivations";dest.mkdir(exist_ok=True);path=dest/(digest(data)+".json")
try:
    with path.open("xb") as f:f.write(data)
except FileExistsError:pass
assert path.read_bytes()==data
print(json.dumps(dict(generation=g,derivation=digest(data),files=len(inv),updated={x:inv[x] for x in changes}),indent=2))
