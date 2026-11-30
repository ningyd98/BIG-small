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
        here=Path(__file__).parent
        for path,h in read(here/'plan.json')['input_sha256'].items(): assert sha(TOP/path)==h
        out=TOP/'experiments/results/g1-b03-q-1264-stop-trajectories-20261130/home-bound'
        for k,h in read(out/'seal.json')['members'].items(): assert sha(out/k)==h
        fit=[]
        profile=tree/'scripts/graduation/g1_complete_cv_tracking_profile.json'
        for lane in ['fit-a','fit-b','fit-c']:
            p=TOP/'experiments/results/g1-skill-handoff-20261125/physical-capture-01'/lane/'normal.npz'
            digest=sha(p)
            assert digest in profile.read_text()
            with np.load(p) as z:
                a=z['stage']=='APPROACH'; pos=z['q'][a]; v=z['qvel'][a]
                states=state_rows(cert.motion,pos[:,:7],pos[:,7:9],v[:,:7],v[:,7:9],z['centers'][a,10])
                indices=np.flatnonzero((abs(states-sample)<=TOLERANCE).all(1))
                vec=states[indices,-3:]; n=np.linalg.norm(vec,axis=1); moving=n>.0025
                angles=np.degrees(np.arccos(np.clip((vec[moving]@sample[-3:])/(n[moving]*np.linalg.norm(sample[-3:])), -1,1)))
                fit.append(dict(lane=lane,sha256=digest,total=len(pos),component_matches=len(indices),best_angle_deg=float(angles.min()) if angles.size else None,reference=locate(sample,states)))
        pool=cert.domain_states['APPROACH']
        assert locate(sample,pool) is None
        cert.domain_states['APPROACH']=np.vstack([pool,sample])
        new=cert.short_motion(q,f,dq,df,center,rot,'APPROACH',cert.model.hand_at(tcp,wrist,f),True,optical=optical)
        dev=cert.descent_support if descending(sample[-3:],cert.descent_vrange) else cert.support_phases['APPROACH']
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
        return dict(fit=fit,original=result,candidate=new,bodies=list(cert.motion.names),directions=len(cert.axes),paths=rows)
print(json.dumps(compare(),indent=2))
