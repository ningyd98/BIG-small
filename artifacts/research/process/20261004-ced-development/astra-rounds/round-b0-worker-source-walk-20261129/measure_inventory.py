"""Time a complete, current inventory on the same host without a worker or camera."""
import hashlib
import json
import statistics
import time
from pathlib import Path

from cloud_edge_robot_arm.vision.worker_owner import pin_worker_source_inventory

root = Path.cwd()
prior = root / "cache/research/raw/20261129-b0-hover-post-return-frame-01/raw_episode_v3/raw-records.json"
records = json.loads(prior.read_bytes())
inventory = records["actions"][0]["identity"]["source_hashes"].copy()
name = "src/cloud_edge_robot_arm/vision/worker_owner.py"
inventory[name] = hashlib.sha256((root / name).read_bytes()).hexdigest()
durations = []
for _ in range(31):
    start = time.monotonic_ns()
    verified = pin_worker_source_inventory(root, inventory)
    durations.append((time.monotonic_ns() - start) / 1e6)
    assert dict(verified) == inventory
print(json.dumps({"inventory_size":len(inventory),"worker_owner_sha256":inventory[name],
                  "durations_ms":durations,"median_ms":statistics.median(durations)},indent=2))
