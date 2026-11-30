"""Instrument the frozen independent reader to retain phase-matched membership for nine adjacent rows."""
import sys
from pathlib import Path
r=Path(__file__).resolve().parent
source=(r/'read.py').read_text()
def insert(needle,addition):
    global source
    assert source.count(needle)==1
    source=source.replace(needle,addition+needle)
insert('for row in receipt', '''cont={}
''')
insert('    for k in range(1,6):','''    membership=np.zeros((len(candidates),len(ph)),bool)
''')
source=source.replace('        for c in candidates:', '        for ci,c in enumerate(candidates):')
insert('            if local.any():','''            membership[ci,mask]=local
''')
insert('def jsonrow(c):','''    for ci in range(0,len(candidates),9):
        group=candidates[ci]; key=group['case']+'/'+group['mode']
        w=len(ph)-8
        common=np.logical_and.reduce([membership[ci+j,j:j+w] for j in range(9)])
        record=cont.setdefault(key,dict(windows=0,courses=0,poses=set()))
        record['windows']+=int(common.sum())
        if common.any():
            record['courses']+=1
            record['poses'].add(pk)
''')
i=source.index('def jsonrow(c):')
source=source[:i]+'''for record in cont.values(): record['poses']=len(record['poses'])
write(out/(purpose+'-continuity.json'),cont)
'''
exec(compile(source,str(r/'read.py'),'exec'))
