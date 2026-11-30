from pathlib import Path
import hashlib,json
import diagnose_native_harness_stops as native
r=Path(__file__).resolve().parent;cfg=json.loads((r/'plan.json').read_bytes())
for f,h in cfg['inputs'].items():assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h
base=Path('../harness-candidate-20261118/experiments/results/phase9/p1-live-development-20261119/native')
out={};sources={}
for i in cfg['failures']+cfg['controls']:
    d=base/f'development-{i:02d}'
    def read(f):
        b=f.read_bytes();sources[str(f)]=hashlib.sha256(b).hexdigest();return json.loads(b)
    e=read(d/'component/episode.json');p=read(d/'planning/planning-stage-01.json');a=(e['actions'] or [{}])[-1]
    row=dict(terminal=e['terminal_reason'],exception=e.get('exception'),planning=p['reason'],stage=a.get('skill'),controller=(a.get('controller_result') or {}).get('error'),frames={})
    out[i]=row
    if i not in [2,9,13,15]+cfg['controls']:continue
    a=next(x for x in e['actions'] if x['skill']=='APPROACH');v=a['visual_servo']['visual_samples'];idxs=[len(v)-1,len(v)] if i in cfg['failures'] else [54,57,63,66]
    manifest=read(d/'evidence-manifest.json');case=native.FrozenCase(d,{t['path']:t for t in manifest['files']},{})
    assignment=read(d/'scene-assignment.json')
    for n in idxs:
        folder=f'component/servo-frames/step-02/sample-{n:04d}'
        o=native.read_bound_frame(case,folder,episode_id=e['episode_id'])
        if n<len(v):assert v[n]['observation_id']==o.observation_id and v[n]['checksum_sha256']==o.checksum_sha256
        di,reason=native._marker_frame(o,assignment)
        row['frames'][n]=dict(rel_step=round(o.sim_time_s*240)-a['start_step'],accepted=n<len(v),fid=o.observation_id,reason=reason,diagnostics=di)
print(json.dumps(dict(cases=out,sources=sources),indent=2,sort_keys=True))
