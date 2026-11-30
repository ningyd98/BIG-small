"""Cold CLI readback and isolated negative controls for the non-consuming registry."""
import copy
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from scripts.graduation import g1_training_owner_registry as r

here=Path(__file__).resolve().parent
repo=Path.cwd()
private=repo/r.PRIVATE
registered=private/'registration.json'
generation='4a1576203e6082968d4e5e140df3996e41235c84e1276a545017e96fff971065'
h=hashlib.sha256(registered.read_bytes()).hexdigest()
assert h==(here/'issued-registration.sha256').read_text().strip()
def cli(mode,*args,ok=True):
    call=subprocess.run([sys.executable,'-B','-m','scripts.graduation.g1_complete_trials',
                        mode,*args],capture_output=True,text=True,check=False)
    assert (call.returncode==0)==ok,(mode,call.stderr)
    return call.stdout.strip() if ok else call.stderr.splitlines()[-1]

before=registered.stat()
retry=cli('register-training-owner','--generation',generation)
after=registered.stat()
assert (before.st_ino,before.st_mtime_ns,h)==(after.st_ino,after.st_mtime_ns,retry)
def read_cli(case,gen=generation,scope=r.LABEL,digest=h,ok=True):
    return cli('read-training-owner','--case',case,'--generation',gen,'--label',scope,
               '--registration-sha',digest,ok=ok)
slots=[json.loads(read_cli(name)) for name in r.ORDER]
actual=json.loads(registered.read_bytes())
assert slots==actual['slots'] and [s['seed'] for s in slots]==[90101,90102]
negative={name:read_cli('fit-a',ok=False,**args) for name,args in [
    ('wrong_digest',dict(digest='f'*64)),('foreign_generation',dict(gen='0'*64)),
    ('evaluation',dict(scope='evaluation'))]}
original=json.loads((repo/r.ORIGINAL).read_bytes())
draft=json.loads((repo/r.DRAFT).read_bytes())
for name,mutate in [('duplicate',lambda d:d['cases'].__setitem__(1,d['cases'][0])),
                    ('swapped',lambda d:d['cases'].reverse()),
                    ('foreign_role',lambda d:d['cases'][0].update(scope='evaluation'))]:
    test=copy.deepcopy(draft)
    mutate(test)
    try:r._slots(test,original)
    except ValueError as error:negative[name]=str(error)
    else:raise AssertionError(name)
with tempfile.TemporaryDirectory() as sink:
    path=Path(sink)/'registration.json'
    r._publish(path,b'original')
    try:r._publish(path,b'conflict')
    except ValueError as error:negative['conflicting_retry']=str(error)
    else:raise AssertionError('conflicting retry')
    assert path.read_bytes()==b'original'
assert sorted(p.name for p in private.iterdir())==['builds','registration.json']
print(json.dumps(dict(generation=generation,registered_sha256=h,slots=slots,negative=negative,
                      same_inode_and_mtime_on_retry=True,private_root_children=['builds','registration.json']),
                 sort_keys=True,indent=2))
