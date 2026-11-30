"""Frozen-runtime, zero-action software controls. All positive states below are synthetic."""
import ast,hashlib,importlib.util,json,os,sys,threading,types
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace as NS
tree=Path.cwd().resolve()
request=json.load(sys.stdin)
assert sys.flags.isolated and sys.flags.no_site and tree.parent.name==request["generation"]
site=Path(sys.executable).absolute().parent.parent/'lib/python3.12/site-packages'
sys.path[:0]=[str(tree),str(tree/'src'),str(tree/'training/site'),str(site)]
os.environ['MUJOCO_GL']='disable'
spec=importlib.util.spec_from_file_location('bridge',sys.argv[1])
bridge=importlib.util.module_from_spec(spec);spec.loader.exec_module(bridge)
from cloud_edge_robot_arm.research import native_collection_application as owner
from cloud_edge_robot_arm.simulation.mujoco.backend import MuJoCoPhysicsBackend
from cloud_edge_robot_arm.simulation.mujoco.visual_servo import VisualServoSession
from scripts.graduation import dynamic_vision as vision

rounds=tree/'artifacts/research/process/20261004-ced-development/astra-rounds'
sys.path[:0]=[str(rounds/'round-g1-training-visual-reference-update-20261130'),
              str(rounds/'round-g1-training-approach-dispatch-20261130')]
def denial(fn):
    try:fn()
    except (TypeError,ValueError,RuntimeError,KeyError) as exc:return str(exc)
    raise AssertionError('unexpected acceptance')
folder=tree.parents[2]/'batches/train-supervised-fit'
alloc=folder/request['case']/'allocation.json'
blob=alloc.read_bytes();h=hashlib.sha256(blob).hexdigest()
assert h==request['allocation_sha256']
handoff=NS(allocation_bytes=blob,allocation_path=alloc,runtime_root=tree)
app=object.__new__(owner.NativeCollectionApplication)
assert denial(lambda:bridge._owner(handoff,app,None))=='exact live collection application required'
assert denial(lambda:bridge.run_bound_training_approach(handoff,app,None,None))=='exact live collection application required'
# Read only the original field lookups on the owned bytes, without invoking the DB/worker factory.
doc=json.loads(blob)
def selectors(function,var,source):
    import inspect,textwrap
    code=ast.parse(textwrap.dedent(inspect.getsource(function)))
    keys=[n.slice.value for n in ast.walk(code) if isinstance(n,ast.Subscript) and isinstance(n.value,ast.Name)
          and n.value.id==var and isinstance(n.slice,ast.Constant) and isinstance(n.slice.value,str)]
    return sorted({k for k in keys if k not in source})
missing=selectors(vision.Owner.__init__,'allocation',doc)
assert 'intent_descriptor' in missing and 'visual_stages_in_order' not in doc['case']

class RecordingBackend(MuJoCoPhysicsBackend):
    def __init__(self):
        super().__init__()
        self._episode_id='synthetic-recording-only'
        self.events=[]
    def _require_loaded(self):
        assert self._model is None and self._data is None
    def get_sim_time(self):
        return self.total_physics_steps/240
    def finish_guard_stop(self,cause=None):
        # Only terminal actuator/braking effects are replaced in this test double.
        with self._guard_termination_scope(cause):
            self.events.append(('recording_stop',type(cause).__name__ if cause is not None else None))
        self._guard_brake_state='COMPLETE'

class Model(NS):
    def model_copy(self,update,deep=True):return Model(**(vars(self)|update))
    def model_dump(self):return dict(vars(self))

def receipt(phase,b,frame):
    timing=dict(frame_id=frame,checksum_sha256=hashlib.sha256(frame.encode()).hexdigest(),
                physics_step=b.total_physics_steps,sim_time_s=b.get_sim_time())
    return dict(phase=phase,skill='APPROACH',status='CLEAR',reason=None,robot=timing.copy(),gate_ms=0.,**timing)

