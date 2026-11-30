"""Recompute the successor software role against the untouched four-slot source list."""
from pathlib import Path
import hashlib,json
from cloud_edge_robot_arm.vision.role_models import RoleProviderSnapshot,RoleModelBundle,configuration_hash
p=Path("cache/research/raw/20261126-b0-role-probe/current-source-01/private-probe/role-probe-report.json")
old=json.loads(p.read_bytes())
source=old["device_source_hashes"]
actual={k:hashlib.sha256(Path(k).read_bytes()).hexdigest() for k in source}
change={k:{"old":v,"successor":actual[k]} for k,v in source.items() if v!=actual[k]}
assert list(change)==["src/cloud_edge_robot_arm/vision/execution.py"]
bundle=dict(old["bundle"])
bundle["cloud_snapshot"]=RoleProviderSnapshot(**bundle["cloud_snapshot"])
assert RoleModelBundle(**bundle).digest()==old["bundle_hash"]
bundle["device_pipeline_hash"]=configuration_hash(actual)
new=RoleModelBundle(**bundle).digest()
assert new!=old["bundle_hash"]
print(json.dumps({"old_role":old["bundle_hash"],"successor_role":new,"device_change":change,
    "historical_probe_sha256":hashlib.sha256(p.read_bytes()).hexdigest(),
    "successor_measured_sends":0,"successor_qualified":False},indent=2))
