"""Publish an immutable prepare-only overlay; the parent runtime stays byte-identical."""
import hashlib,json,os,sys
from pathlib import Path
from tempfile import TemporaryDirectory

root=Path.cwd()
out=Path(sys.argv[1]).resolve()
out.mkdir(parents=True,exist_ok=True)
files=['src/cloud_edge_robot_arm/research/native_collection_application.py',
       'src/cloud_edge_robot_arm/research/native_collection_resources.py',
       'scripts/graduation/g1_training_signing_source.py',
       'scripts/graduation/g1_training_verified_owner.py',
       'src/cloud_edge_robot_arm/research/training_contract_digests.py']
contents={k:(root/k).read_bytes() for k in files}
manifest=json.dumps(dict(schema='g1.native-factory.prepare-only-overlay.v1',dispatch_ready=False,
    parent='4a1576203e6082968d4e5e140df3996e41235c84e1276a545017e96fff971065',
    files={k:hashlib.sha256(v).hexdigest() for k,v in contents.items()}),sort_keys=True,indent=2).encode()+b'\n'
name=hashlib.sha256(manifest).hexdigest()
contents['overlay.json']=manifest
with TemporaryDirectory(dir=out) as tmp:
    stage=Path(tmp)/'stage'
    for k,blob in contents.items():
        p=stage/k;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(blob)
    target=out/name
    try: os.rename(stage,target)
    except OSError:
        if not target.is_dir(): raise
    if set(str(p.relative_to(target)) for p in target.rglob('*') if p.is_file())!=set(contents):
        raise ValueError('existing overlay inventory mismatch')
    for k,v in contents.items():
        if (target/k).read_bytes()!=v: raise ValueError('existing overlay differs')
print(name)
