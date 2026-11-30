"""Recompute the two archived swept-volume decisions from the registered generation."""
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from scripts.graduation import g1_complete_worker as worker
from scripts.graduation.g1_complete_cv_optical_identity import bind_allocation
from scripts.graduation.g1_complete_cv_support_domain import TOLERANCE, locate, optically_supported, state_rows
from scripts.graduation.g1_complete_cv_clearance import _xyz

TOP=Path(sys.argv[1]).resolve()
PUBLIC=Path(__file__).parent.parent/'round-g1-b03-q-normal-prefix-second-20261130'/'approach-domain'
RAW=TOP/'experiments/results/g1-b03-q-normal-prefix-second-20261130'
SLOT=RAW/'batch/b03-q'
I=SLOT/'instance'
def read(p): return json.loads(p.read_bytes())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def compare():
    for path,h in read(PUBLIC/'plan.json')['input_sha256'].items(): assert sha(TOP/path)==h
    reg=read(PUBLIC.parent/'registration.public.json')
    ac=read(SLOT/'allocation.json')
    ix=read(I/'pixel-index.json')
    owner=read(RAW/'owner-evidence.json')
    identity=bind_allocation((SLOT/'allocation.json').read_bytes(),allocation_sha256=reg['allocation_sha256'],
            generation_sha256=reg['runtime_build_sha256'],calibration_sha256=ac['calibration_sha256'],
            asset_sha256=ac['asset_sha256'],reset_scene_id=ix['scene'],reset_episode_id=ix['episode'])
    tree=worker.ROOT; assert tree.parent.name==sha(tree/'runtime-build.json')==reg['runtime_build_sha256']
    cert=worker.LocalClearance(ac['geometry'],tree/ac['geometry']['asset_path'],Path(ac['calibration_directory']),
                calibration_sha256=ac['calibration_sha256'],isolated_scene=True,optical_identity=identity)
    outcomes=[]
    surface_origin=None
    for earlier in owner['events'][:-2]:
        assert earlier['status']=='CLEAR' and earlier['skill'] in ('MOVE_ABOVE','APPROACH')
        mark=owner['measurements'][earlier['frame_id']]['measurement']
        matches=[v for v in ix['frames'] if v['frame_id']==earlier['frame_id']]
        assert len(matches)==1 and matches[0]['physics_step']==earlier['physics_step']
        assert mark['episode_id']==ix['episode'] and mark['checksum']==matches[0]['checksum_sha256']
        ee=earlier['evidence']
        candidate=optically_supported(mark,ac['geometry'],ee.get('grasp_angle'),cert.model,cert.axes,
                np.array(earlier['robot']['finger_positions_m']))
        if candidate is not None and set(mark['usable_ids'])=={7,8}:
            cert.remember_stationary(candidate)
            surface_origin=dict(step=earlier['physics_step'],frame=earlier['frame_id'])
            break
    assert surface_origin is not None
    for row in owner['events'][-2:]:
        frame=row['frame_id']; robot=row['robot']; ev=row['evidence']; step=row['physics_step']
        match,=[v for v in ix['frames'] if v['frame_id']==frame]
        assert sha(I/match['file'])==match['file_sha256']
        from cloud_edge_robot_arm.vision.observations import RGBDObservation
        original=RGBDObservation.model_validate_json((I/match['file']).read_bytes())
        marker=owner['measurements'][frame]['measurement']
        assert identity.matches(original,marker,ac['geometry'],step)
        assert not identity.matches(original,marker,ac['geometry'],step+1)
        assert not identity.matches(original,dict(marker,frame_id='other'),ac['geometry'],step)
        assert original.checksum_sha256==robot['checksum_sha256']==ev['checksum_sha256']
        assert original.sim_time_s==robot['camera_encoder_sim_time_s']==robot['sim_time_s']
        q,f,dq,df=[np.array(robot[k]) for k in ['joint_positions_rad','finger_positions_m','joint_velocities_rad_s','finger_velocities_m_s']]
        optical=optically_supported(marker,ac['geometry'],ev['grasp_angle'],cert.model,cert.axes,f)
        center=_xyz(marker['object_center_world_m']);rot=np.array(marker['rotation_object_to_world']).reshape(3,3)
        tcp, wrist, _=cert.model.forward(q)
        result=cert.short_motion(q,f,dq,df,center,rot,'APPROACH',cert.model.hand_at(tcp,wrist,f),True,optical=optical)
        differences={k: [result.get(k),ev['short_motion'].get(k)] for k in set(result)|set(ev['short_motion']) if result.get(k)!=ev['short_motion'].get(k)}
        sample=state_rows(cert.motion,q[None],f[None],dq[None],df[None],optical[0][None])[0]
        assert not differences
        if step != 1264: continue
        from scripts.graduation.g1_complete_cv_support_domain import descending
        from scripts.graduation.g1_complete_cv_motion import upper_support
        here=Path(__file__).parent.parent/'round-g1-b03-q-1264-reference-qualification-20261130'
        for path,h in read(here/'plan.json')['input_sha256'].items(): assert sha(TOP/path)==h
        out=TOP/'experiments/results/g1-b03-q-1264-stop-trajectories-20261130/home-bound'
        for k,h in read(out/'seal.json')['members'].items(): assert sha(out/k)==h
        train=TOP/'experiments/results/g1-independent-approach-fit-20261130/train-91261'
        candidate_file=train/'candidate.json'
        assert sha(candidate_file)==sys.argv[2]
        candidate=read(candidate_file)
        assert candidate['training_seal']==sha(train/'seal.json')
        seal=read(train/'seal.json')
        assert seal['role']=='train' and seal['seed']==91261 and seal['entry']==sha(Path(__file__).with_name('train.py')) and seal['plan']==sha(Path(__file__).with_name('plan.json'))
        assert candidate['reader']==sha(Path(__file__).with_name('read_training.py')) and candidate['parts']==list(cert.motion.names)
        support=read(tree/'scripts/graduation/g1_complete_cv_support_profile.json')['phases']['APPROACH']
        tracking=read(tree/'scripts/graduation/g1_complete_cv_tracking_profile.json')['phases']
        descent=read(tree/'scripts/graduation/g1_complete_cv_descent_profile.json')
        normal=np.asarray(candidate['normal']); stop=np.asarray(candidate['stop'])
        assert normal.shape==stop.shape==cert.descent_support.shape and np.all(np.isfinite(normal+stop))
        for old,track,field in [(support,tracking['APPROACH'],cert.support_phases['APPROACH']),(descent,tracking['DESCENT'],cert.descent_support)]:
            field+=1.25*(np.maximum(0,normal-np.maximum(track['normal'],old['normal']))+np.maximum(0,stop-old['stop']))
        rate=np.asarray(candidate['rate']); cert.half_tick['APPROACH']=np.maximum(cert.half_tick['APPROACH'],(1.25*np.maximum(rate,rate[:,cert.opposite])+.001)/480)
        cert.descent_vrange=np.maximum(cert.descent_vrange,1.25*np.asarray(candidate['increment'])+.001)
        xyz=cert.world_axes
        for label,val in [('normal',normal),('stop',stop)]:
            cert.motion_profiles['APPROACH'][label]=np.maximum(cert.motion_profiles['APPROACH'][label],np.maximum(val[:,xyz],val[:,cert.opposite[xyz]])).tolist()
        pool=cert.domain_states['APPROACH']
        assert locate(sample,pool) is None
        cert.domain_states['APPROACH']=np.vstack([pool,np.asarray(candidate['state'])])
        new=cert.short_motion(q,f,dq,df,center,rot,'APPROACH',cert.model.hand_at(tcp,wrist,f),True,optical=optical)
        dev=cert.descent_support if new.get("directional_domain_reference") is not None and descending(sample[-3:],cert.descent_vrange) else cert.support_phases['APPROACH']
        zero=np.zeros((len(cert.motion.names),3))
        _,verts=cert.motion.envelopes(q,f,dq,df,*optical[:2],'APPROACH',dict(normal=zero,stop=zero),with_vertices=True)
        pads=np.zeros_like(dev); pads[cert.motion.load_start:]=optical[2]
        upper=np.stack([upper_support(verts[:,j],cert.axes,dev[j]+pads[j],cert.half_tick['APPROACH'][j]) for j in range(len(dev))])
        start=cert.motion.load_start
        upper[start:]=np.minimum(upper[start:],cert.stationary_surface+dev[start:]+cert.half_tick["APPROACH"][start:])
        rows=[]
        for p in sorted(out.glob('*.npz')):
            if p.stem=='anchor':continue
            with np.load(p) as z:
                pos=z['q']; v=z['dq'];rot=z['rotation'][:,2];world=(rot@v[:,12:15,None])[:,:,0]
                points,vel=cert.motion.vertex_velocities(pos[:,:7],pos[:,7:9],v[:,:7],v[:,7:9],z['centers'][:,2],rot,v[:,9:12],world)
            curve=np.concatenate([points,points[:-1]+vel[:-1]/720,points[1:]-vel[1:]/720])
            rates=np.concatenate([vel,720*np.diff(points,axis=0)-vel[:-1]-vel[1:]])
            def worst(expected,controls):
                bound=np.stack([(controls[:,j].reshape(-1,3)@cert.axes.T).max(0) for j in range(len(dev))])
                gap=expected-bound
                j,k=np.unravel_index(gap.argmin(),gap.shape)
                idx=int(np.argmax(controls[:,j]@cert.axes[k]))//controls.shape[2]
                return dict(minimum=float(gap[j,k]),part=str(cert.motion.names[j]),direction=cert.axes[k].tolist(),control_index=idx,steps=len(pos)-1)
            rows.append(dict(path=p.name,spatial_m=worst(upper,curve),rate_m_s=worst(cert.half_tick['APPROACH']*480,rates)))
        assert len(rows)==28
        return dict(expected_reference=len(pool),reference_match=locate(sample,cert.domain_states["APPROACH"]),candidate_sha256=sha(candidate_file),original=result,candidate=new,bodies=list(cert.motion.names),directions=len(cert.axes),paths=rows)
