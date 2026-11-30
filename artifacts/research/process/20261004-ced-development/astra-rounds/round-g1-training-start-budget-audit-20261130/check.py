"""Instrument only the cold probe, retaining the original startup and V2 implementations."""
import hashlib,json,subprocess,sys
from pathlib import Path
r=Path(__file__).resolve().parent
p=json.loads((r/'plan.json').read_bytes())
for name,h in p['inputs'].items():assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==h
verify=next(Path(k) for k in p['inputs'] if k.endswith('verify.py'))
tree=next(Path(k).resolve().parent for k in p['inputs'] if k.endswith('runtime-build.json'))
receipt=next(Path(k).stem for k in p['inputs'] if '/derivations/' in k)
code=verify.read_text()
needle='        try:resources.require_execution_release(recipe)'
extra='''
        import entry_v2
        assert resources.backend._model is None and resources.backend._data is None
        try:
            entry_v2.run_registered_approach(resources.backend,role="train",case=slot,
                episode_id=None,session=None,trace=None,read_exposure=None)
        except ValueError as exc:
            assert str(exc)=="training owner not registered for physical dispatch"
            v2_refusal=str(exc)
        else:raise AssertionError("native V2 dispatch allowed")
        assert resources.backend._model is None and resources.backend._data is None
'''
assert code.count(needle)==1
code=code.replace(needle,extra+needle).replace("scope='PREPARE_ONLY',asset=", "scope='PREPARE_ONLY',v2_refusal=v2_refusal,asset=")
run=subprocess.run([sys.executable,'-I','-S','-B','-c',code,receipt],cwd=tree,capture_output=True,check=True)
report=json.loads(run.stdout)
ledger=next(Path(k) for k in p['inputs'] if k.endswith('primary.json'))
response=json.loads(ledger.read_bytes())
report['offline']={k:sum(v['match']) for k,v in response['pairs'].items()}
assert report['offline']=={'zero':9,'update':9}
Path(sys.argv[1]).write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
