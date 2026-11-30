"""Supervised geometric reference; deliberately separate from action dispatch."""
import numpy as np
class EntryReference:
    def __init__(self,start,low):
        self.start=np.array(start,float)
        self.low=np.array(low,float)
        self.length=float(np.linalg.norm(self.low-self.start))
        if not np.isfinite(self.length) or self.length<=.015:raise ValueError('invalid training path')
        self.direction=(self.low-self.start)/self.length
    def point(self,tick,preview=False):
        if tick<0:raise ValueError('negative clock')
        travel=min(self.length,.015*tick/240+(.0075 if preview else 0))
        return self.start+travel*self.direction