def offline_decision(result):
    import math
    def finite(value):
        return type(value) in (float,int) and math.isfinite(value)
    try:
        c=result['candidate']
        index=result['expected_reference']
        paths=result['paths']
        labels=['retained','accepted-1256','proposed-1264']
        expected={'immediate-0.npz',*(f'{name}-{i}.npz' for name in labels for i in [*range(1,9),'prefix'])}
        bodies=result['bodies']
        views=c['views']
        return (
            type(index) is int and index>=0
            and all(type(value) is int and value==index for value in
                    (result['reference_match'],c['directional_domain_reference']))
            and c['reason'] is None
            and finite(c['minimum_gap_m']) and c['minimum_gap_m']>0
            and len(set(bodies))==len(bodies)==16 and result['directions']==98
            and set(views)==set(bodies)
            and all(view in ('panel-primary','panel-start') for view in views.values())
            and len(paths)==28 and {row['path'] for row in paths}==expected
            and all(finite(row[key]['minimum']) and row[key]['minimum']>=0
                    for row in paths for key in ('spatial_m','rate_m_s'))
        )
    except (KeyError,TypeError,ValueError,AttributeError,OverflowError):
        return False

def main():
    result=compare()
    result['offline_qualified']=offline_decision(result)
    result['scope']='archived short-motion and braking-envelope development qualification'
    result['normal_entry_accepted']=False
    report=TOP/'experiments/results/g1-independent-approach-fit-20261130/validation.json'
    with report.open('x') as stream: json.dump(result,stream,indent=2,allow_nan=False)
    print('offline qualification',result['offline_qualified'])
    return 0 if result['offline_qualified'] else 1

if __name__=='__main__':
    raise SystemExit(main())
