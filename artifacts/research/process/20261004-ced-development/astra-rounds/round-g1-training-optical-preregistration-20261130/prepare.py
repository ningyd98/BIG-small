"""Construct non-issuable training placement previews, writing only to stdout."""
from readonly import install
install()
import copy
import hashlib
import json
import math
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

from scripts.graduation import g1_complete_trials as issuer
from scripts.graduation import g1_dual_asset as worktree_rig
from scripts.graduation.g1_complete_cv_optical_identity import camera_hash

HERE=Path(__file__).resolve().parent
ROOT=Path.cwd().resolve()
PLAN=json.loads((HERE/'plan.json').read_bytes())
INPUT=PLAN['inputs']
FULL=Path('experiments/results/g1-complete-cv-repair-20261125')


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def check_geometry(geo,cal,asset,reg):
    require(geo['asset_path']==reg['frozen_asset'] and geo['pose_marker']['marked_asset_sha256']==
            asset.ASSET_SHA==cal['asset_sha256']==sha(ROOT/geo['asset_path']), 'rig asset mismatch')
    require(geo['camera']==cal['primary_camera']==cal['maps']['table']['camera'] and
            camera_hash(geo['camera'])==geo['development_dual']['camera_sha256'],'calibration camera mismatch')


def prepare():
    for name,expected in INPUT.items():
        p=Path(name)
        if p==Path('scripts/graduation/g1_complete_trials.py'):
            original=subprocess.check_output(['git','show',PLAN['baseline']+':'+name])
            require(hashlib.sha256(original).hexdigest()==expected,'original issuer digest')
        else:
            require(sha(p)==expected,'input changed '+name)
    require(Path(issuer.__file__).resolve()==ROOT/'scripts/graduation/g1_complete_trials.py','wrong local issuer')
    reg=read(next(Path(k) for k in INPUT if k.endswith('handoff-physics-preregistration.json')))
    tree=(ROOT/reg['frozen_runtime']).resolve()
    require(sha(tree/'runtime-build.json')==tree.parent.name,'invalid historical generation')
    env=dict(os.environ,PYTHONPATH=os.pathsep.join([str(tree),str(tree/'src')]))
    rig=json.loads(subprocess.check_output([sys.executable,'-B',str(HERE/'read_rig.py')],cwd=tree,env=env))
    lock=read(tree/'runtime-build.json')
    for key,val in rig['imports'].items():
        require(lock['runtime_files_sha256'].get(key)==val,'wrong frozen import '+key)
    asset=SimpleNamespace(FAMILY=rig['family'],ASSET_PATH=rig['asset'],ASSET_SHA=rig['sha'],BODY_MASS_KG=rig['mass'])
    geo=rig['geometry'];calpath=FULL/'calibration-gpu-01/manifest.json';cal=read(calpath)
    check_geometry(geo,cal,asset,reg)
    for v in cal['maps'].values():
        require(sha(calpath.parent/v['depth_file'])==v['depth_sha256'],'calibration map changed')
    ctrlpath=FULL/'batches/train-approach-probe-02/cvfix-t01/allocation.json'
    ctrl=read(ctrlpath);batch=read(ctrlpath.parent.parent/'allocation.json')
    item,=[r for r in batch['cases'] if r['id']=='cvfix-t01']
    require(item['allocation_sha256']==sha(ctrlpath) and ctrl['case']['claim_scope']=='training','historical software control')
    prior=read(issuer.TEMPLATE)
    common={k:ctrl[k] for k in ('plan_sha256','runtime_build_sha256','calibration_sha256','calibration_directory','scope','catalog')}
    args=dict(asset=asset,baseline=ctrl['baseline'],geometry=ctrl['geometry'],full=ctrl['sources_sha256'],
              component_digest=ctrl['component_catalog_sha256'],template_digest=sha(issuer.TEMPLATE))
    fields=('id','seed','reset_fixture_center_m','yaw_rad')
    slot={k:item[k] for k in fields}
    _,rebuilt=issuer.construct_case(prior,slot,slot=item['slot'],release=batch['release'],common=common,**args)
    require(rebuilt==ctrl,'historical issuer output differs')
    serialized=(json.dumps(rebuilt,sort_keys=True,ensure_ascii=False,allow_nan=False,indent=2)+'\n').encode()
    require(serialized==ctrlpath.read_bytes(),"historical case bytes differ")
    # Real case payloads are never returned for drafts. Only preregistration fields leave this function.
    def preview(name,role,parent,geometry):
        require(name in ('fit-a','fit-b') and role==reg['roles'][name]=='train','wrong placement role')
        require(parent==sha(tree/'runtime-build.json'),'unexpected rig generation')
        check_geometry(geometry,cal,asset,reg)
        r=reg['fresh_poses'][name]
        placement=dict(id=name,scope='training',seed=r['seed'],reset_fixture_center_m=r['object_center_m'],
                       yaw_rad=math.radians(r['yaw_deg']))
        # Null runtime/catalog explicitly prevent creating a usable native case.
        draft_common=dict(plan_sha256=None,runtime_build_sha256=None,calibration_sha256=sha(calpath),
                          calibration_directory=str(calpath.parent),scope='training',catalog=None)
        row,case=issuer.construct_case(prior,placement,slot=('fit-a','fit-b').index(name)+1,
                        release='prepare-only-training-fit',asset=asset,common=draft_common,
                        baseline=PLAN['baseline'],geometry=geometry,full={},component_digest=None,
                        template_digest=sha(issuer.TEMPLATE))
        require(case['case']['visual_seed']==row['seed']==r['seed'] and case['catalog'] is None and
                case['runtime_build_sha256'] is None,'draft changed')
        return dict(case=name,scope=role,visual_seed=row['seed'],scene_id_proposal=row['scene_id'],
                    reset_fixture_center_m=row['reset_fixture_center_m'],yaw_rad=row['yaw_rad'],
                    arm=row['arm'],view=row['view'],mass_kg=row['physical_object_mass_kg'],
                    endpoint_m=[u+v/1000 for u,v in zip(r['object_center_m'],
                    [*r['bench_target_xy_error_mm'],r['bench_target_height_above_center_mm']],strict=True)])
    cases=[preview(n,'train',tree.parent.name,geo) for n in ('fit-a','fit-b')]
    controls={}
    altered=copy.deepcopy(geo);altered['camera']['width']+=1
    for n,args in [('role',('fit-a','evaluation',tree.parent.name,geo)),('generation',('fit-a','train','0'*64,geo)),
                   ('camera',('fit-a','train',tree.parent.name,altered))]:
        try: preview(*args)
        except ValueError as exc:controls[n]=str(exc)
        else:raise AssertionError(n)
    correction_round=HERE.parent/'round-g1-training-visual-reference-update-20261130'
    trace_round=HERE.parent/'round-g1-training-approach-dispatch-20261130'
    sys.path[:0]=[str(correction_round),str(trace_round)]
    os.environ["MUJOCO_GL"]="disable"
    import entry_v2, causal_reference, training_trace
    from cloud_edge_robot_arm.simulation.mujoco import backend,visual_servo,skill_robot
    current={}
    for module in [entry_v2,causal_reference,training_trace,backend,visual_servo,skill_robot,issuer]:
        source=Path(module.__file__).resolve()
        key=str(source.relative_to(ROOT))
        current[key]=dict(current=sha(source),historical_member=lock['runtime_files_sha256'].get(key))
    return dict(current_training_imports=current,schema='g1.training.nonissuable-optical-preregistration.v1',cases=cases,
                original_case_reconstructed=sha(ctrlpath),original_case_json_equal=True,
                baseline=PLAN['baseline'],historical_rig_generation=tree.parent.name,
                actual_imports=dict(historical_rig=rig['imports'],worktree_issuer=sha(Path(issuer.__file__)),
                                    worktree_asset_module=sha(Path(worktree_rig.__file__)),worktree_asset=worktree_rig.ASSET_SHA),
                geometry=geo,calibration_manifest_sha256=sha(calpath),verified_maps=cal['maps'],controls=controls,
                deployable_generation=None,allocation=None,claim=None,reset_receipt=None,exposure=None,dispatch_ready=False)


if __name__=='__main__':
    print(json.dumps(prepare(),indent=2,sort_keys=True))
