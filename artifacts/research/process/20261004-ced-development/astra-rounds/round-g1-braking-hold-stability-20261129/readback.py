"""Evaluate the archived no-pin native emergency stops, with no physics engine."""
from hashlib import file_digest
from itertools import groupby
import json
from pathlib import Path

import numpy as np

here = Path(__file__).parent
root = Path("experiments/results/g1-payload-clearance-20261125/original-stops-01")
train = Path("experiments/results/g1-complete-cv-repair-20261125/batches/train-full-04")

def sha(path):
    with path.open("rb") as handle:
        return file_digest(handle, "sha256").hexdigest()

def read(path):
    return json.loads(path.read_bytes())

for name, expected in read(here/"plan.json")["input_sha256"].items():
    assert sha(Path(name)) == expected, name
out = {}
for case in ("t01","t02"):
    directory = root/case
    receipt = read(directory/"receipt.json")
    instance = train/("cvfix-"+case)/"instance"
    for name, expected in receipt["original_sha256"].items():
        assert sha(instance/name) == expected
    assert not any(receipt["prefix_max_absolute_residuals"].values())
    samples = read(instance/"offline-truth.json")["samples"]
    z0 = samples[0]["object_position_m"][2]
    end = receipt["terminal"]
    assert end == len(samples)-1 and receipt["case"] == "cvfix-"+case
    observed, checked, rows = {}, set(), []
    for stage in receipt["stages"]:
        mode = stage["mode"]
        starts = list(range(end-8,end+1) if mode=="observed" else range(end,end+9))
        assert starts == [s["step"] for s in stage["stops"]]
        for s in stage["stops"]:
            start = s["step"]
            path = directory/f"{mode}-{start}.npz"
            assert path not in checked and sha(path) == s["sha256"]
            checked.add(path)
            with np.load(path,allow_pickle=False) as d:
                q,v,c,g = d["q"],d["qvel"],d["contacts"],d["centers"]
            assert q.shape==(241,16) and v.shape==(241,15) and c.shape==(241,4)
            assert np.isfinite(q).all() and np.isfinite(v).all()
            np.testing.assert_allclose(q[:,9:12],g[:,10],rtol=0,atol=1e-12)
            if mode=="observed":
                src = samples[start]
                assert start == src["physics_step"]
                np.testing.assert_array_equal(q[0,7:9],src["finger_positions_m"])
                np.testing.assert_array_equal(v[0,9:12],src["object_linear_velocity_m_s"])
                np.testing.assert_array_equal(v[0,12:15],src["object_angular_velocity_rad_s"])
                observed[start]=(q[0],v[0])
            elif start==end:
                np.testing.assert_array_equal(q[0],observed[end][0])
                np.testing.assert_array_equal(v[0],observed[end][1])
            h=q[:,11]-z0
            ok=((h>=.05-1e-12)&(q[:,7:9].min(axis=1)<.035)&(c[:,:2]>0).all(axis=1)
                &(np.linalg.norm(v[:,9:12],axis=1)<=.02)&(np.linalg.norm(v[:,12:15],axis=1)<=.5))
            blocks=[list(group) for value,group in groupby(range(241),key=lambda i:bool(ok[i])) if value]
            first=next((block[0] for block in blocks if len(block)>=121),None)
            rows.append(dict(mode=mode,start=start,first_complete_offset=first+120 if first is not None else None,
                             longest_s=max((len(b)-1 for b in blocks),default=0)/240,
                             first_qualifying_offset=first,minimum_height_mm=float(h.min()*1000),
                             terminal_height_mm=float(h[-1]*1000), bilateral_count=int((c[:,:2]>0).all(axis=1).sum()),
                             table_or_other_contact_count=int((c[:,2:]!=0).any(axis=1).sum()),
                             stable_at_offset_176=bool(ok[176])))
    assert len(checked)==27 and checked==set(directory.glob("*.npz"))
    out[case]=rows
print(json.dumps(out,indent=2))
