"""Read previously sealed optical estimates on original training RGB-D exposures."""
from collections import Counter
import gzip,hashlib,json
from pathlib import Path
from xml.etree import ElementTree as ET
import numpy as np
from cloud_edge_robot_arm.vision.observations import RGBDObservation

def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
here=Path(__file__).resolve().parent
plan=read(here/'plan.json')
for n,h in plan['inputs'].items():assert sha(Path(n))==h
asset=next(Path(n) for n in plan['inputs'] if n.endswith('.xml'))
geom=ET.parse(asset).find(".//body[@name='object']/geom[@name='object_geom']")
assert geom.get('type')=='box' and geom.get('pos','0 0 0')=='0 0 0'
half=float(geom.get('size').split()[2])
base=Path('experiments/results/g1-continuous-payload-observation-20261125')
reg=next(Path(n) for n in plan['inputs'] if n.endswith('continuous-diagnostic-registration.json'))
def summary(rows):
    err=[r['top_mm'] for r in rows if 'top_mm' in r]
    return dict(exposures=len(rows),pose_valid=len(err),abstained=len(rows)-len(err),top_p90_mm=float(np.percentile(err,90)) if err else None,within_10mm=sum(x<=10 for x in err),reasons=dict(Counter(r['abstention'] for r in rows if 'abstention' in r)))
strict_file=here/'strict-1.json'
assert sha(strict_file)==read(here/'strict-seal.json')['prediction_sha256']
strict=read(strict_file)
jobs={}
for case in plan['cases']:
    assert case in {item['id'] for item in read(reg)['fit']}
    d=base/'physical-03'/case; pp=base/(case+'-prediction-02.json');pred=read(pp); rec=read(d/'sensor-receipt.json');idx=read(d/'rgbd-index.json')
    truth=read(d/'offline-physics.json')['frame_labels']
    score=read(base/(case+'-score-02.json'))
    assert score['raw_physics_sha256']==sha(d/'offline-physics.json') and score['source_prediction_sha256']==sha(pp)
    assert pred['physics_labels_read'] is False and pred['id']==rec['id']==case and rec['role']=='fit'
    assert rec['registration_sha256']==sha(reg) and rec['asset_sha256']==sha(asset)
    assert [x['skill'] for x in rec['actions']][-3:]==plan['stages'] and all(x['success'] for x in rec['actions']) and len(rec['actions'])==8
    assert rec['index_sha256']==sha(d/'rgbd-index.json')
    for n,h in pred['source_sha256'].items():assert sha(d/n)==h
    reset=read(d/'native-resets.json')
    end,=[r for r in reset if r['kind']=='RESET' and r['phase']=='END']
    assert end['episode_id']==idx['episode_id']==rec['episode_id'] and end['parameters']['requested']['scenario_id']==idx['scene_id']
    cam=rec['baseline_camera'];seen=set();rows=[]
    for x,y,t in zip(idx['rows'],pred['records'],truth,strict=True):
        enc=x['robot'];fid=enc['frame_id'];stage=x['skill'];phase=x['phase']
        assert fid==t['frame_id']==y['frame_id'] and fid not in seen
        seen.add(fid)
        assert (stage,phase,enc['physics_step'])==(y['skill'],y['phase'],y['step']) and t['physics_step']==y['step']
        assert x['file_sha256']==pred['source_sha256'][x['file']]
        if stage not in plan['stages']:continue
        im=RGBDObservation.model_validate_json(gzip.decompress((d/x['file']).read_bytes()))
        assert im.frame_id==fid and im.scene_id==idx['scene_id'] and im.episode_id==end['episode_id']
        assert im.checksum_sha256==enc['checksum_sha256']==y['checksum_sha256']==t['checksum_sha256']
        assert im.sim_time_s==enc['sim_time_s']==enc['camera_encoder_sim_time_s']
        assert (im.width,im.height,im.source,im.calibration_version)==(cam['width'],cam['height'],cam['source'],cam['calibration_version'])
        assert list(im.intrinsics)==cam['intrinsics'] and list(im.camera_to_world)==cam['camera_to_world']
        opt=strict[case][len(rows)]
        assert (opt['frame_id'],opt['checksum_sha256'],opt['step'],opt['stage'],opt['phase'])==(fid,im.checksum_sha256,y['step'],stage,phase)
        pose=opt['pose'];r=dict(stage=stage,phase=phase,step=y['step'],frame_id=fid,relation=y['result']['relation'])
        if pose is None:r['abstention']='no_independently_qualified_current_pose'
        else:
            assert pose['frame_id']==fid and pose['checksum_sha256']==im.checksum_sha256 and set(pose['ids']) and set(pose['ids'])<={7,8}
            assert pose['dense_plane_samples']>0 and pose['plane_inliers']>0
            center=np.array(pose['center_m']);R=np.array(pose['rotation']);T=np.array(t['rotation'])
            delta=center-np.array(t['center_m'])
            assert pose['method'] in ['both','id8_opposite_edges','id8_opposite_ink']
            r.update(method=pose['method'],top_mm=float(1000*np.linalg.norm(delta+half*(R[:,2]-T[:,2]))),center_mm=float(1000*np.linalg.norm(delta)))
        rows.append(r)
    jobs[case]=dict(all_indexed_rgbd=len(seen),camera=cam,asset_sha256=sha(asset),episode=idx['episode_id'],stages={k:summary([r for r in rows if r['stage']==k]) for k in plan['stages']},phases={k:summary([r for r in rows if r['stage']+'/'+r['phase']==k]) for k in sorted({r['stage']+'/'+r['phase'] for r in rows})},rows=rows)
print(json.dumps(jobs,indent=2,allow_nan=False))
