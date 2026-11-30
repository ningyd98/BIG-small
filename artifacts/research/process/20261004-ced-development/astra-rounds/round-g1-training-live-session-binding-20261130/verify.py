import json,subprocess,sys
from pathlib import Path
from scripts.graduation.g1_training_owner_issue import prepare_worker, registry, LABEL, pinned, sha
repo=Path.cwd()
here=Path(__file__).resolve().parent
private=repo/registry.PRIVATE
folder=private/'batches'/LABEL
register=private/'registration.json'
batch_sha='4b6fdeee72d2bcc6a1aa71f837cb26c7dbe2664f47ccf81a6639f416ccd28dad'
batch=pinned(folder/'allocation.json',batch_sha)
result=[]
for row in batch['cases']:
    handoff=prepare_worker(repo,generation=batch['runtime_build_sha256'],registration=sha(register),label=LABEL,
              calibration=batch['calibration_sha256'],batch_sha=batch_sha,case_id=row['id'],case_sha=row['allocation_sha256'])
    msg=handoff.receipt()
    proc=subprocess.run([sys.executable,'-I','-S','-B',str(here/'isolated.py'),
             str(repo/'scripts/graduation/g1_training_live_session.py'),str(here/'red.py')],
             input=json.dumps(msg),text=True,capture_output=True,cwd=handoff.runtime_root)
    if proc.returncode: raise RuntimeError(proc.stderr)
    result.append(json.loads(proc.stdout))
assert sorted(str(p.relative_to(folder)) for p in folder.rglob('*') if p.is_file())==['allocation.json','fit-a/allocation.json','fit-b/allocation.json']
print(json.dumps(result,indent=2,sort_keys=True))
