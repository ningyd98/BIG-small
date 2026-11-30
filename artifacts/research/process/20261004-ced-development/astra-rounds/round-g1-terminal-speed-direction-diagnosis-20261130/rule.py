"""One preregistered high-to-low crossing at a genuine feedback epoch."""
from diagnose import *

def candidate(states,dist,safe,start):
    vel=states[:,-3:]
    for n in range(start+16,len(dist),8):
        idx=[n-16,n-8,n];speed=np.linalg.norm(vel[idx],axis=1)
        if (dist[n]<=.015 and np.all(np.diff(dist[idx])<0) and np.all(np.diff(speed)<0)
            and speed[1]>.020 and .0025<speed[2]<=.020 and (vel[idx[1:],2]<0).all()
            and angle(vel[n-8],vel[n])<=18 and safe[n-16:n+1].all()):
            return n
    return None
def assess(states,safe,n,end):
    if n+8>end:return 'incomplete',n
    u=states[n,-3:]
    for i in range(n,n+9):
        v=states[i,-3:]
        if not safe[i]:return 'closed_or_contact',i
        if not (.0025<np.linalg.norm(v)<=.020):return 'speed',i
        if v[2]>=0:return 'upward',i
        if angle(u,v)>18:return 'direction',i
    return 'accepted',None
def run(lane):
    a=load(lane);z,d,safe,s,e=(a[k] for k in ['states','d','safe','s','e'])
    n=candidate(z,d,safe,s)
    for end in range(s,e+1,8):
        assert candidate(z[:end+1],d[:end+1],safe[:end+1],s)==(n if n is not None and n<=end else None)
    result=dict(lane=lane,step=n,prefixes=1+(e-s)//8,status='no_trigger')
    if n is not None:
        status,fail=assess(z,safe,n,e)
        result.update(status=status,first_failure_step=fail,window=[tick(a,i) for i in range(n,min(n+8,e)+1)])
    return result,z[n] if result['status']=='accepted' else None

if __name__=='__main__':
    reg=read(HERE/'rule-registration.json')
    for name,h in reg['commitments'].items():assert sha(Path(name))==h
    lanes=[run(name) for name in ['fit-a','fit-b','fit-c']]
    write(HERE/'fit-c-diagnostic.json',diagnose('fit-c'))
    ref=[(r['lane'],state) for r,state in lanes[:2] if state is not None]
    probe=lanes[2][1]
    match=None if not ref or probe is None else locate(probe,np.array([v for _,v in ref]))
    controls={}
    st=np.zeros((25,24));st[:,-1]=-.012;st[0,-1]=-.035;st[8,-1]=-.025
    distance=np.linspace(.025,.005,25);safe=np.ones(25,bool)
    controls['cross']=candidate(st,distance,safe,0)==16
    controls['complete']=assess(st,safe,16,24)==('accepted',None)
    controls['cut']=assess(st,safe,16,23)[0]=='incomplete'
    for name,vec in [('stationary',[0,0,-.0025]),('up',[0,0,.012]),('over_angle',[.006,0,-.0104])]:
        copy=st.copy();copy[17,-3:]=vec;controls[name]=assess(copy,safe,16,24)[0]!='accepted'
    safe[17]=False;controls['contact']=assess(st,safe,16,24)[0]=='closed_or_contact'
    bad=st[16].copy();bad[0]+=.101;controls['24_component']=locate(bad,st[16:17]) is None
    assert all(controls.values())
    write(HERE/'receipt.json',dict(registration_sha256=sha(HERE/'rule-registration.json'),lanes=[v for v,_ in lanes],reference_pool=len(ref),cross_comparable=bool(ref and probe is not None),matched=None if match is None else ref[match][0],controls=controls))
