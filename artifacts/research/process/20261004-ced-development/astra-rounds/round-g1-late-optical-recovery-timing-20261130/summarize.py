import json
from collections import Counter
from itertools import groupby
from pathlib import Path
d=Path(__file__).resolve().parent
def reject(r):
    if r['certificate']:return 'qualified'
    line=r.get('opposite_return_line')
    if line==187:
        return 'ink_samples_below_6' if r['ink_samples']<6 else 'ink_span_below_23mm'
    if line==193:
        return '+'.join(k for k,failed in [('residual',r['residual_mm']>1.9),('slope',abs(r['slope'])>.075),('offset',abs(r['offset_mm'])>16)] if failed)
    return 'opposite_line_'+str(line) if line else 'measured_pose_line_'+str(r.get('measured_pose_line'))
def span(rows):
    a,b=rows[0],rows[-1]
    return dict(start=a['step'],end=b['step'],ticks=b['step']-a['step'],elapsed_s=b['sim_time_s']-a['sim_time_s'],exposures=len(rows),distinct_steps=len({r['step'] for r in rows}),methods=dict(Counter(r['certificate'] for r in rows if r['certificate'])),reasons=dict(Counter(reject(r) for r in rows)))
def point(r):
    return {k:r.get(k) for k in ['step','phase','stage','certificate','proposal_method','observed_ids','usable_ids','edge_counts','ink_samples','ink_span_mm','residual_mm','slope','offset_mm','sides']}
out={}
for name,rows in json.loads((d/'cold-1.json').read_bytes()).items():
    assert all(abs((r['sim_time_s']-rows[0]['sim_time_s'])-(r['step']-rows[0]['step'])/240)<1e-8 for r in rows)
    p=max(i for i,r in enumerate(rows) if r['stage']=='PLACE' and r['certificate'])
    t=next(i for i,r in enumerate(rows) if r['stage']=='RETREAT' and r['certificate'])
    bad=rows[p+1:t];assert all(not r['certificate'] for r in bad)
    group=lambda seq:[dict(valid=k,**span(list(v))) for k,v in groupby(seq,key=lambda r:bool(r['certificate']))]
    out[name]=dict(last_place=point(rows[p]),first_refused=point(bad[0]),last_refused=point(bad[-1]),first_recovered=point(rows[t]),between_valid_ticks=rows[t]['step']-rows[p]['step'],between_valid_s=rows[t]['sim_time_s']-rows[p]['sim_time_s'],gap=span(bad),retreat_runs=group([r for r in rows if r['stage']=='RETREAT']),all_runs=group(rows),stage_reasons={k:dict(Counter(reject(r) for r in rows if r['stage']==k)) for k in ['PLACE','RELEASE','RETREAT']},gap_edge_count_pairs=dict(Counter(str(r.get('edge_counts')) for r in bad)),gap_usable_ids=dict(Counter(str(r['usable_ids']) for r in bad)))
print(json.dumps(out,indent=2))
