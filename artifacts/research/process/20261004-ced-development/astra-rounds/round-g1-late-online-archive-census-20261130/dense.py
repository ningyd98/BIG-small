import hashlib,json
from pathlib import Path
from collections import Counter
root=Path("experiments/results/g1-continuous-payload-observation-20261125")
for key in ("physical-02/dense-fit-01","physical-03/dense-fit-01","physical-03/dense-fit-02"):
    d=root/key
    raw=(d/"rgbd-index.json").read_bytes()
    data=json.loads(raw)
    print(key,data["episode_id"],hashlib.sha256(raw).hexdigest(),dict(Counter(x["skill"] for x in data["rows"])), "receipt", (d/"sensor-receipt.json").exists(),"interrupted",(d/"interrupted.json").exists())
