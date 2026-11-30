"""Read-only visual Owner port for an already registered native collection job.

This host adapter is loaded alongside the issued runtime, not into its sealed files.
"""
import json
from contextlib import contextmanager
from pathlib import Path

from scripts.graduation import dynamic_vision as vision, g1_dual_trials, g1_visibility_trials
from scripts.graduation.perception_io import pinned, sha
from cloud_edge_robot_arm.edge.runtime.skill_executor import SkillExecutor
from cloud_edge_robot_arm.research import native_collection_application as collection
from cloud_edge_robot_arm.research.native_collection_grounding import action_horizons
from cloud_edge_robot_arm.simulation.mujoco.skill_robot import MuJoCoSkillRobot


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def resolve_task_context(handoff, *, issuer_template, placement_registration):
    """Derive only the original context. Never merge derived fields into signed case bytes."""
    doc=json.loads(handoff.allocation_bytes)
    case=doc['case']
    require(handoff.allocation_path.read_bytes()==handoff.allocation_bytes and
            case['claim_scope']=='training' and case['id'] in ('fit-a','fit-b'),'foreign allocation')
    template=pinned(issuer_template,'6684994cec3ce193dc8be511adf417e7f8f515f28e7ee6084a282ac2ede757cf')
    reg=pinned(placement_registration,'eb1f01cb7591ddcf31ae10a1b1de78a17f44a5688d97204b91b29d98bf1619bc')
    placement=reg['fresh_poses'][case['id']]
    require(reg['roles'][case['id']]=='train' and placement['seed']==case['visual_seed'] and
            placement['object_center_m']==case['reset_fixture_center_m'],'historical training role differs')
    stages=tuple(row['skill'] for row in action_horizons(use_v2=True))
    intent=template['intent_descriptor']
    require(tuple(template['case']['visual_stages_in_order'])==tuple(intent['stages'])==
            tuple(reg['stages'])==tuple(g1_visibility_trials.STAGES)==stages and intent['model_calls']==0,
            'intent, original contract or historical stage order differs')
    return dict(intent_descriptor=intent,visual_stages_in_order=list(stages),bounded_skill='APPROACH',
                approach_index=stages.index('APPROACH'),task_id=case['task_id'],plan_id=case['plan_id'],
                run_id=case['run_id'],role_digest=vision.digest(intent),issued_case_digest=vision.digest(case),
                role_bound_by_issued_bytes='intent_descriptor' in doc)


def _verify_resources(live,case,checksum,lease,job,geometry):
    require(live.worker.repository is live.repository and job.job_id==live.job_id and
            job.run_id==case['run_id'] and job.seed==case['visual_seed'] and
            job.reproducibility_hash==checksum,'foreign registered job')
    require(lease.job_id==job.job_id and lease.worker_id==live.worker.worker_id and
            lease.run_id==job.run_id and lease.lease_id==job.lease_id and lease.attempt==1,'foreign lease')
    require(type(live.backend) is g1_dual_trials.RegisteredAssemblyBackend and live.backend.view=='nominal'
            and not live.backend._config.domain_randomization and live.backend._episode_id
            and live.backend._config.camera_width==geometry['camera']['width']
            and live.backend._config.camera_height==geometry['camera']['height']
            and live.backend._scenario.scenario_id==case['scene_id'] and
            live.backend._scenario.seed==case['visual_seed'] and
            sha(Path(live.backend._config.model_path))==geometry['pose_marker']['marked_asset_sha256'],
            'foreign camera assembly or scene')
    require(type(live.robot) is MuJoCoSkillRobot and live.robot._backend is live.backend and
            type(live.executor) is SkillExecutor and live.executor._robot is live.robot,
            'foreign robot or executor')


class BorrowedVisionOwner(vision.Owner):
    """Borrow original lease reads. Lifecycle operations never target shared resources."""
    def __init__(self):
        raise TypeError('use borrow_visual_owner')

    def _get(self,name):
        if self._live is None:
            raise RuntimeError('visual borrow ended')
        return getattr(self._live,name)

    @property
    def repo(self):return self._get('repository')

    @property
    def worker(self):return self._get('worker')

    @property
    def begin(self):return self._get('worker_origin')[1]

    @property
    def job(self):return self.repo.get_job(self._get('job_id'))

    @property
    def backend(self):return self._get('backend')

    @property
    def robot(self):return self._get('robot')

    @property
    def executor(self):return self._get('executor')

    def current(self):
        self._get('job_id')
        live=collection._live(self._app)
        require(live is self._live,'native live owner changed')
        collection.NativeCollectionApplication.check_active(self._app)
        lease=vision.Owner.current(self)
        _verify_resources(live,self._doc['case'],self._checksum,lease,self.job,self._doc['geometry'])
        require(all(a is b for a,b in zip(self._references,
                (live.worker,live.repository,live.backend,live.robot,live.executor,live.original),strict=True)),
                'borrowed execution resources changed')
        identity=live.original.identity
        require(identity.lease_id==lease.lease_id and identity.job_id==lease.job_id
                and identity.run_id==lease.run_id and identity.worker_id==lease.worker_id
                and identity.attempt==lease.attempt and identity.episode_id==live.backend._episode_id,
                'signed original plan belongs to another live lease or episode')
        return lease

    @property
    def lease(self):
        return self.current()

    def transition(self,*args,**kwargs):
        raise RuntimeError('native owner retains all job transitions')

    def close(self,complete=None):
        self._references=()
        self._live=None
        self._app=None


@contextmanager
def borrow_visual_owner(handoff, app, *, issuer_template, placement_registration):
    ctx=resolve_task_context(handoff,issuer_template=issuer_template,placement_registration=placement_registration)
    doc=json.loads(handoff.allocation_bytes)
    live=collection._live(app)
    require(Path(collection.__file__).resolve().is_relative_to(handoff.runtime_root)
            and Path(vision.__file__).resolve().is_relative_to(handoff.runtime_root),'foreign runtime')
    require(live.worker_origin and live.job_id and live.original is not None,'no native job contract')
    original=live.original
    require(original.proposal_hash==ctx['issued_case_digest'] and original.role_bundle_hash==ctx['role_digest']
            and original.identity.task_id==ctx['task_id'] and original.identity.plan_id==ctx['plan_id']
            and tuple(s.skill.value for s in original.contract.steps)==tuple(ctx['visual_stages_in_order']),
            'native signed role or task contract differs')
    view=object.__new__(BorrowedVisionOwner)
    view._references=(live.worker,live.repository,live.backend,live.robot,live.executor,live.original)
    view._app=app
    view._live=live
    view._doc=doc
    view._checksum=sha(handoff.allocation_path)
    try:
        view.current()
        yield view
    finally:
        view.close()
