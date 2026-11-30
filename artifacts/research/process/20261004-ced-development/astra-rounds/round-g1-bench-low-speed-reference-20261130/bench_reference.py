"""Position-only sample callback for the registered independent training bench."""
from dataclasses import replace
import math

class TerminalReference:
    def __init__(self, low_pose, observe):
        self.low=low_pose
        self.observe=observe
        self.first=None
        self.last=None
        self.last_target=low_pose

    def __call__(self, previous):
        step,xyz,opened,precontact=self.observe()
        if self.last is not None and step!=self.last+8:
            raise ValueError('native feedback grid changed')
        if previous.position!=self.last_target or not opened or not precontact:
            raise ValueError('target or training precontact state changed')
        if not all(math.isfinite(p) for p in xyz):
            raise ValueError('nonfinite observed TCP')
        self.last=step
        target=self.low
        distance=math.dist(xyz,(self.low.x,self.low.y,self.low.z))
        if self.first is None and distance<=.015 and xyz[2]-self.low.z>.0075:
            self.first=(step,xyz[2]-.0075)
        if self.first is not None:
            first,z=self.first
            target=replace_pose(self.low,max(self.low.z,z-.010*(step-first)/240))
        self.last_target=target
        return replace(previous,position=target)

def replace_pose(p,z):
    return p.model_copy(update={'z':z})
