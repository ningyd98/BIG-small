"""Check the two sealed real prefixes through the changed final shutter."""
import gzip
import hashlib
import json
import math
from pathlib import Path

here = Path(__file__).resolve().parent
def read(p):
    return json.loads(p.read_bytes())
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
plan = read(here/"plan.json")
old = here.parent/"round-g1-grid04-live-retained-clearance-20261129"
assert sha(old/"plan.json") == plan["inputs"][str((old/"plan.json").relative_to(Path.cwd()))]
assert sha(old/"result.public.json") == plan["inputs"][str((old/"result.public.json").relative_to(Path.cwd()))]

def load(d):
    root = Path(read(d/"plan.json")["output"])
    assert sha(root/"seal.json") == read(d/"result.public.json")["seal_sha256"]
    seal = read(root/"seal.json")
    case = "g1-lift-grid-04"
    def checked(f):
        path = root/case/f
        assert sha(path) == seal[str(path.relative_to(root))]
        return path
    rows = read(checked("rgbd-index.json"))["rows"]
    labels = read(checked("offline-physics.json"))["frame_labels"]
    return [(row["robot"],label,json.loads(gzip.decompress(checked(row["file"]).read_bytes())))
            for row,label in zip(rows,labels,strict=True)]
a,b = load(old),load(here)
channels = ("rgb_png_base64","depth_float32_base64","valid_mask_base64")
for i,((r,l,x),(s,m,y)) in enumerate(zip(a,b,strict=True)):
    assert x["episode_id"] != y["episode_id"]
    assert all(x[k] == y[k] for k in ("intrinsics","camera_to_world","width","height","depth_convention","calibration_version","sim_time_s"))
    assert r["physics_step"] == s["physics_step"] == l["physics_step"] == m["physics_step"]
    if i < len(a)-1:
        assert all(x[k] == y[k] for k in channels)
        assert all(r[k]==s[k] for k in ("native_last_command_seq","camera_joint_positions_rad","camera_finger_positions_m"))
assert r["physics_step"]==2112 and a[-2][0]["physics_step"]==2104
print(json.dumps(dict(equal_prefix_shutters=len(a)-1, terminal_channels_equal={k:x[k]==y[k] for k in channels},
                      object_center_displacement_mm=math.dist(l["center_m"],m["center_m"])*1000,
                      terminal_applied_sequences=[r["native_last_command_seq"],s["native_last_command_seq"]]),indent=2))
