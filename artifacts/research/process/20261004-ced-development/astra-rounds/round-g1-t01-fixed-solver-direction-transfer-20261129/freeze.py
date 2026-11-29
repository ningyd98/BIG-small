"""One predeclared training observation from the native five-and-a-half second trajectory."""
from pathlib import Path
import json
import sys
import numpy as np

here = Path(__file__).resolve().parent
plan = json.loads((here/"plan.json").read_bytes())
rt = Path(plan["runtime"]).resolve()
sys.path[:0] = [str(rt),str(rt/"src")]
from scripts.graduation.g1_complete_cv_geometry import Model
from scripts.graduation.g1_complete_cv_motion import MotionGeometry
from scripts.graduation.g1_complete_cv_payload import state_features
from scripts.graduation.perception_io import pinned,read,sha

for file,h in plan["inputs"].items():
    assert sha(Path(file)) == h
root = Path(plan["training"])
seal = read(root/"seal.json")
row = pinned(root/"1720/trajectory.json",seal["1720"])["rows"][0]
assert row["step"] == 1720
asset, = [Path(k) for k in plan["inputs"] if k.endswith(".xml")]
model = MotionGeometry(Model(asset))
q,dq,ctrl,c,rot = (np.asarray(row[k]) for k in ("q","dq","applied_ctrl","center","rotation"))
state = state_features(model,q[None],dq[None],ctrl[None],c[None],rot.reshape(1,3,3))[0]
assert state.shape == (39,) and np.isfinite(state).all()
print(json.dumps(dict(training_sha256=seal["1720"],origin=1720,state=state.round(7).tolist()),indent=2))
