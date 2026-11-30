import hashlib,json,subprocess,sys,tempfile,runpy
from pathlib import Path
from scripts.graduation.g1_visibility_runtime import assemble_build
from scripts.graduation.g1_formal_runtime import check_tree
from scripts.graduation.perception_io import pinned
from scripts.graduation.g1_training_external_prepare import encode,digest
from scripts.graduation.g1_training_candidate import INDEX,PARENT
r=Path(__file__).resolve().parent
parent=json.loads((r.parent/"round-g1-training-execution-schema-worker-20261130/build.json").read_bytes())
tree=Path("experiments/results/g1-training-execution-schema-worker-20261130/builds")/parent["generation"]/"runtime-source"
lock=pinned(tree/"runtime-build.json",parent["generation"]);check_tree(tree,lock["runtime_files_sha256"])
adapter=runpy.run_path(str(tree/"scripts/graduation/g1_dual_runtime_adapter.py"))
history=json.loads((r/"adapter-bases.json").read_bytes());changes={}
for name,sha in adapter["SOURCE_SHA256"].items():
    current=(tree/name).read_bytes()
    base=subprocess.check_output(["git","show",history[name]+":"+name]) if name in history else current
    assert hashlib.sha256(base).hexdigest()==sha
    target=adapter["adapt_source"](name,base)
    if name in history:
        with tempfile.TemporaryDirectory() as t:
            paths=[Path(t)/n for n in ("current","base","adapted")]
            for p,b in zip(paths,(current,base,target)):p.write_bytes(b)
            target=subprocess.check_output(["git","merge-file","-p",*paths])
    changes[name]=target
helper="scripts/graduation/g1_visibility_runtime.py"
changes[helper]=subprocess.check_output(["git","show","8cf7c7afc3a9ee0aa85df3874b825d195b3092e3:"+helper])
assert digest(changes[helper])=="52f2629973a3ee52e2027d9f4e43f0c9080fae75851d92ca8537de6e34875ba0"
for n in ["scripts/graduation/g1_training_endwing_recipe.py","src/cloud_edge_robot_arm/research/native_collection_application.py","src/cloud_edge_robot_arm/research/native_collection_resources.py"]:
    changes[n]=Path(n).read_bytes()
inventory={**lock["runtime_files_sha256"],**{k:digest(v) for k,v in changes.items()}}
private=Path(sys.argv[1]).resolve()
generation=assemble_build(private,tree,changes,{**lock,"assembly_input_sha256":parent["generation"],"runtime_files_sha256":inventory})
idx=pinned(tree/"training/issuance/startup-protocols/train-supervised-fit/index.json",INDEX)
data=encode(dict(schema="g1.training.nonexecuting-derivation.v1",candidate_sha256=generation,parent_sha256=PARENT,index_sha256=INDEX,slots=idx["cases"]))
dest=private/"derivations";dest.mkdir(exist_ok=True);f=dest/(digest(data)+".json")
try:
    with f.open("xb") as out:out.write(data)
except FileExistsError:pass
assert f.read_bytes()==data
print(json.dumps(dict(generation=generation,derivation=digest(data),files=len(inventory),updated={k:inventory[k] for k in changes}),indent=2))
