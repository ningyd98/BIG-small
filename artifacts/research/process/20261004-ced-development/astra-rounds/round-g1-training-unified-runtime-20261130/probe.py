"""Run with -I -S -B; only this interpreter's dependency directory is admitted."""
import hashlib
import importlib.util
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

tree=Path.cwd().resolve()
gen=tree.parent.name
assert len(gen)==64 and sys.flags.isolated and sys.flags.no_site
here=Path(__file__).resolve().parent
rounds=here.parent
v2=rounds/'round-g1-training-visual-reference-update-20261130'
v1=rounds/'round-g1-training-approach-dispatch-20261130'
vendor=tree/'training/site'
# -S disables .pth and editable finders, while retaining the project interpreter's ABI.
site=Path(sys.executable).absolute().parent.parent/'lib/python3.12/site-packages'
project=site.parents[3]
assert tree.is_relative_to(project) and site.is_dir()
def audit(event,args):
    if event=='open':
        name,_,flags=args
        if isinstance(name,(str,bytes,os.PathLike)):
            p=Path(os.fsdecode(name)).resolve()
            if p.is_relative_to(project) and not (p.is_relative_to(tree) or p.is_relative_to(site)):
                raise PermissionError('foreign project input')
        if flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC):
            raise PermissionError('writable open in read-only probe')
sys.addaudithook(audit)
sys.path[:0]=[str(tree),str(tree/'src'),str(v2),str(v1),str(vendor),str(site)]
os.environ['MUJOCO_GL']='disable'
from scripts.graduation import g1_complete_trials as issuer,g1_complete_worker as worker,g1_dual_asset as rig
from scripts.graduation.g1_formal_runtime import check_tree
from cloud_edge_robot_arm.research import native_collection_application as owner
from cloud_edge_robot_arm.simulation.mujoco import backend,visual_servo,skill_robot
import entry_v2,causal_reference,training_trace
import scipy
from scipy.interpolate import CubicSpline
from unittest.mock import patch
import mujoco
import numpy as np
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
lock=tree/'runtime-build.json'
assert sha(lock)==gen
inventory=json.loads(lock.read_bytes())['runtime_files_sha256']
check_tree(tree,inventory)
modules={}
for m in (issuer,worker,rig,owner,backend,visual_servo,skill_robot,entry_v2,causal_reference,training_trace,scipy):
    p=Path(m.__file__).resolve();k=str(p.relative_to(tree))
    assert inventory[k]==sha(p)
    modules[m.__name__]=k
negative=False
try: (project/'src/cloud_edge_robot_arm/__init__.py').read_bytes()
except PermissionError: negative=True
assert negative
for name in sys.modules:
    if name.startswith(('scripts.graduation','cloud_edge_robot_arm','scipy')):
        p=getattr(sys.modules[name],'__file__',None)
        if p: assert Path(p).resolve().is_relative_to(tree),(name,p)
rig.validate_asset(tree)
geometry=rig.geometry_descriptor()
rig.validate_geometry(geometry)
draft=json.loads((rounds/'round-g1-training-optical-preregistration-20261130/preregistration.json').read_bytes())
assert draft['geometry']==geometry
cal=tree/'training/calibration'
assert sha(cal/'manifest.json')==draft['calibration_manifest_sha256']
m=json.loads((cal/'manifest.json').read_bytes())
assert m['primary_camera']==geometry['camera'] and m['asset_sha256']==rig.ASSET_SHA
for row in m['maps'].values():assert sha(cal/row['depth_file'])==row['depth_sha256']
assert sha(entry_v2.GENERATOR)==next(v for k,v in entry_v2.INPUTS.items() if k.endswith('trajectory.py'))
spec=importlib.util.spec_from_file_location('training_generator',entry_v2.GENERATOR)
g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
nominal_module=str(Path(g.__file__).relative_to(tree))
# Inspect the real guard port without asserting a registered reset/episode.
try:
    worker.LocalClearance(geometry,tree/rig.ASSET_PATH,cal,calibration_sha256=sha(cal/'manifest.json'),isolated_scene=False)
