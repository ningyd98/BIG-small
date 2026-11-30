import json,subprocess,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
d=Path(__file__).resolve().parent
b=Path("experiments/results/g1-training-unified-runtime-20261130/batches/train-supervised-fit/allocation.json")
j=json.loads(b.read_bytes())
assert not (b.parents[2]/'startup-protocols').exists()
cmd=[sys.executable,'-B','-m','scripts.graduation.g1_complete_trials','issue-training-startup','--generation',j['runtime_build_sha256'],'--registration-sha',j['registration_sha256'],'--batch-sha','4b6fdeee72d2bcc6a1aa71f837cb26c7dbe2664f47ccf81a6639f416ccd28dad','--label',j['label']]
with ThreadPoolExecutor(max_workers=2) as pool:
    jobs=list(pool.map(lambda _:subprocess.run(cmd,capture_output=True,text=True),range(2)))
for i,r in enumerate(jobs):
    (d/f'publish-{i}.stdout').write_text(r.stdout)
    (d/f'publish-{i}.stderr').write_text(r.stderr)
assert jobs[0].stdout==jobs[1].stdout and all(r.returncode==0 for r in jobs)
print(jobs[0].stdout.strip())
