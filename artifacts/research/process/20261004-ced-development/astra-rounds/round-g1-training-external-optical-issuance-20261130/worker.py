"""Isolated host entry for pure preparation, deterministic external publication and readback."""
import hashlib,json,os,sys,tempfile
from datetime import datetime,UTC,timedelta
from pathlib import Path
build=json.loads(Path(sys.argv[1]).read_bytes())
root=Path(sys.argv[2]).resolve()
tree=root/"builds"/build["generation"]/"runtime-source"
sys.path[:0]=[str(tree),str(tree/"src")]
os.chdir(tree)
from scripts.graduation.g1_training_candidate import prepare_candidate
from scripts.graduation.g1_training_external_prepare import documents,encode,digest
from scripts.graduation.g1_training_clearance_factory import clearance_sources
from scripts.graduation.g1_complete_cv_optical_identity import bind_allocation
from scripts.graduation.perception_io import pinned
from cloud_edge_robot_arm.research.training_measurement_contract import descriptor,measurement_digest
from cloud_edge_robot_arm.research.native_collection_resources import NativeResources
from cloud_edge_robot_arm.research import native_collection_application,native_full_horizon_recorder
from scripts.graduation import dynamic_vision,g1_training_live_session,g1_training_clearance_factory,guarded_clock
from cloud_edge_robot_arm.simulation.mujoco import training_slot_meter,training_slot_journal,training_stage_budget,backend,camera,skill_robot
def put(data):
    dest=root/"optical-preparations";dest.mkdir(exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=dest) as f:
        f.write(data);f.flush();os.fsync(f.fileno())
        try:os.link(f.name,dest/(digest(data)+".json"))
        except FileExistsError:pass
    assert (dest/(digest(data)+".json")).read_bytes()==data
    return digest(data)
lock=pinned(tree/"runtime-build.json",build["generation"])
slots=["fit-a","fit-b"]
parents={k:prepare_candidate(tree,build["derivation"],k) for k in slots}
if sys.argv[3]=="publish":
    rows=[]
    for k,parent in parents.items():
        a,p,m=documents(parent,lock)
        rows.append(dict(slot=k,allocation_sha256=put(a),protocol_sha256=put(p),measurement_sha256=m))
    index=dict(schema="g1.training.optical-prepare-batch.v1",dispatch_ready=False,generation=build["generation"],derivation=build["derivation"],slots=rows)
    print(json.dumps(dict(batch_sha256=put(encode(index)),batch=index),sort_keys=True,indent=2));sys.exit()
batch=json.loads(Path(sys.argv[3]).read_bytes())
assert batch["batch"]==pinned(root/"optical-preparations"/(batch["batch_sha256"]+".json"),batch["batch_sha256"])
out={}
def refused(call):
    try:call()
    except (ValueError,FileNotFoundError) as e:return str(e)
    raise AssertionError("negative accepted")
for k in slots:
    task=prepare_candidate(tree,build["derivation"],k,optical_batch_sha256=batch["batch_sha256"])
    a=json.loads(task.handoff.allocation_bytes);p=json.loads(task.protocol_bytes)
    assert a["case"]["id"]==k and a["attempts_authorized"]==p["attempts_authorized"]==0
    assert a["case"]["attempts"]==0 and task.handoff.receipt()["issuance_parent_generation"]==p["parent_runtime_build_sha256"]
    dt=datetime(2026,11,30,tzinfo=UTC);compiled=task.compile_task(dt,dt+timedelta(seconds=120))
    assert [s.skill.value for s in compiled.steps]==["MOVE_ABOVE","APPROACH"]
    g,asset,cal=clearance_sources(tree,task.handoff.allocation_bytes,digest(task.handoff.allocation_bytes))
    args=dict(allocation_sha256=digest(task.handoff.allocation_bytes),generation_sha256=g,asset_sha256=digest(asset.read_bytes()),calibration_sha256=digest((cal/"manifest.json").read_bytes()),reset_scene_id=a["case"]["scene_id"],reset_episode_id="OFFLINE-SOFTWARE-FIXTURE-"+k)
    identity=bind_allocation(task.handoff.allocation_bytes,**args)
    other=slots[1-slots.index(k)]
    parent_digest=measurement_digest(descriptor(parents[k].protocol_bytes))
    assert g==build["generation"] and identity.case_id==k and p["parent_measurement_sha256"]==parent_digest
    errors=dict(wrong_slot=refused(lambda:bind_allocation(task.handoff.allocation_bytes,**{**args,"reset_scene_id":json.loads(parents[other].protocol_bytes)["fixed"]["scene_id"]})),
                wrong_generation=refused(lambda:bind_allocation(task.handoff.allocation_bytes,**{**args,"generation_sha256":p["parent_runtime_build_sha256"]})),
                parent_replay=refused(lambda:clearance_sources(tree,parents[k].handoff.allocation_bytes,p["parent_allocation_sha256"])),
                parent_measurement=refused(lambda:task.for_measurement(parent_digest)),
                wrong_source=refused(lambda:bind_allocation(task.handoff.allocation_bytes,**{**args,"asset_sha256":"0"*64})),
                worker_job=refused(lambda:task.verify_job(None)))
    out[k]=dict(seed=a["case"]["visual_seed"],scene=identity.scene_id,marker=identity.marker_family,actual_generation=g,
                parent_measurement=parent_digest,measurement=task.measurement_sha256,compiled_steps=[s.skill.value for s in compiled.steps],
                offline_identity_only=True,reset_episode_observed=None,real_certificate=None,errors=errors)
loaded={}
for name,module in tuple(sys.modules.items()):
    f=getattr(module,"__file__",None)
    if f and (name.startswith(("cloud_edge_robot_arm.","scripts.graduation."))):
        path=Path(f).resolve();relative=path.relative_to(tree).as_posix();checksum=digest(path.read_bytes())
        assert checksum==lock["runtime_files_sha256"][relative],relative
        loaded[relative]=checksum
print(json.dumps(dict(slots=out,modules=loaded),sort_keys=True,indent=2))
