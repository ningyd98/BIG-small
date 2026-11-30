"""Use exact archived software fixture classes with only the candidate training entry and model."""
import ast,gzip,hashlib,json,os,sys,time
from contextlib import nullcontext
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

tree=Path.cwd().resolve()
rounddir=Path(__file__).resolve().parent
repo=Path(sys.argv[1]).resolve()
prior=rounddir.parent
vr='round-g1-training-visual-reference-update-20261130'
dr='round-g1-training-approach-dispatch-20261130'
candidate_rounds=tree/prior.relative_to(repo)
sys.path[:0]=[str(tree),str(tree/'src'),str(candidate_rounds/vr),str(candidate_rounds/dr),
              str(tree/'training/site'),str(Path(sys.executable).absolute().parent.parent/'lib/python3.12/site-packages')]
os.environ['MUJOCO_GL']='disable'
import mujoco,numpy as np
import causal_reference,entry_v2,training_trace
from cloud_edge_robot_arm.contracts import Pose
from cloud_edge_robot_arm.simulation.mujoco.backend import JointCommandState,MuJoCoPhysicsBackend
from cloud_edge_robot_arm.simulation.mujoco.visual_servo import VisualServoSession
from scripts.graduation.g1_dual_asset import ASSET_PATH
from scripts.graduation.g1_training_candidate import candidate_sources
ASSET=str(tree/ASSET_PATH)
TRAIN=repo/'experiments/results/g1-skill-handoff-20261125/physical-capture-01'
TrainingTrace=training_trace.TrainingTrace
REGISTRATIONS=entry_v2.REGISTRATIONS
run_registered_approach=entry_v2.run_registered_approach
plan=json.loads((rounddir/'plan.json').read_bytes())
assert tree.parent.name==plan['candidate']
for name,digest in plan['inputs'].items():assert hashlib.sha256((repo/name).read_bytes()).hexdigest()==digest
receipt=json.loads((prior/'round-g1-training-single-runtime-20261130/build-final.json').read_bytes())['derivation']
for slot in ('fit-a','fit-b'):candidate_sources(tree,receipt,slot)
def fixture(path,selected):
    source=ast.parse(path.read_bytes())
    nodes=[n for n in source.body if getattr(n,'name',None) in selected]
    assert len(nodes)==len(selected)
    exec(compile(ast.Module(nodes,type_ignores=[]),str(path),'exec'),globals())
fixture(prior/dr/'verify.py',{'Recorder'})
fixture(prior/vr/'verify_update.py',{'RecordingBackend','run'})
Captured=RecordingBackend
class RecordingBackend(Captured):
    def __init__(self,*args):
        super().__init__(*args)
        created.append(self)
archive=json.loads(gzip.decompress((prior/vr/'final-recording.json.gz').read_bytes()))
rows=[]
states={}
with patch.object(mujoco,'mj_step',side_effect=AssertionError('integration forbidden')),patch.object(mujoco,'mj_resetData',side_effect=AssertionError('reset forbidden')),patch.object(mujoco,'Renderer',side_effect=AssertionError('exposure forbidden')):
    for old in archive:
        case,mode=old['case'],old['mode']
        if mode not in ('zero','update','two'):continue
        created=[]
        new=run(case,mode)
        for key in ['commands','samples','target','final_q','holds','tick','reason']:
            assert json.loads(json.dumps(new[key]))==old[key],(case,mode,key)
        r,=created
        states[case+'_'+mode]=np.array([[i,*q,*dq] for i,q,dq in r.observations])
        rows.append(dict(case=case,mode=mode,commands=len(new['commands']),states=len(r.observations),matched=True))
np.savez_compressed(rounddir/'software-states.npz',**states)
print(json.dumps(dict(rows=rows,model_sha=hashlib.sha256(Path(ASSET).read_bytes()).hexdigest(),
    entry_file=str(Path(entry_v2.__file__).relative_to(tree)),candidate=tree.parent.name),sort_keys=True))
