"""Time full file checks on the previous native run's exact source inventory."""
import hashlib
import json
from pathlib import Path
from statistics import median
from time import monotonic_ns
from cloud_edge_robot_arm.vision.worker_owner import pin_worker_source_inventory

plan = json.loads(Path(__file__).with_name("plan.json").read_bytes())
raw, = [Path(f) for f in plan["evidence_sha256"] if f.endswith("b0-worker-lease-schema-01/raw_episode_v3/raw-records.json")]
assert hashlib.file_digest(raw.open("rb"), "sha256").hexdigest() == plan["evidence_sha256"][str(raw)]
inventory = json.loads(raw.read_bytes())["actions"][0]["identity"]["source_hashes"]
name = "src/cloud_edge_robot_arm/vision/worker_owner.py"
inventory[name] = hashlib.sha256(Path(name).read_bytes()).hexdigest()
from cProfile import Profile
from pstats import Stats
durations = []
for _ in range(31):
    start = monotonic_ns()
    result = pin_worker_source_inventory(Path.cwd(), inventory)
    durations.append((monotonic_ns()-start)/1e6)
    assert dict(result) == inventory
with Profile() as profile:
    for _ in range(8):
        pin_worker_source_inventory(Path.cwd(), inventory)
stats = Stats(profile)
top = sorted(stats.stats.items(), key=lambda item: item[1][2], reverse=True)[:12]
print(json.dumps(dict(files=len(inventory), bytes=sum(Path(n).stat().st_size for n in inventory),
                      median_ms=median(durations),durations_ms=durations,
                      profile_self_seconds=[(fn[2], row[2]) for fn,row in top]),indent=2))
