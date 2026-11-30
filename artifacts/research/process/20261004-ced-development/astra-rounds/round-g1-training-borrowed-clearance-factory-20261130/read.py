import ast,hashlib,json
from pathlib import Path
from scripts.graduation.g1_training_clearance_factory import clearance_sources
from scripts.graduation.g1_complete_cv_optical_identity import bind_allocation
from scripts.graduation.g1_complete_worker import native_reset_ids
p=Path(__file__).resolve().parent
def read(q):return json.loads(q.read_bytes())
def sha(q):return hashlib.sha256(q.read_bytes()).hexdigest()
tree=Path("experiments/results/g1-training-single-runtime-20261130/builds/511b159c390e5592383ee56575ae6c8e8841934f6c488c6654464275046d215b/runtime-source")
out={}
for slot in ("fit-a","fit-b"):
    f=tree/"training/issuance/batches/train-supervised-fit"/slot/"allocation.json"
    assert sha(f)==read(p/"plan.json")["inputs"][str(f)]
    alloc=read(f)
    try:clearance_sources(tree,f.read_bytes(),sha(f))
    except ValueError as e:reason=str(e)
    else:raise AssertionError("actual unissued candidate accepted")
    assert reason=="issued optical allocation does not bind actual runtime generation"
    out[slot]=dict(actual_generation=sha(tree/"runtime-build.json"),issued_generation=alloc["runtime_build_sha256"],
                   allocation_sha256=sha(f),first_refusal=reason)
# Original positive. Only sealed training identity/RESET and optical role rows, no backend creation.
d=Path('experiments/results/g1-complete-cv-repair-20261125/batches/train-full-04/cvfix-t02')
f=d/'allocation.json';alloc=read(f);run=read(d/'instance/run.json');loc=read(d/'instance/local-clearance.json')
assert sha(d/'instance/run.json')==read(d/'instance/acquisition-seal.json')['run_sha256']
assert sha(d/'instance/local-clearance.json')==read(d/'instance/local-clearance-seal.json')['local_clearance_sha256']
scene,ep=native_reset_ids(read(d/'instance/reset-observed.json'),alloc['case']['scene_id'],read(d/'instance/pixel-index.json')['episode'])
archive_tree=d.parents[2]/"builds"/alloc["runtime_build_sha256"]/"runtime-source"
assert sha(archive_tree/"runtime-build.json")==alloc["runtime_build_sha256"]
assert sha(archive_tree/alloc["geometry"]["asset_path"])==alloc["asset_sha256"]
assert sha(Path(alloc["calibration_directory"])/"manifest.json")==alloc["calibration_sha256"]
binding=bind_allocation(f.read_bytes(),allocation_sha256=sha(f),generation_sha256=alloc['runtime_build_sha256'],
    calibration_sha256=alloc['calibration_sha256'],asset_sha256=alloc['asset_sha256'],reset_scene_id=scene,reset_episode_id=ep)
roles=run['frame_roles']
terminal,pre=[next(r for r in roles if r['label']==label) for label in ('MOVE_ABOVE/POST','APPROACH/PRE')]
assert (terminal['physics_step'],terminal['frame_id'],terminal['checksum_sha256'])==(pre['physics_step'],pre['frame_id'],pre['checksum_sha256'])
out['archived_training']=dict(binding_generation=binding.generation_sha256,episode=ep,first_move_gate=next(r['status'] for r in loc['rows'] if r['skill']=='MOVE_ABOVE' and r['phase']=='PRE'),post_to_pre_frame_id=pre['frame_id'],post_to_pre_step=pre['physics_step'],source_sha256={n:sha(d/n) for n in ('allocation.json','instance/run.json','instance/local-clearance.json','instance/reset-observed.json','instance/pixel-index.json')})
print(json.dumps(out,indent=2))
