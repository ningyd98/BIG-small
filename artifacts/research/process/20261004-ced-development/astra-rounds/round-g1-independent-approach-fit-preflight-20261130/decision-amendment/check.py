"""Run the actual __main__ block in subprocesses, substituting only its upstream readback."""
import runpy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

here=Path(__file__).resolve().parent
parent=here.parent
if len(sys.argv)>1:
    mode=sys.argv[1]
    original=json.loads((parent.parent/'round-g1-b03-q-1264-reference-qualification-20261130/qualification-stationary.json').read_bytes())
    row={key:original[key] for key in ('candidate','paths','bodies','directions')}
    row.update(expected_reference=366,reference_match=366)
    if mode=='reason':row['candidate']['reason']='short_motion_outside_calibrated_views'
    if mode=='missing_reason':del row['candidate']['reason']
    if mode=='missing_views':del row['candidate']['views']
    if mode=='reference':row['candidate']['directional_domain_reference']=365
    if mode=='both_wrong':row['candidate']['directional_domain_reference']=row['reference_match']=365
    if mode=='missing_ref':del row['expected_reference']
    if mode=='gap':row['candidate']['minimum_gap_m']=-.001
    if mode=='rate':row['paths'][0]['rate_m_s']['minimum']=-.001
    if mode=='spatial':row['paths'][0]['spatial_m']['minimum']=-.001
    if mode=='missing_path':row['paths'].pop()
    if mode=='missing_margin':del row['paths'][0]['rate_m_s']
    if mode=='missing_view':row['candidate']['views']['hand']=None
    top=Path(sys.argv[2])
    out=top/'experiments/results/g1-independent-approach-fit-20261130'
    out.mkdir(parents=True)
    entry=parent/'validate.py'
    def substitute(frame,event,arg):
        if event=='call' and frame.f_code.co_name=='main' and Path(frame.f_code.co_filename)==entry:
            frame.f_globals['compare']=lambda:row
            sys.settrace(None)
        return None
    sys.argv=[str(entry),str(top),'fixture']
    sys.settrace(substitute)
    runpy.run_path(str(entry),run_name='__main__')
else:
    results={}
    for mode in ['positive','reason','missing_reason','missing_views','reference','both_wrong','missing_ref','gap','rate','spatial','missing_path','missing_margin','missing_view']:
        with tempfile.TemporaryDirectory() as temp:
            proc=subprocess.run([sys.executable,'-B',str(Path(__file__)),mode,temp],capture_output=True,text=True)
            result=json.loads(next(Path(temp).rglob('validation.json')).read_bytes())
            assert result['offline_qualified'] is (mode=='positive') and result['normal_entry_accepted'] is False
            assert proc.returncode==(0 if mode=='positive' else 1),(mode,proc.stderr)
            results[mode]=dict(offline_qualified=result['offline_qualified'],returncode=proc.returncode)
    print(json.dumps(results,indent=2))
