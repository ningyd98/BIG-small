set pagination off
set confirm off
set print thread-events off
set debuginfod enabled off
handle SIGUSR1 stop nopass
run
python
import json,os
from pathlib import Path
out=Path('experiments/results/g1-t01-render-pass-depth-20261129')
bar=int((out/'geom-id').read_text())
base=int(gdb.parse_and_eval('(void*)mjr_render'))-0x3d5010
trace=[]
enabled=False
class Event(gdb.Breakpoint):
    def __init__(self,offset,kind):
        super().__init__('*'+hex(base+offset),internal=True)
        self.kind=kind
        if kind=='bar':
            self.condition=f'*(int*)($rdi+12)=={bar} && *(int*)($rdi+8)==5'
    def stop(self):
        global enabled
        if self.kind=='render':
            trace.append(dict(enable=0,set=0,disable=0,bar=[]))
        elif self.kind=='bar':
            trace[-1]['bar'].append(dict(mode=int(gdb.parse_and_eval('$esi')),in_offset_region=enabled))
        else:
            trace[-1][self.kind]+=1
            if self.kind!='set':
                enabled=self.kind=='enable'
        return False
events=[Event(a,k) for a,k in [(0x3d5010,'render'),(0x3d70c2,'enable'),(0x3d70ef,'set'),(0x3d71a7,'disable'),(0x3d3b40,'bar')]]
end
continue
python
assert len(trace)==18 and all(row['bar'] for row in trace), trace
(out/'draw-trace.json').write_text(json.dumps(trace,indent=2)+'\n')
end
