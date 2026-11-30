"""Propagate the frozen design envelope to the original motion and simultaneous 24-D gates."""
import json
from pathlib import Path
import numpy as np
r=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
a=read(r/'design.json');b=read(r/'validation.json');caps=np.array(a['caps'])
prior=read(r.parent/'round-g1-training-command-response-transfer-20261130/read-1/result.json')
rows=[];pairs=[]
for job in prior['candidate']:
    for i,x in enumerate(job['rows']):
        j=next(v for v in a['candidates'] if (v['case'],v['mode'],v['tick'])==(job['case'],job['mode'],x['t']))
        err=caps[x['phase']-1,-1];speed=x['pred_speed_mm_s']/1000
        assert err>=speed and j['max_local_observed'][-1]>speed
        rows.append(dict(case=job['case'],mode=job['mode'],offset=i,lower_margin_mm_s=-2.5,
            upper_margin_mm_s=20-1000*(err+speed),down_margin_mm_s=-1000*(x['command_velocity_m_s'][-1]+err),
            direction='unbounded: error ball contains zero',angle_worst_margin_deg=18-180))
for old in prior['pairs']:
    idx=old['offset'];mode=old['mode']
    x,y=[next(j for j in prior['candidate'] if j['case']==c and j['mode']==mode)['rows'][idx] for c in ('fit-a','fit-b')]
    ex,ey=[caps[q['phase']-1] for q in (x,y)]
    def margin(k,tol,sl):
        return float(np.min(tol-abs(np.array(x[k])-y[k])-ex[sl]-ey[sl]))
    # Historical object centres cancel only under the same old fixed-centre assumption.
    with np.load(r.parent/'round-g1-candidate-command-window-20261130/rows.npz') as z:
        # Recover historical origin from the clamped row with candidate-tree FK.
        import mujoco as mj
        tree=Path('experiments/results/g1-training-single-runtime-20261130/builds/511b159c390e5592383ee56575ae6c8e8841934f6c488c6654464275046d215b/runtime-source')
        xml=read(tree/'training/issuance/batches/train-supervised-fit/fit-a/allocation.json')['geometry']['asset_path']
        m=mj.MjModel.from_xml_path(str(tree/xml));d=mj.MjData(m);relative=[]
        for c,q in [('fit-a',x),('fit-b',y)]:
            s=z[f'{c}__{mode}__clamped_spline'][idx];d.qpos[:7]=s[:7];mj.mj_kinematics(m,d)
            origin=d.site('tcp').xpos-s[18:21]
            relative.append(np.array(q['tcp'])-origin)
    pairs.append(dict(mode=mode,offset=idx,q_margin=margin('command_q',.1,slice(0,7)),
        dq_margin=margin('command_dq',.1,slice(7,14)),tcp_relative_conditional=float(np.min(.025-abs(relative[0]-relative[1])-ex[14:17]-ey[14:17])),
        tcp_velocity_margin=margin('command_velocity_m_s',.035,-1),angle_worst_margin_deg=-162.,finger_margins=None))
(r/'candidate-margins.json').write_text(json.dumps(dict(points=rows,pairs=pairs),indent=2)+'\n')
