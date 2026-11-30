"""Execute the sealed rollout statements with future joint records poisoned."""
import ast
import json
from pathlib import Path
import numpy as np
r = Path(__file__).resolve().parent
tree = ast.parse((r/'model.py').read_text())
fn = next(n for n in tree.body if getattr(n, 'name', '') == 'evaluate')
loop = next(n for n in ast.walk(fn) if isinstance(n, ast.For) and getattr(n.target, 'id', '') == 'method')
keep = []
for stmt in loop.body:
    if isinstance(stmt, ast.Assign) and getattr(stmt.targets[0], 'id', '') == 'f':
        break
    keep.append(stmt)
program = compile(ast.Module(keep, []), '<sealed-rollout>', 'exec')
out = json.loads((r/'validation-primary.json').read_text())
path = Path(out['first_disagreement']['pd/all/motion']['course'])
step = out['first_disagreement']['pd/all/motion']['step']
with np.load(path.with_name('series.npz')) as src:
    i = list(src['step']).index(step)
    input_arrays = [src[key][i:i+9].copy() for key in ('q','qvel','command_q')]
coeff = np.array(json.loads((r/'coefficients.json').read_text())['raw_coefficients'])
def run(arrays):
    q,v,u = arrays
    env = dict(q=q, v=v, u=u, starts=np.array([0]), np=np, coeff=coeff, dt=1/240, method='pd')
    exec(program,env)
    return np.concatenate((env['qp'],env['vp']),axis=-1)
expected = run(input_arrays)
for a in input_arrays:
    a[1:] = np.nan
assert np.array_equal(expected,run(input_arrays))
input_arrays[2][0,0] += .01
assert not np.array_equal(expected,run(input_arrays))
for k, matrices in out['matrices'].items():
    assert all(sum(v)==out['support'][k.split('/')[1]] for v in matrices.values())
print(json.dumps(dict(future_poison_identical=True, origin_command_perturbation_detected=True, all_denominators_match=True, step=step)))
