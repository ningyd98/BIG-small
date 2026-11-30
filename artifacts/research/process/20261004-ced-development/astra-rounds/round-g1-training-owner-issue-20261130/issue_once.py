"""Issue the authorized non-consuming batch from two independent owner processes."""
import json,os,subprocess,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
d=Path(__file__).resolve().parent
private=Path('experiments/results/g1-training-unified-runtime-20261130')
r=json.loads((private/'registration.json').read_bytes())
assert sorted(p.name for p in private.iterdir())==['builds','registration.json']
cmd=[sys.executable,'-B','-m','scripts.graduation.g1_complete_trials','issue-training-owner',
     '--generation',r['runtime_build_sha256'],'--registration-sha','24425de1f1f30dad1a3a010dee834c35959c936fe651c057c7609004e6ab6fe8',
     '--label',r['training_label'],'--calibration-sha',r['calibration_sha256']]
with ThreadPoolExecutor(max_workers=2) as pool:
    jobs=list(pool.map(lambda _:subprocess.run(cmd,text=True,capture_output=True),range(2)))
for n,j in enumerate(jobs):
    (d/f'issue-{n+1}.stdout').write_text(j.stdout)
    (d/f'issue-{n+1}.stderr').write_text(j.stderr)
assert all(j.returncode==0 for j in jobs) and jobs[0].stdout==jobs[1].stdout
print(jobs[0].stdout.strip())
