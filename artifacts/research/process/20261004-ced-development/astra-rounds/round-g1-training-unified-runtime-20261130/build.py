"""Assemble the dedicated, non-issuing local training runtime."""
import ast
import hashlib
import json
import os
import re
import shutil
import tempfile
from pathlib import Path

from scripts.graduation.g1_complete_build import print_registration_sources
from scripts.graduation.g1_formal_runtime import check_tree
from scripts.graduation.perception_io import write, sha

HERE=Path(__file__).resolve().parent
ROOT=Path.cwd().resolve()
A=HERE.parent.relative_to(ROOT)
PLAN=json.loads((HERE/'plan.json').read_bytes())
PARENT=Path(next(k for k in PLAN['inputs'] if k.endswith('/runtime-build.json'))).parent
PRIVATE=ROOT/'experiments/results/g1-training-unified-runtime-20261130/builds'
CAL=Path('experiments/results/g1-complete-cv-repair-20261125/calibration-gpu-01')
SCI=Path('/home/ningyd/文档/ChatGPT/BIGsmall/cache/isaac-sim-6.0/lib/python3.12/site-packages')


def assemble():
    for name,h in PLAN['inputs'].items():
        assert sha(Path(name))==h,name
    old=json.loads((PARENT/'runtime-build.json').read_bytes())
    check_tree(PARENT,old['runtime_files_sha256'],inherited=True)
    files={k:PARENT/k for k in old['runtime_files_sha256']}
    def current(p):
        p=Path(p)
        files[str(p)]=ROOT/p
    # Keep the parent build's generated scene/rig adapters and dynamic_vision.
    # Update the current application/guard and local clearance source closures.
    scripts=Path('scripts/graduation')
    current(scripts/'g1_complete_trials.py')
    current(scripts/'g1_complete_worker.py')
    for p in scripts.glob('g1_complete_cv_*.py'):
        if not any(w in p.stem for w in ('probe','fit','controls','readback','sweep')):
            current(p)
    for p in scripts.glob('g1_complete_cv_*_profile.json'):
        current(p)
    import_roots=['research/native_collection_application','simulation/mujoco/backend',
                  'simulation/mujoco/visual_servo','simulation/mujoco/skill_robot']
    todo=[Path('src/cloud_edge_robot_arm')/(p+'.py') for p in import_roots]
    done=set()
    while todo:
        p=todo.pop()
        if p in done: continue
        done.add(p)
        current(p)
        for n in ast.walk(ast.parse(p.read_bytes())):
            if not isinstance(n,ast.ImportFrom) or not n.module or not n.module.startswith('cloud_edge_robot_arm'):
                continue
            prefix=Path('src',*n.module.split('.'))
            for target in [prefix,*[prefix/m.name for m in n.names]]:
                target=target.with_suffix('.py') if target.with_suffix('.py').exists() else target/'__init__.py'
                if target.is_file():todo.append(target)
    for p in PLAN['inputs']:
        if p.startswith(str(A)) and not p.endswith('runtime-build.json'):
            current(p)
    current(HERE.relative_to(ROOT)/'probe.py')
    current(HERE.relative_to(ROOT)/'handoff-inputs.json')
    for p in CAL.glob('*.npy'):
        files['training/calibration/'+p.name]=p
    files['training/calibration/manifest.json']=CAL/'manifest.json'
    # Preserve every calibration frame referenced by the sealed manifest, by digest.
    manifest=json.loads((CAL/'manifest.json').read_bytes())
    for row in manifest['frames']:
        p=CAL/row['file']
        assert sha(p)==row['sha256']
        files['training/calibration/'+p.name]=p
    for row in manifest['maps'].values():
        assert sha(CAL/row['depth_file'])==row['depth_sha256']
    for name in ('scipy','scipy.libs','scipy-1.17.0.dist-info'):
        for p in (SCI/name).rglob('*'):
            if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc':
                files['training/site/'+str(p.relative_to(SCI))]=p
    binaries=print_registration_sources(ROOT)
    PRIVATE.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=PRIVATE,prefix='.stage-') as temp:
        tree=Path(temp)/'generation/runtime-source'
        tree.mkdir(parents=True)
        for k,p in files.items():
            dest=tree/k
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(p,dest)
        for k,v in binaries.items():
            (tree/k).write_bytes(v)
        inventory={str(p.relative_to(tree)):sha(p) for p in sorted(tree.rglob('*')) if p.is_file()}
        lock=dict(schema='g1.training.prepare-only-runtime.v1',baseline=PLAN['baseline'],
                  parent_runtime_build_sha256=PARENT.parent.name,
                  plan_sha256=sha(HERE/'plan.json'),runtime_files_sha256=inventory,
                  dispatch_ready=False,issued_allocation=None)
        write(tree/'runtime-build.json',lock)
        gen=sha(tree/'runtime-build.json')
        check_tree(tree,inventory)
        dest=PRIVATE/gen
        if not dest.exists():
            try:tree.parent.rename(dest)
            except OSError:
                if not dest.exists():raise
        assert sha(dest/'runtime-source/runtime-build.json')==gen
        check_tree(dest/'runtime-source',inventory)
        return gen,len(inventory)


if __name__=='__main__':
    gen,count=assemble()
    print(json.dumps(dict(generation=gen,count=count)))
