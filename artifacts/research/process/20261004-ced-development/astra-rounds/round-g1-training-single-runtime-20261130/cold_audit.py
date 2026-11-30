"""Independent stdlib inventories; this reader does not import any project runtime."""
import hashlib,json,sys
from pathlib import Path

r=Path(__file__).resolve().parent
root=Path.cwd()
result=json.loads((r/'build-final.json').read_bytes())
out=root/'experiments/results/g1-training-single-runtime-20261130'
parent=root/'experiments/results/g1-training-unified-runtime-20261130/builds'/result['parent']/'runtime-source'
candidate=out/'builds'/result['candidate']/'runtime-source'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def inventory(t):return {p.relative_to(t).as_posix():sha(p) for p in t.rglob('*') if p.is_file() and p!=t/'runtime-build.json'}
assert not any(p.is_symlink() for p in candidate.rglob('*'))
old=inventory(parent);new=inventory(candidate)
for t,expected,files in ((parent,result['parent'],old),(candidate,result['candidate'],new)):
    assert sha(t/'runtime-build.json')==expected
    assert json.loads((t/'runtime-build.json').read_bytes())['runtime_files_sha256']==files
overlay=json.loads((r/'source-inventory.json').read_bytes())
assert not (old.keys()-new.keys())
changed={k for k in old if old[k]!=new[k]}
assert not changed-overlay.keys()
assert all(new[k]==v for k,v in overlay.items())
extra=set(new)-set(old)-overlay.keys()
assert all(k.startswith('training/issuance/') for k in extra)
receipt=out/'derivations'/(result['derivation']+'.json')
assert sha(receipt)==result['derivation'] and receipt.read_bytes()==(r/'derivation.json').read_bytes()
for name in ['startup-protocols/train-supervised-fit/index.json','registration.json','batches/train-supervised-fit/allocation.json',
             *[f'{kind}/train-supervised-fit/{slot}/{file}' for kind,file in [('startup-protocols','protocol.json'),('batches','allocation.json')] for slot in ('fit-a','fit-b')]]:
    assert (candidate/'training/issuance'/name).read_bytes()==(parent.parents[2]/name).read_bytes()
print(json.dumps(dict(parent_files=len(old),candidate_files=len(new),changed_parent_files=sorted(changed),
                      added_source_files=sorted(set(overlay)-set(old)),embedded_issuance_files=sorted(extra)),indent=2))
