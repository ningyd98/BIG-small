"""Reassemble in a fresh destination on every invocation and verify before atomic publication."""
import hashlib,json,os,shutil,sys
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.graduation.g1_formal_runtime import check_tree
from scripts.graduation.perception_io import pinned,sha

base=Path.cwd()
r=Path(__file__).resolve().parent
private=base/'experiments/results/g1-training-unified-runtime-20261130'
parent='4a1576203e6082968d4e5e140df3996e41235c84e1276a545017e96fff971065'
tree=private/'builds'/parent/'runtime-source'
lock=pinned(tree/'runtime-build.json',parent)
inputs=json.loads((r/'plan.json').read_bytes())['inputs']
for name,expected in inputs.items():
    if name.endswith(('native_collection_resources.py','g1_training_verified_owner.py')):
        continue  # The single-tree factory is a declared change, pinned below by the source inventory.
    if sha(base/name)!=expected: raise ValueError('input changed: '+name)
check_tree(tree,lock['runtime_files_sha256'])
out=Path(sys.argv[1]).resolve()
builds=out/'builds'; receipts=out/'derivations'
for d in (builds,receipts): d.mkdir(parents=True,exist_ok=True)
def encode(x): return (json.dumps(x,sort_keys=True,indent=2)+'\n').encode()
sources=pinned(r/'source-inventory.json',(r/'source-inventory.sha256').read_text().split()[0])
with TemporaryDirectory(dir=out) as tmp:
    stage=Path(tmp)/'build'; dest=stage/'runtime-source'
    shutil.copytree(tree,dest)
    for name,digest in sources.items():
        if sha(base/name)!=digest: raise ValueError('candidate source changed: '+name)
        path=dest/name;path.parent.mkdir(exist_ok=True,parents=True);shutil.copyfile(base/name,path)
    issued=dest/'training/issuance'
    for name in inputs:
        path=base/name
        if path.is_relative_to(private) and not path.is_relative_to(private/'builds'):
            to=issued/path.relative_to(private)
            to.parent.mkdir(exist_ok=True,parents=True);shutil.copyfile(path,to)
    shutil.copyfile(tree/'runtime-build.json',issued/'parent-runtime-build.json')
    origin=pinned(r.parent/'round-g1-training-startup-protocol-20261130/plan.json',
                  'da0bc93107a726c44077ea450debf9394f10983bdf005be6a97c237a67bb6748')
    for token,filename in [('train-radial30','intent-template.json'),('handoff-physics-preregistration.json','placement.json')]:
        key,=(k for k in origin['inputs'] if token in k)
        if sha(base/key)!=origin['inputs'][key]:raise ValueError('owner template changed')
        shutil.copyfile(base/key,issued/filename)
    inventory={p.relative_to(dest).as_posix():sha(p) for p in dest.rglob('*') if p.is_file() and p!=dest/'runtime-build.json'}
    new=dict(schema='g1.training.single-runtime-candidate.v1',dispatch_ready=False,
             parent_runtime_build_sha256=parent,runtime_files_sha256=inventory)
    (dest/'runtime-build.json').write_bytes(encode(new))
    gen=sha(dest/'runtime-build.json')
    check_tree(dest,inventory)
    try: os.rename(stage,builds/gen)
    except OSError:
        if not (builds/gen).is_dir():raise
    final=builds/gen/'runtime-source'
    pinned(final/'runtime-build.json',gen);check_tree(final,inventory)
    ip=issued/'startup-protocols/train-supervised-fit/index.json'
    ip=final/ip.relative_to(dest)
    index=pinned(ip,'f073ff2124d0c0f0b116540d6c099a31b581720e468348f82caeff1555481125')
    receipt=dict(schema='g1.training.nonexecuting-derivation.v1',candidate_sha256=gen,parent_sha256=parent,
                 index_sha256=sha(ip),slots=index['cases'])
    data=encode(receipt);h=hashlib.sha256(data).hexdigest()
    path=receipts/(h+'.json');draft=Path(tmp)/'receipt';draft.write_bytes(data)
    try: os.link(draft,path)
    except FileExistsError: pass
    pinned(path,h)
    print(json.dumps(dict(candidate=gen,derivation=h,files=len(inventory),parent=parent)))
