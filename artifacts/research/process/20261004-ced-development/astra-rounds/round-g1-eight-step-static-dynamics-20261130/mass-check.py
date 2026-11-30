"""Cross-check the static mass matrix API, without advancing an episode."""
from pathlib import Path
import json
import mujoco as mj
import numpy as np
r=Path(__file__).resolve().parent
inputs=json.loads((r/'plan.json').read_bytes())['inputs']
m=mj.MjModel.from_xml_path(next(k for k in inputs if k.endswith('.xml')))
a=mj.MjData(m);b=mj.MjData(m)
M=np.zeros((m.nv,m.nv));N=M.copy()
for sign in [-1,0,1]:
    q=sign*np.arange(7)/10
    a.qpos[:7]=q;b.qpos[:7]=q
    mj.mj_kinematics(m,a);mj.mj_comPos(m,a);mj.mj_makeM(m,a);mj.mj_fullM(m,M,a.qM)
    mj.mj_fwdPosition(m,b);mj.mj_fullM(m,N,b.qM)
    assert np.array_equal(M,N) and np.all(np.linalg.eigvalsh(M)>0)
print('Three static fixtures: positive definite, dense matrices exactly equal.')
