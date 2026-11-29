"""Validate exact equality of complete frames and rejection of altered inputs."""
import base64
import json
import sys
from pathlib import Path
from pydantic import ValidationError

plan=json.loads(Path(__file__).with_name("plan.json").read_bytes())
root=Path("experiments/results/g1-complete-cv-repair-20261125")
batch=root/"batches"/plan["label"]
a=json.loads((batch/"cvfix-t01/allocation.json").read_bytes())
rt=(root/"builds"/a["runtime_build_sha256"]/"runtime-source").resolve()
sys.path[:0]=[str(rt),str(rt/"src")]
from scripts.graduation.perception_io import pinned,read,sha
from cloud_edge_robot_arm.vision import observations as obs
assert sha(Path(obs.__file__))==plan["inputs"]["src/cloud_edge_robot_arm/vision/observations.py"]
raw=root/"batches"/plan["old_label"]/"cvfix-t01/instance"
seal=pinned(raw/"acquisition-seal.json",read(raw/"receipt.json")["capture_sha256"])
rows=pinned(raw/"pixel-index.json",seal["index_sha256"])["frames"]
for item in rows:
    blob=pinned(raw/item["file"],item["file_sha256"])
    f=obs.RGBDObservation.model_validate(blob)
    hits=obs._cached_channels.cache_info().hits
    assert obs.RGBDObservation.model_validate(f.model_dump())==f
    assert obs._cached_channels.cache_info().hits==hits+1
    assert f.model_dump(mode="json")==blob and f.checksum_sha256==item["checksum_sha256"]
mask=bytearray(base64.b64decode(f.valid_mask_base64))
mask[0]^=1
for change in ({"checksum_sha256":"0"*64},{"frame_id":"wrong"},{"valid_mask_base64":base64.b64encode(mask).decode()},{"width":f.width-1}):
    try: obs.RGBDObservation.model_validate(blob|change)
    except ValidationError: pass
    else: raise AssertionError(list(change))
print(json.dumps(dict(frames=len(rows),negative_controls=4,exact=True,hash=sha(Path(obs.__file__)))))