except ValueError as exc:
    unbound_guard=str(exc)
    assert 'exclusive development workspace required' in unbound_guard
else: raise AssertionError('unbound optical guard admitted')
# Test real Python import resolution against the outside-worktree barrier.
foreign=project/'cache/worktrees/harness-candidate-v10-phase2-20261121/scripts/graduation/g1_dual_asset.py'
spec=importlib.util.spec_from_file_location('foreign_rig',foreign)
try: spec.loader.exec_module(importlib.util.module_from_spec(spec))
except PermissionError: pass
else: raise AssertionError('external project import accepted')
# Official tree verifier must reject a proposed inventory with one corrupted digest.
wrong=dict(inventory)
wrong[rig.ASSET_PATH]='0'*64
try: check_tree(tree,wrong)
except ValueError as exc: assert 'changed frozen source' in str(exc)
else: raise AssertionError('altered claimed digest accepted')
anchors=json.loads((here/'handoff-inputs.json').read_bytes())
model=mujoco.MjModel.from_xml_path(str(tree/rig.ASSET_PATH))
compiled_refs={}
samples=[]
for i,d in enumerate(draft['cases'],1):
    placement=dict(id=d['case'],seed=d['visual_seed'],reset_fixture_center_m=d['reset_fixture_center_m'],yaw_rad=d['yaw_rad'])
    row,doc=issuer.construct_case(dict(case={}),placement,slot=i,release='prepare-only-training-fit',asset=rig,
             common=dict(scope='training'),baseline=None,geometry=geometry,full={},component_digest=None,template_digest=None)
    assert row['scene_id']==d['scene_id_proposal'] and doc['case']['visual_seed']==entry_v2.REGISTRATIONS[d['case']][0]
    assert np.array_equal(entry_v2.REGISTRATIONS[d['case']][1],d['endpoint_m'])
    with patch.object(mujoco,'mj_step',side_effect=AssertionError),patch.object(mujoco,'mj_resetData',side_effect=AssertionError),patch.object(mujoco,'Renderer',side_effect=AssertionError):
        q0=np.array(anchors[d['case']]['hold_positions_rad'])
        spline,nodes,_,duration=g.nominal(model,q0,np.array(d['endpoint_m']))
        bounds=g.bounds(spline)
        assert duration+.1<10 and np.array_equal(nodes[0],q0)
        assert abs(bounds[:,1]).max()<=.5 and abs(bounds[:,2]).max()<=.5/.3
        compiled_refs[d['case']]=dict(nodes=len(nodes),duration_s=duration,
                       sha256=hashlib.sha256(nodes.astype('<f8').tobytes()).hexdigest())
    samples.append(row['scene_id'])
try:
    entry_v2.run_registered_approach(object.__new__(backend.MuJoCoPhysicsBackend),role='train',case='fit-a',
                                     episode_id=None,session=None,trace=None,read_exposure=None)
except ValueError as err:
    rejection=str(err)
    assert rejection=='training owner not registered for physical dispatch'
else: raise AssertionError('unguarded native dispatch')
print(json.dumps(dict(generation=gen,inventory=len(inventory),modules=modules,rig=rig.ASSET_SHA,
       geometry_sha256=hashlib.sha256(json.dumps(geometry,sort_keys=True).encode()).hexdigest(),
       calibration=sha(cal/'manifest.json'),scipy=scipy.__version__,generator=nominal_module,
       compiled_training_references=compiled_refs,external_packages=dict(numpy=np.__version__,mujoco=mujoco.__version__),guard_rejection=unbound_guard,wrong_inventory_rejected=True,foreign_import_rejected=True,constructed=samples,foreign_read_rejected=negative,dispatch_rejection=rejection),sort_keys=True,indent=2))
