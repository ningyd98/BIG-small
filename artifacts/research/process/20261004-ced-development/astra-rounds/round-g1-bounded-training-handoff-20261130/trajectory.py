"""Development-only nominal joint reference, with no backend or actuator dispatch."""
import math
import mujoco as mj
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial.transform import Rotation,Slerp
from cloud_edge_robot_arm.simulation.mujoco.motion_controller import _rotation_error
from cloud_edge_robot_arm.simulation.mujoco.skill_robot import _DOWNWARD

DT=5/240
RAMP=.75
def nominal(model,initial,goal):
    data=mj.MjData(model);site=model.site('tcp').id
    def forward(q):
        data.qpos[:7]=q;mj.mj_fwdPosition(model,data)
        return data.site_xpos[site].copy(),data.site_xmat[site].reshape(3,3).copy()
    start,rotation=forward(initial)
    span=np.linalg.norm(goal-start)
    if span<.015*RAMP:raise ValueError('path too short for registered ramps')
    count=math.ceil((span/.015+RAMP)/DT)
    duration=count*DT;cruise=span/(duration-RAMP)
    if duration+3/30>10:raise ValueError('outside original timeout')
    orient=Slerp([0,1],Rotation.concatenate([Rotation.from_matrix(rotation),Rotation.from_quat(np.roll(_DOWNWARD,-1))]))
    def distance(time):
        t=np.clip(time,0,duration)
        if t>duration-RAMP:return span-distance(duration-t)
        if t<RAMP:return .5*cruise*(t-RAMP/math.pi*math.sin(math.pi*t/RAMP))
        return cruise*(t-RAMP/2)
    def target(t):
        frac=np.clip(distance(t)/span,0,1)
        return start+(goal-start)*frac,orient(frac)
    lo=model.jnt_range[:7,0]+.001;hi=model.jnt_range[:7,1]-.001
    q=initial.copy();nodes=[q.copy()]
    jp=np.zeros((3,model.nv));jr=jp.copy()
    for i in range(1,count+1):
        pos,ori=target(i*DT);quat=np.roll(ori.as_quat(),1)
        for _ in range(50):
            xyz,rot=forward(q)
            error=np.r_[pos-xyz,.12*_rotation_error(quat,rot.ravel())]
            if np.linalg.norm(error)<1e-10:break
            mj.mj_jacSite(model,data,jp,jr,site)
            jac=np.vstack([jp[:,:7],.12*jr[:,:7]])
            q=np.clip(q+jac.T@np.linalg.solve(jac@jac.T+1e-10*np.eye(6),error),lo,hi)
        else:raise ValueError('nominal IK residual')
        nodes.append(q.copy())
    nodes=np.array(nodes)
    traj=CubicSpline(np.arange(count+1)*DT,nodes,bc_type=((1,np.zeros(7)),(1,np.zeros(7))))
    return traj,nodes,target,duration

def bounds(spline):
    """Exact extrema of the stored polynomial on each closed control interval."""
    result=[]
    for axis in range(7):
        vals=[[],[],[]]
        for k,dt in enumerate(np.diff(spline.x)):
            coeff=spline.c[:,k,axis]
            for order in range(3):
                p=np.polyder(coeff,order)
                roots=np.roots(np.polyder(p))
                x=[0,dt,*[r.real for r in roots if abs(r.imag)<1e-12 and 0<r.real<dt]]
                vals[order].extend(np.polyval(p,x))
        result.append([[float(min(v)),float(max(v))] for v in vals])
    return np.array(result)
