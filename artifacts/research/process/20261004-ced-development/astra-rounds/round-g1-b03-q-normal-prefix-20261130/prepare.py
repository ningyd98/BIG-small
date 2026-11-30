"""Construct and bind a single training allocation before entering EGL."""
from pathlib import Path
import hashlib
import json
import math
import shutil

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent
RAW = ROOT / "experiments/results/g1-b03-q-normal-prefix-20261130"
OLD = ROOT / "experiments/results/g1-complete-cv-repair-20261125"
PARENT = "3f6e2706bfa488c9ca57e156385e70892adab9a44729f78fc34e58361b88d0da"
RELEASE = "g1-b03-q-normal-prefix-20261130"
ID = "b03-q"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    raw = (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()
    if path.exists() and path.read_bytes() != raw:
        raise ValueError(f"frozen output changed: {path}")
    path.write_bytes(raw)
    return sha(path)


def build():
    plan = HERE / "plan.json"
    for name, h in read(plan)["input_sha256"].items():
        assert sha(ROOT / name) == h, name
    parent = OLD / "builds" / PARENT / "runtime-source"
    lock = read(parent / "runtime-build.json")
    assert sha(parent / "runtime-build.json") == PARENT
    tree = RAW / "runtime-source"
    tree.mkdir(parents=True, exist_ok=True)
    files = lock["runtime_files_sha256"].copy()
    for name, h in files.items():
        src = parent / name
        assert sha(src) == h, name
        if name == "scripts/graduation/g1_complete_cv_payload_observation.py":
            src = ROOT / name
        dst = tree / name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        files[name] = sha(dst)
    runner = "scripts/graduation/b03_q_prefix.py"
    shutil.copyfile(HERE / "entry.py", tree / runner)
    files[runner] = sha(tree / runner)
    lock.update(runtime_files_sha256=files, parent_runtime_build_sha256=PARENT, plan_sha256=sha(plan))
    generation = write(tree / "runtime-build.json", lock)
    template = OLD / "batches/train-preflight-05"
    alloc = read(template / "cvfix-t02/allocation.json")
    source = {n:files[n] for n in read(template / "source-inventory.json")}
    batchdir = RAW / "batch"
    folder = batchdir / ID
    folder.mkdir(parents=True, exist_ok=True)
    catalog = dict(alloc["catalog"])
    catalog["archived_json_sha256"] = write(batchdir / catalog["private_filename"], source)
    compact = hashlib.sha256(json.dumps(source,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
    catalog["product_compact_sorted_utf8_sha256"] = compact
    # The historical runtime’s digest() uses json.dumps(sort_keys=True) with spaces.
    old_digest = alloc["component_catalog_sha256"]
    candidates = [lambda s:json.dumps(s,sort_keys=True).encode(),lambda s:json.dumps(s,sort_keys=True,separators=(",",":")).encode()]
    encode, = [fn for fn in candidates if hashlib.sha256(fn(read(template/"source-inventory.json"))).hexdigest()==old_digest]
    alloc.update(baseline=read(plan)["baseline"],runtime_build_sha256=generation,plan_sha256=sha(plan),catalog=catalog,
                 sources_sha256=source,component_catalog_sha256=hashlib.sha256(encode(source)).hexdigest())
    scene = RELEASE + "/" + ID
    case = alloc["case"]
    case.update(id=ID,group=ID,slot=1,release=RELEASE,scene_id=scene,visual_id=scene,
                run_id=RELEASE+":"+ID,plan_id=RELEASE+":"+ID+":plan",task_id=RELEASE+":"+ID+":task",
                private_output=ID+"/instance",seed=731683,visual_seed=731683,
                reset_fixture_center_m=[0.4462,0.00855,0.035],yaw_rad=math.radians(-1.49))
    row = dict(case,allocation_file=ID+"/allocation.json",allocation_sha256=write(folder/"allocation.json",alloc))
    token=write(batchdir/"allocation.json",dict(release=RELEASE,scope="training",cases=[row],catalog=catalog,
                  runtime_build_sha256=generation,attempts_per_slot=1,plan_sha256=sha(plan)))
    print(write(HERE/"registration.public.json",dict(batch_sha256=token,allocation_sha256=row["allocation_sha256"],
                 runtime_build_sha256=generation,parent=PARENT,plan_sha256=sha(plan),source_entry_sha256=files[runner],
                 source_prepare_sha256=sha(Path(__file__)),limits=read(plan)["limits"])))

if __name__=="__main__":
    build()
