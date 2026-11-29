"""Measure complete verification using the first archived action's inventory."""
import hashlib
import json
import sys
from pathlib import Path
from statistics import median
from time import perf_counter_ns

from cloud_edge_robot_arm.vision.worker_owner import pin_worker_source_inventory

plan = json.loads(Path(__file__).with_name("plan.json").read_bytes())
raw, = (Path(p) for p in plan["source_sha256"] if p.endswith("raw-records.json"))
assert hashlib.sha256(raw.read_bytes()).hexdigest() == plan["source_sha256"][str(raw)]
inventory = json.loads(raw.read_bytes())["actions"][0]["identity"]["source_hashes"]
driver = "src/cloud_edge_robot_arm/vision/worker_owner.py"
assert Path(sys.modules[pin_worker_source_inventory.__module__].__file__).resolve() == Path(driver).resolve()
for name, digest in inventory.items():
    actual = hashlib.sha256(Path(name).read_bytes()).hexdigest()
    if name == driver and sys.argv[1:] == ["candidate"]:
        inventory[name] = actual
    else:
        assert actual == digest, name
root = Path.cwd()
assert len(inventory) == 46 and dict(pin_worker_source_inventory(root, inventory)) == inventory
samples = []
for _ in range(101):
    start = perf_counter_ns()
    current = pin_worker_source_inventory(root, inventory)
    samples.append(perf_counter_ns() - start)
    assert dict(current) == inventory
print(json.dumps(dict(driver_sha256=inventory[driver], median_ns=median(samples), samples_ns=samples)))
