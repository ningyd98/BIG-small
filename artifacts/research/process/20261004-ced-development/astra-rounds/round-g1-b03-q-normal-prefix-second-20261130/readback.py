"""Verify on-disk acquired bytes, ordered first refusal and allocation independently."""
from pathlib import Path
import hashlib
import json
import math
HERE=Path(__file__).resolve().parent
P=Path('experiments/results/g1-b03-q-normal-prefix-second-20261130')
I=P/'batch/b03-q/instance'
def read(p): return json.loads(p.read_bytes())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    reg=read(HERE/'registration.public.json'); receipt=read(I/'receipt.json')
    assert receipt['allocation_sha256']==reg['allocation_sha256']==sha(I.parent/'allocation.json')
    assert receipt['batch_sha256']==reg['batch_sha256']==sha(P/'batch/allocation.json')
    assert receipt['claim_sha256']==sha(I.parent/'attempt.json')!=reg['first_claim_sha256']
    for filename,key in [('acquisition-seal','capture'),('backend-commands','full_commands'),('reset-observed','reset'),('imports','imports'),('started','started'),('camera-setup','camera_setup')]:
        assert sha(I/(filename+'.json'))==receipt[key+'_sha256']
    seal=read(I/'acquisition-seal.json')
    for name,key in [('run','run'),('online-audit','audit'),('pixel-index','index'),('offline-truth','truth')]:
        assert sha(I/(name+'.json'))==seal[key+'_sha256']
    idx=read(I/'pixel-index.json')
    assert len(idx['frames'])==len({x['frame_id'] for x in idx['frames']})==receipt['captured_frames']==152
    for x in idx['frames']:
        file=I/x['file']; assert sha(file)==x['file_sha256']
        f=read(file);assert all(f[k]==x[k] for k in ('frame_id','checksum_sha256'))
        assert f['episode_id']==idx['episode'] and f['scene_id']==idx['scene']
    ac=read(I.parent/'allocation.json');truth=read(I/'offline-truth.json')
    assert [s['physics_step'] for s in truth['samples']]==list(range(1265))
    assert truth['scene']==idx['scene']==ac['case']['scene_id'] and truth['episode']==idx['episode']
    first=truth['samples'][0];assert first['object_geom_position_m']==ac['case']['reset_fixture_center_m']
    assert math.isclose(math.atan2(first['object_geom_rotation_row_major'][3],first['object_geom_rotation_row_major'][0]),ac['case']['yaw_rad'],abs_tol=1e-12)
    contacts={str(k):truth['samples'][k]['contact_pairs'] for k in (1256,1264)}
    assert all(set(pair)=={'table','object_geom'} for pairs in contacts.values() for pair in pairs)
    actions=read(I/'run.json'); commands=read(I/'backend-commands.json')
    assert len(commands)==receipt['backend_command_count']==234
    assert [(c['type'],c['physics_step']) for c in commands[-2:]]==[('hold_current_joints',1264),('emergency_stop',1264)]
    assert [a['status'] for a in actions['actions']]==['PASS','STOPPED']+['NOT_RUN']*6
    assert actions['safe_stop']['success'] and actions['safe_stop']['details']['physics_steps']==0 and actions['lease_summary']['lease_released']
    o=read(P/'owner-evidence.json'); rows=o['events'];assert o['claim_sha256']==receipt['claim_sha256']
    assert all(r['status']=='CLEAR' for r in rows[:-1]) and rows[-1]['status']=='UNKNOWN'
    assert rows[-1]['reason'] in actions['stop']['reason'] and actions['stop']==receipt['stop']
    assert o['resets']==1 and o['requests']==155 and o['grasp']==[None] and not o['samples']
    return dict(cumulative_attempts=2,new_attempts=1,new_resets=o['resets'],unique_episode=idx['episode'],
                steps=receipt['actual_physics_steps'],dense_states=len(truth['samples']),acquired_frame_files=152,
                rgbd_requests=o['requests'],local_checks=len(rows),successful_local_checks=len(rows)-1,
                stage_status={a['skill']:a['status'] for a in actions['actions']},stop=actions['stop'],
                safe_stop_extra_steps=0,includes_grasp_return=False,physical_contacts_at_checked_steps=contacts,
                action_dispatches=receipt['action_commands'],outside_commands=receipt['outside_actions'],
                strong_source_hashes={str(p.relative_to(P)):sha(p) for p in sorted([*I.glob('*.json'),I.parent/'attempt.json',P/'owner-evidence.json'])},
                frame_index_sha256=sha(I/'pixel-index.json'),full_system_trials=0,formal=0,hardware=0,independent_scores=0)
print(json.dumps(main(),ensure_ascii=False,indent=2,sort_keys=True))
