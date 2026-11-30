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
PUBLIC=Path(__file__).parent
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
        pool=cert.domain_states['APPROACH']; distance=abs(pool-sample)/TOLERANCE
        compatible=np.flatnonzero((distance<=1).all(1))
        norms=np.linalg.norm(pool[:,-3:],axis=1); velocity=sample[-3:];rate=np.linalg.norm(velocity)
        angles=np.degrees(np.arccos(np.clip((pool[:,-3:]@velocity)/np.maximum(norms*rate,1e-30),-1,1)))
        slow=rate<=.0025
        direction=norms<=.0025 if slow else (norms>.0025)&(angles<=18)
        passed=compatible[direction[compatible]]
        orig=locate(sample,pool)
        assert orig==result['directional_domain_reference']==(int(passed[0]) if len(passed) else None)
        near=int(np.argmin(distance.max(1))); worst=int(distance[near].argmax())
        labels=[*(f'q{i}' for i in range(7)),*(f'dq{i}' for i in range(7)),*(f'f{i}' for i in range(2)),*(f'df{i}' for i in range(2)),*('relative_tcp_'+i for i in 'xyz'),*('tcp_velocity_'+i for i in 'xyz')]
        out=dict(stationary_surface_origin=surface_origin,exact_motion_match=not differences,component_differences=differences,step=step,phase=row['phase'],status=row['status'],frame=frame,ref=orig,pool=len(pool),within_component_tolerances=len(compatible),
                 accepted_direction=len(passed),slow_mode=bool(slow),tcp_speed_m_s=float(rate),best_compatible_angle_deg=float(angles[compatible].min()) if len(compatible) else None,
                 closest_component_reference=near,closest_max_ratio=float(distance[near,worst]),closest_limiting_component=labels[worst],
                 minimum_gap_m=result['minimum_gap_m'],limiting_pair=result['limiting_pair'],signed_support=result['signed_support'],
                 measured_hand_gap=ev['measured_hand_gap'],unknown_depth_pixels=ev['depth']['unknown_pixels'],missing_static_pixels=ev['depth']['lost_or_farther_static'],
                 elapsed_capture_to_gate_ms=row['capture_through_gate_ms'])
        outcomes.append(out)
    assert cert.robot_raster is None
    cert.close()
    return outcomes

print(json.dumps(compare(),indent=2))
