"""Time the imported verifier against a byte-identical archived source inventory."""
from hashlib import file_digest
import json
from pathlib import Path
from statistics import median
from sys import argv
from time import monotonic_ns

from cloud_edge_robot_arm.vision.worker_owner import pin_worker_source_inventory

plan=json.loads(Path(__file__).with_name("plan.json").read_bytes())
raw, = [Path(f) for f in plan["inputs"] if f.endswith("raw-records.json")]
with raw.open("rb") as stream:
    assert file_digest(stream,"sha256").hexdigest()==plan["inputs"][str(raw)]
inventory=json.loads(raw.read_bytes())["actions"][0]["identity"]["source_hashes"]
root=Path(argv[1]).resolve()
for f,h in inventory.items():
    with (root/f).open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()==h,f
times=[]
for _ in range(101):
    start=monotonic_ns()
    checked=pin_worker_source_inventory(root,inventory)
    times.append(monotonic_ns()-start)
    assert dict(checked)==inventory
print(json.dumps(dict(count=len(inventory),ns=times,median_ns=median(times)),indent=2))
