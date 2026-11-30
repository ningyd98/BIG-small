"""Zero-integration dispatch verification. Only command-following synthetic observations."""
import hashlib
import json
import sys
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.append('/home/ningyd/文档/ChatGPT/BIGsmall/cache/isaac-sim-6.0/lib/python3.12/site-packages')
import mujoco
import numpy as np
from training_entry import HERE, INPUTS, REGISTRATIONS, run_registered_approach
from cloud_edge_robot_arm.contracts import Pose
from cloud_edge_robot_arm.simulation.mujoco.backend import JointCommandState
from cloud_edge_robot_arm.simulation.mujoco.visual_servo import VisualServoSession

ASSET = next(p for p in INPUTS if p.endswith('.xml'))
TRAIN = Path('experiments/results/g1-skill-handoff-20261125/physical-capture-01')


class Recorder:
    def __init__(self, case, mode):
        self.mode = mode
        self._model = mujoco.MjModel.from_xml_path(ASSET)
        self._data = mujoco.MjData(self._model)
        self._model_parameters = {}
        self._mjspec_xml_sha256 = ''
        self._config = SimpleNamespace(model_path=ASSET, physics_dt_s=1/240, control_dt_s=.02)
        self._scenario = SimpleNamespace(seed=REGISTRATIONS[case][0])
        self._episode_id = 'synthetic-' + case
        self._execution_guard = self.guard
        self.estop_engaged = False
        self._joint_names = [self._model.joint(i).name for i in range(7)]
        start, = [a['start_step'] for a in json.loads((TRAIN/case/'actions.json').read_text()) if a['stage']=='APPROACH']
        hold, = [c for c in json.loads((TRAIN/case/'commands.json').read_text()) if c['physics_step']==start and c['type']=='hold_current_joints']
        self.start = self.total_physics_steps = start
        self.command = np.array(hold['applied_target_positions_rad'])
        self._data.qpos[:7] = self.command
        mujoco.mj_fwdPosition(self._model,self._data)
        self.command_records = [dict(hold,episode_id=self._episode_id,sim_time_s=self.get_sim_time())]
        self.commands = []
        self.samples = []
        self.observations = []
        self.holds = []

    def guard(self):
        if self.mode=='guard' and self.tick==7:
            raise ValueError('synthetic execution guard rejected')

    @property
    def tick(self):
        return self.total_physics_steps-self.start

    def get_contacts(self):
        return []

    def sensor_capture_on_demand(self):
        return nullcontext()

    def get_tcp_pose(self):
        return Pose(**dict(zip('xyz', self._data.site_xpos[self._model.site('tcp').id])))

    def get_sim_time(self):
        return self.total_physics_steps/240

    def get_joint_command_state(self):
        return JointCommandState(tuple(self.command),(0.,)*7,self.get_sim_time())

    def hold_current_joints(self):
        self.holds.append(self.tick)

    def apply_joint_targets(self, command):
        self.guard()
        self.command = np.array(command.positions)
        self.commands.append((self.tick,self.command.tolist()))

    def step(self, n):
        assert n==1
        self.guard()
        self.total_physics_steps+=1
        if self.mode!='timeout':
            self._data.qvel[:7]=240*(self.command-self._data.qpos[:7])
            self._data.qpos[:7]=self.command
        mujoco.mj_fwdPosition(self._model,self._data)
        self.observations.append((self.tick,self._data.qpos[:7].tolist(),self._data.qvel[:7].tolist()))
        self.guard()

    def sample(self,target):
        self.samples.append(self.tick)
        if self.mode=='vision' and self.tick==8:
            raise ValueError('synthetic optical rejection')
        return target


def trial(case,mode):
    r=Recorder(case,mode)
    if mode=='estop': r.estop_engaged=True
    if mode=='clock': r._config.control_dt_s=.03
    if mode=='hold': r.command_records[-1]['physics_step']-=1
    if mode=='unguarded': r._execution_guard=None
    session=VisualServoSession(r.sample)
    try:
        result=run_registered_approach(r,role='test' if mode=='role' else 'train',
                                       case=case,episode_id=r._episode_id,session=session)
        success=result.success
        reason=result.error_code
    except ValueError as e:
        success=False
        reason=str(e)
    if mode in ['role','clock','hold','unguarded','estop']:
        assert not success and not r.commands and not r.samples and r.tick==0
    else:
        assert [x[0] for x in r.commands]==list(range(0,r.commands[-1][0]+1,5))
        assert r.samples==list(range(0,r.samples[-1]+1,8))
        assert [x[0] for x in r.observations]==list(range(1,r.tick+1))
        if mode=='ok':
            assert success and not r.holds and r.tick<2400
            assert r.commands[-1][1]==r.commands[-2][1]
            assert session.records[-1]['position_error_m']<=.005 and session.records[-1]['orientation_error_deg']<=5
        else:
            assert not success and r.holds==[r.tick]
            assert r.tick=={'guard':7,'vision':8,'timeout':2400}[mode]
    return dict(case=case,mode=mode,synthetic=True,success=success,reason=reason,
                trace_sha256=hashlib.sha256(json.dumps([r.commands,r.samples,r.observations],separators=(',',':')).encode()).hexdigest(),
                ticks=r.tick,commands=len(r.commands),feedback=len(r.samples),holds=r.holds,
                terminal=session.terminal_reason,
                terminal_position_error_m=session.records[-1]['position_error_m'] if session.records else None)


if __name__=='__main__':
    with patch.object(mujoco,'mj_step',side_effect=AssertionError('native integration forbidden')), patch.object(mujoco,'mj_resetData',side_effect=AssertionError('reset forbidden')), patch.object(mujoco,'Renderer',side_effect=AssertionError('exposure forbidden')):
        cases=[('fit-a',m) for m in ('role','clock','hold','unguarded','estop','guard','vision','timeout','ok')]+[('fit-b','ok')]
        print(json.dumps([trial(*c) for c in cases],indent=2))
