"""Recompute conditional 3-D error from sealed blind estimates and native truth."""
from collections import Counter, defaultdict
from hashlib import file_digest
import json
import math
from pathlib import Path

here = Path(__file__).parent
public = here.parent / "round-g1-formal-paired-20261124"
raw = Path("experiments/results/g1-formal-paired-20261124")
scoring = raw / "scoring-q6lm7_gt"

def sha(path):
    with path.open("rb") as handle:
        return file_digest(handle, "sha256").hexdigest()

def read(path, expected=None):
    if expected is not None:
        assert sha(path) == expected, path
    return json.loads(path.read_bytes())

def summarize(values, total):
    ordered = sorted(values)
    position = (len(ordered) - 1) * .9
    i = math.floor(position)
    percentile = ordered[i] + (position-i)*(ordered[math.ceil(position)]-ordered[i])
    return dict(valid=len(values), total=total, coverage=len(values)/total, p90_mm=percentile,
                over_10_mm=sum(x>10 for x in values), max_mm=ordered[-1])

for name, expected in read(here/"plan.json")["input_sha256"].items():
    assert sha(Path(name)) == expected, name
ev = read(public/"evidence-verification.public.json")
files = read(raw/"originals-manifest.json", ev["originals_manifest_sha256"])["files"]
assert {str(f.relative_to(raw)) for folder in ("trials","claims") for f in (raw/folder).rglob("*") if f.is_file()} == set(files)
for name, descriptor in files.items():
    path = raw/name
    assert path.stat().st_size == descriptor["bytes"] and sha(path) == descriptor["sha256"], name
verification = read(public/"scoring-verification.public.json")
for name, digest in verification["result_sha256"].items():
    assert all(sha(p/name) == digest for p in (public, scoring/"score-one", scoring/"score-two"))
seal = read(scoring/"blind-one/seal.json", verification["blind_seal_sha256"])
assert sha(scoring/"blind-two/seal.json") == verification["blind_seal_sha256"]
index = read(scoring/"packets/index.json", seal["index_sha256"])
assert set(index) == set(seal["packets"])
cases = read(public/"paired-results.public.json")["cases"]
visibility = read(public/"live-visibility.public.json")["by_arm"]
results, arms, counts, used, frame_ids = {}, defaultdict(list), Counter(), set(), set()
allocations = {r["id"]:r for r in read(public/"trial-allocation.public.json")["cases"]}
assert set(allocations) == {c["id"] for c in cases} and len(cases) == 8
for case in cases:
    slot = case["id"]
    allocation = allocations[slot]
    assert all(case[k] == allocation[k] for k in ("scene_id","arm","allocation_sha256","group","seed","asset_sha256"))
    origin = raw/"trials"/slot/"instance"
    token = read(origin/"acquisition-seal.json", case["capture_seal_sha256"])["index_sha256"]
    assert token not in used
    used.add(token)
    bundle = index[token]
    truth = read(origin/"offline-truth.json", case["truth_sha256"])
    assert bundle["scene"] == bundle["registered_scene"] == case["scene_id"] == truth["scene"]
    assert bundle["episode"] == case["episode"] == truth["episode"] and bundle["mode"] == case["arm"]
    assert truth["allocation_sha256"] == case["allocation_sha256"] and truth["asset_sha256"] == case["asset_sha256"]
    packet = token+".json"
    assert seal["packets"][token] == case["blind_set_sha256"] == sha(scoring/"blind-two"/packet)
    pixels = read(scoring/"blind-one"/packet, seal["packets"][token])
    errors, refused, last = [], Counter(), None
    for px, src in zip(pixels, bundle["frames"], strict=True):
        assert all(px[k] == src[k] for k in ("frame_id","file_sha256","checksum_sha256","physics_step"))
        assert px["frame_id"] not in frame_ids
        frame_ids.add(px["frame_id"])
        state = truth["samples"][px["physics_step"]]
        assert state["episode_id"] == truth["episode"] and state["physics_step"] == px["physics_step"]
        assert math.isclose(state["sim_time_s"],px["time"],rel_tol=0,abs_tol=1e-12)
        if not px["usable"]:
            refused[px["reason"]] += 1
            continue
        assert px["selected_id"] in px["observed_ids"] and px["selected_id"] in px["usable_ids"]
        top = [state["object_geom_position_m"][j] + state["object_geom_rotation_row_major"][3*j+2]
               * state["object_half_extent_m"][2] for j in range(3)]
        error = 1000 * math.dist(top, px["top_m"])
        assert math.isfinite(error)
        errors.append(error)
        last = dict(step=px["physics_step"], error_mm=error)
    data = summarize(errors,len(pixels))
    old = case["overall_pixels"]
    assert (data["valid"],data["total"]) == (old["usable"],old["frames"])
    assert abs(data["p90_mm"]-old["top_p90_mm"]) < 1e-9
    results[slot] = dict(**data, first_valid_error_mm=errors[0],last_valid=last,rejections=dict(refused))
    arms[case["arm"]].extend(errors)
    counts[case["arm"]] += len(pixels)
assert used == set(index) and len(frame_ids) == seal["n_frames"]
summary = {arm:summarize(errors,counts[arm]) for arm,errors in arms.items()}
for arm,data in summary.items():
    old = visibility[arm]["all_frames"]
    assert (data["valid"],data["total"]) == (old["usable"],old["frames"])
    assert abs(data["p90_mm"]-old["top_p90_mm"]) < 1e-9
print(json.dumps(dict(original_files=len(files),original_bytes=sum(v["bytes"] for v in files.values()),
                      unique_frames=len(frame_ids),by_arm=summary,by_slot=results),indent=2))
