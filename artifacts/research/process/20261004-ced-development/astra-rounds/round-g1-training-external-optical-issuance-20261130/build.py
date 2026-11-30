"""Assemble with the original atomic G1 installer and carry forward exact mounted edits."""
import difflib,hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
from scripts.graduation.g1_visibility_runtime import assemble_build
from scripts.graduation.g1_formal_runtime import check_tree
from scripts.graduation.perception_io import sha,pinned
from scripts.graduation.g1_training_candidate import INDEX,PARENT
from scripts.graduation.g1_training_external_prepare import encode,digest
r=Path(__file__).resolve().parent
plan=json.loads((r/"plan.json").read_bytes())
for f,h in plan["inputs"].items():
    source=(subprocess.check_output(["git","show",plan["baseline"]+":"+f]) if f in json.loads((r/"implementation-inputs.json").read_bytes()) else Path(f).read_bytes())
    assert digest(source)==h,f
base=Path("experiments/results/g1-training-single-runtime-20261130/builds/511b159c390e5592383ee56575ae6c8e8841934f6c488c6654464275046d215b/runtime-source").resolve()
old=pinned(base/"runtime-build.json",base.parent.name)
check_tree(base,old["runtime_files_sha256"])
def mounted(name, latest):
    p=base/name
    if not p.exists():return latest
    original=subprocess.check_output(["git","show","84ec519b:"+name])
    previous=p.read_bytes()
    if original==previous:return latest
    oldlines=original.splitlines(keepends=True); mountedlines=previous.splitlines(keepends=True)
    output=latest
    for op,a,b,c,d in difflib.SequenceMatcher(None,oldlines,mountedlines,autojunk=False).get_opcodes():
        if op=="equal":continue
        for pad in range(0,8):
            lo=max(0,a-pad);hi=min(len(oldlines),b+pad)
            before=b"".join(oldlines[lo:hi])
            if before and output.count(before)==1:break
        else:raise ValueError("unresolved original mount adaptation: "+name+" "+str(a))
        after=b"".join(oldlines[lo:a]+mountedlines[c:d]+oldlines[b:hi])
        output=output.replace(before,after,1)
    return output
sources={**plan["updated_sources"],**json.loads((r/"implementation-inputs.json").read_bytes())}
updated={}
for f,h in sources.items():
    assert sha(Path(f))==h,f
    updated[f]=mounted(f,Path(f).read_bytes())
files={**old["runtime_files_sha256"],**{k:digest(v) for k,v in updated.items()}}
lock={**old,"assembly_input_sha256":base.parent.name,"runtime_files_sha256":files}
out=Path(sys.argv[1]).resolve()
gen=assemble_build(out,base,updated,lock)
tree=out/"builds"/gen/"runtime-source"
check_tree(tree,files)
idx=pinned(tree/"training/issuance/startup-protocols/train-supervised-fit/index.json",INDEX)
receipt=dict(schema="g1.training.nonexecuting-derivation.v1",candidate_sha256=gen,parent_sha256=PARENT,index_sha256=INDEX,slots=idx["cases"])
def put(root,data):
    root.mkdir(exist_ok=True,parents=True)
    name=digest(data)
    with tempfile.NamedTemporaryFile(dir=root) as temp:
        temp.write(data);temp.flush();os.fsync(temp.fileno())
        try:os.link(temp.name,root/(name+".json"))
        except FileExistsError:pass
    assert (root/(name+".json")).read_bytes()==data
    return name
derivation=put(out/"derivations",encode(receipt))
print(json.dumps(dict(generation=gen,derivation=derivation,files=len(files),updated={k:files[k] for k in sources}),sort_keys=True,indent=2))