def trial(mode):
    b=RecordingBackend();first=receipt('PRE',b,'synthetic-pre')
    clock=NS(source_id=first['frame_id'],source_sha256=first['checksum_sha256'],episode=b._episode_id,
             origin=0,dispatched=True,returned=None,last_feedback=None)
    ep=NS(action_clock=clock,phase='CONTROLLER',events=[first],case=dict(task_id='synthetic-task'))
    step=Model(skill=NS(value='APPROACH'),step_id='s',parameters={})
    contract=Model(task_id='synthetic-task',steps=[step])
    ep.active=lambda:None
    ep.capture=lambda label:NS(frame_id='synthetic-feedback')
    ep.check_shield=lambda fresh,*args: check(fresh)
    def check(frame):
        if mode=='vision': raise ValueError('synthetic original Shield refusal')
        frame_id='synthetic-pre' if mode=='repeated' else frame.frame_id
        ep.events.append(receipt('FEEDBACK',b,frame_id));clock.last_feedback=b.total_physics_steps
        return dict(allowed=True,unmodified=True)
    pose=vision.Pose(x=.44,y=0,z=.045)
    code,=[v for v in vision.Episode.execute.__code__.co_consts if isinstance(v,types.CodeType) and v.co_name=='sample']
    captured=dict(self=ep,provider=NS(update=lambda fresh:pose),step=step,contract=contract,
                  started=0.,clearance=None,name='APPROACH')
    def cell(value):return (lambda:value).__closure__[0]
    original=types.FunctionType(code,vision.Episode.execute.__globals__,'sample',None,
                                tuple(cell(captured[k]) for k in code.co_freevars))
    session=VisualServoSession(original)
    ep.robot=NS(_visual_servo_session=session)
    @contextmanager
    def purpose(name,require_interval):
        assert name=='TERMINATION' and require_interval
        b.events.append(('termination_enter',None))
        try:yield
        finally:b.events.append(('termination_exit',None))
    live=NS(backend=b,progress={},recorder=NS(purpose=purpose))
    supplied=app._guard
    expected={'arbitrary':'original owner-bound guard required','cross_owner':'original owner-bound guard required',
              'wrong_tick':'wrong training feedback grid','vision':'synthetic original Shield refusal',
              'repeated':'replayed frame or missing original Shield clock','wrong_episode':'optical action session closed or changed',
              'foreign_sample':'original RGB-D feedback closure required'}
    reason=None
    try:
        with owner._collection_guard(live,supplied,1024):
            if mode=='arbitrary':b._execution_guard=lambda checkpoint:None
            if mode=='cross_owner':b._execution_guard=object.__new__(owner.NativeCollectionApplication)._guard
            if mode=='foreign_sample':session.sample=lambda t:t
            if mode=='foreign_sample':
                with bridge._borrow(ep,app,live,lambda:live):raise AssertionError('foreign sampler admitted')
            with bridge._borrow(ep,app,live,lambda:live) as (attached,read):
                if mode=='wrong_tick':b._total_physics_steps=1
                if mode=='wrong_episode':b._episode_id='another'
                result=attached.sample(vision.MotionTarget(pose,(1.,0.,0.,0.)))
                assert read()['frame_id']=='synthetic-feedback' and result.position==pose
            assert denial(read)=='optical action session closed or changed'
    except ValueError as exc:
        reason=str(exc)
    assert reason==expected.get(mode),(mode,reason)
    if mode!='foreign_sample':assert session.sample is original
    assert b._execution_guard is None and b._guard_context_ended and live.progress['guard_exited']
    assert len(b.events)==3 and b.events[1][0]=='recording_stop'
    return dict(mode=mode,reason=reason,synthetic=True,stop=b.events)
tests=[trial(m) for m in ('ok','arbitrary','cross_owner','wrong_tick','vision','repeated','wrong_episode','foreign_sample')]
print(json.dumps(dict(case=request['case'],allocation=h,owner_rejection='exact live collection application required',
       missing_original_owner_inputs=missing,missing_original_stage_order=True,synthetic_trials=tests),sort_keys=True))
