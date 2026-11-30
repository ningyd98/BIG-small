import json,subprocess,sys
from pathlib import Path
from scripts.graduation.g1_training_owner_issue import prepare_worker,registry,LABEL,pinned,sha
repo=Path.cwd();here=Path(__file__).resolve().parent
plan=json.loads((here/'plan.json').read_bytes())
source=next(repo/k for k in plan['inputs'] if 'train-radial30' in k)
historical=next(repo/k for k in plan['inputs'] if k.endswith('handoff-physics-preregistration.json'))
private=repo/registry.PRIVATE
folder=private/'batches'/LABEL
bsha='4b6fdeee72d2bcc6a1aa71f837cb26c7dbe2664f47ccf81a6639f416ccd28dad'
batch=pinned(folder/'allocation.json',bsha)
rows=[]
for row in batch['cases']:
    h=prepare_worker(repo,generation=batch['runtime_build_sha256'],registration=sha(private/'registration.json'),
                     label=LABEL,calibration=batch['calibration_sha256'],batch_sha=bsha,
                     case_id=row['id'],case_sha=row['allocation_sha256'])
    p=subprocess.run([sys.executable,'-I','-S','-B',str(here/'isolated.py'),
                      str(repo/'scripts/graduation/g1_training_borrowed_owner.py'),str(source),str(historical)],
                     cwd=h.runtime_root,text=True,input=json.dumps(h.receipt()),capture_output=True)
    if p.returncode:raise RuntimeError(p.stderr)
    rows.append(json.loads(p.stdout))
assert sorted(str(p.relative_to(folder)) for p in folder.rglob('*') if p.is_file())==['allocation.json','fit-a/allocation.json','fit-b/allocation.json']
print(json.dumps(rows,indent=2,sort_keys=True))
