"""Compare scoped and normal decoding on every preceding native exposure."""
import base64
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

plan=json.loads(Path(__file__).with_name("plan.json").read_bytes())
root=Path("experiments/results/g1-complete-cv-repair-20261125")
batch=root/"batches"/plan["label"]
a=json.loads((batch/"cvfix-t01/allocation.json").read_bytes())
rt=(root/"builds"/a["runtime_build_sha256"]/"runtime-source").resolve()
sys.path[:0]=[str(rt),str(rt/"src")]
from scripts.graduation.g1_complete_cv_calibrate import axial, frame_depth_scope
from scripts.graduation.perception_io import pinned,read
from cloud_edge_robot_arm.vision.observations import RGBDObservation
raw=root/"batches"/plan["old_label"]/"cvfix-t01/instance"
seal=pinned(raw/"acquisition-seal.json",read(raw/"receipt.json")["capture_sha256"])
rows=pinned(raw/"pixel-index.json",seal["index_sha256"])["frames"]
previous=None
for item in rows:
    f=RGBDObservation.model_validate(pinned(raw/item["file"],item["file_sha256"]))
    expected=base64.b64decode(f.depth_float32_base64)
    with frame_depth_scope(f):
        first=axial(f)
        second=axial(f)
        assert not first.flags.writeable and np.shares_memory(first,second)
        assert first.shape==(f.height,f.width) and first.tobytes()==expected
        if previous is not None:
            other=axial(previous)
            assert not np.shares_memory(first,other)
            try:
                with frame_depth_scope(previous):
                    assert axial(previous).tobytes()==other.tobytes()
                    raise LookupError
            except LookupError:
                assert np.shares_memory(axial(f),first)
    assert not np.shares_memory(axial(f),first)
    previous=f
print(json.dumps(dict(frames=len(rows),generation=a["runtime_build_sha256"],exact=True)))
