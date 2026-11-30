"""Time parameterization of the current training reference (ticks are relative to APPROACH)."""
import numpy as np
from scipy.interpolate import CubicSpline

def phase(tick, duration_ticks):
    if duration_ticks<=40:raise ValueError("no registered post-correction interval")
    t=np.clip(np.asarray(tick,dtype=float),0,duration_ticks)
    u=np.maximum(t-40,0)/(duration_ticks-40)
    return t+(duration_ticks-40)*u*u*(1-u)/4

def path(nodes):
    return CubicSpline(np.arange(len(nodes))*5.,nodes,bc_type=((1,np.zeros(7)),(1,np.zeros(7))))

def joint_target(original):
    def target(ref, elapsed, control_steps):
        nominal=original(ref,elapsed,control_steps)
        if elapsed<=40:return nominal
        if not hasattr(ref,'_offline_curve') or ref._offline_nodes is not ref.nodes:
            ref._offline_nodes=ref.nodes
            ref._offline_curve=path(ref.nodes)
        return ref._offline_curve(phase(elapsed,(len(ref.nodes)-1)*5))
    return target
