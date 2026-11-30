"""Recording-only invocation; original release checks remain installed."""
import json,sys,hashlib
from pathlib import Path
from reference import joint_target
repo=Path.cwd().resolve();r=Path(__file__).resolve().parent
plan=json.loads((r/'plan.json').read_bytes())
for n,h in plan['inputs'].items():assert hashlib.sha256((repo/n).read_bytes()).hexdigest()==h
tree=next(Path(n).parent for n in plan['inputs'] if '59772a83' in n and n.endswith('runtime-build.json')).resolve()
replay=r.parent/'round-g1-candidate-command-window-20261130/replay.py'
src=replay.read_text()
header=src[:src.index('plan=json.loads')].replace('tree=Path.cwd().resolve()','tree=Path(tree)').replace('repo=Path(sys.argv[1]).resolve()','repo=Path(repo)').replace('rounddir=Path(__file__).resolve().parent','rounddir=Path(r)')
exec(compile(header,str(replay),'exec'))
exec(compile(src[src.index('def fixture'):src.index('Captured=RecordingBackend')],str(replay),'exec'))
archive=json.loads(gzip.decompress((prior/vr/'final-recording.json.gz').read_bytes()))
rows=[]
with patch.object(mujoco,'mj_step',side_effect=AssertionError),patch.object(mujoco,'mj_resetData',side_effect=AssertionError),patch.object(mujoco,'Renderer',side_effect=AssertionError):
    for old in archive:
        case,mode=old['case'],old['mode']
        if mode not in ('zero','update','two'):continue
        baseline=run(case,mode);assert baseline['commands']==[tuple(x) for x in old['commands']]
        refs=[]
        retimed=joint_target(entry_v2.TrainingReference.joint_target)
        def recording_target(ref,elapsed,control_steps):
            if not refs:refs.append(ref)
            assert refs[0] is ref
            return retimed(ref,elapsed,control_steps)
        with patch.object(entry_v2.TrainingReference,'joint_target',recording_target):
            result=run(case,mode)
        trace=refs[0].trace
        states={x['physics_step']:x for x in trace.states}
        anchor=next(f['physics_step'] for f in trace.feedback if f['outcome']=='returned' and
                    np.linalg.norm(np.array(states[f['physics_step']]['tcp_position_m'])-np.array([f['target'][k] for k in 'xyz']))<=.015)
        original_rows=[states[k] for k in range(anchor,anchor+9)]
        rows.append(dict(software_anchor=anchor-trace.identity['physics_step'],software_window=original_rows,case=case,mode=mode,original_tick=baseline['tick'],source_nodes=refs[0].nodes.tolist(),source_duration=refs[0].duration_s,result=result))
print(json.dumps(rows))
