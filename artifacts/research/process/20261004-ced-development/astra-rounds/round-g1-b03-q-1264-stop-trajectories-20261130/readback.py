"""Read frozen stop branches with independent box feature distances and Hermite bounds."""
from pathlib import Path
from itertools import product
import json,hashlib
import numpy as np
import mujoco as mj

HERE=Path(__file__).resolve().parent
ROOT=Path.cwd()
OUT=ROOT/'experiments/results/g1-b03-q-1264-stop-trajectories-20261130/home-bound'
SIGNS=np.asarray(list(product((-1,1),repeat=3)))
EDGES=np.asarray([(i,j) for i in range(8) for j in range(i) if np.sum(SIGNS[i]!=SIGNS[j])==1])
def read(p): return json.loads(p.read_bytes())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def dot(a,b): return np.sum(a*b,axis=-1)

def sat(c,r,h,i,j):
    a,b=r[:,i].transpose(0,2,1),r[:,j].transpose(0,2,1)
    cross=np.cross(a[:,:,None],b[:,None]).reshape(len(a),9,3)
    dirs=np.concatenate([a,b,cross],axis=1)
    norm=np.linalg.norm(dirs,axis=-1)
    dirs=dirs/np.maximum(norm,1e-30)[:,:,None]
    d=dot(dirs,(c[:,j]-c[:,i])[:,None])
    gap=abs(d)-abs(dirs@r[:,i])@h[i]-abs(dirs@r[:,j])@h[j]
    gap[norm<1e-10]=-np.inf
    k=np.argmax(gap,axis=1);n=np.arange(len(a))
    return gap[n,k],dirs[n,k]*np.sign(d[n,k])[:,None]

def exact(vertices,c,r,h,i,j):
    def point_to_box(v,k):
        closest=np.maximum(abs((v-c[:,None,k])@r[:,k])-h[k],0)
        return np.linalg.norm(closest,axis=-1).min(1)
    v,w=vertices[:,i],vertices[:,j]
    min_dist=np.minimum(point_to_box(v,j),point_to_box(w,i))
    a=v[:,EDGES[:,0],None];b=w[:,None,EDGES[:,0]]
    u=v[:,EDGES[:,1],None]-a;vdir=w[:,None,EDGES[:,1]]-b
    z=a-b; uu=dot(u,u);vv=dot(vdir,vdir);uv=dot(u,vdir);uz=dot(u,z);vz=dot(vdir,z)
    det=uu*vv-uv*uv; ok=det>1e-19
    s=(uv*vz-vv*uz)/np.where(ok,det,1); t=(uu*vz-uv*uz)/np.where(ok,det,1)
    good=ok&(s>=0)&(s<=1)&(t>=0)&(t<=1)
    line=np.linalg.norm(z+s[:,:,:,None]*u-t[:,:,:,None]*vdir,axis=-1)
    return np.minimum(min_dist,np.where(good,line,np.inf).min((1,2)))

def verify():
    plan=read(HERE/'plan.json')
    for n,h in plan['input_sha256'].items(): assert sha(ROOT/n)==h
    seal=read(OUT/'seal.json')
    assert all(sha(OUT/n)==h for n,h in (seal['members']|seal['other_sha256']).items())
    assert seal['steps']==7288 and seal['branches']==25 and len(seal['members'])==28
    assert read(OUT/'accounting.json')=={'integration_steps':7288,'renderer_created':False}
    geo=read(OUT/'geometry.json');names=geo['names'];pairs=geo['pairs'];h=np.array(geo['half'])
    prior=ROOT/'experiments/results/g1-b03-q-normal-prefix-second-20261130'
    alloc=read(prior/'batch/b03-q/allocation.json')
    g=alloc['runtime_build_sha256']
    asset=ROOT/'experiments/results/g1-b03-q-normal-prefix-20261130/builds'/g/'runtime-source'/alloc['case']['asset_path']
    assert sha(asset)==alloc['asset_sha256']
    model=mj.MjModel.from_xml_path(str(asset));scratch=mj.MjData(model)
    ids=np.array([model.geom(n).id for n in names]);assert np.array_equal(ids,geo['geom_ids'])
    assert np.all(model.geom_type[ids]==mj.mjtGeom.mjGEOM_BOX)
    assert pairs[8]==[names.index('right_finger_geom'),names.index('object_geom')]
    witness=read(OUT/'prefix.json'); archived=read(prior/'owner-evidence.json')['events'][-1]
    assert witness['source_frame']==archived['frame_id'] and witness['source_episode']==read(prior/'batch/b03-q/instance/pixel-index.json')['episode']
    with np.load(OUT/'anchor.npz') as a:
        assert hashlib.sha256(a['integration'].tobytes()).hexdigest()==witness['integration_sha256']
    results={}; caches={}; numerical_controls={}
    for n in ['immediate-0',*(s for label in ['retained','accepted-1256','proposed-1264'] for s in [label+'-prefix',*(label+'-'+str(i) for i in range(1,9))])]:
        with np.load(OUT/(n+'.npz')) as data:
            q,dq,c,r,raw = [data[k] for k in ('q','dq','centers','rotation','distance')]
            steps=data['step'];t=len(steps)
            if n.endswith('prefix'):
                assert np.array_equal(steps,np.arange(1264,1273))
                caches[n[:-7]]=[q.copy(),dq.copy()]
            else:
                delay=int(n.rsplit('-',1)[1]);label=n.rsplit('-',1)[0]
                assert np.array_equal(steps,np.arange(1264+delay,1264+delay+241))
                if delay: assert np.array_equal(q[0],caches[label][0][delay]) and np.array_equal(dq[0],caches[label][1][delay])
            off=np.einsum('bvk,tbjk->tbvj',SIGNS[None]*h[:,None],r)
            vertices=c[:,:,None]+off
            velocity=np.empty_like(vertices)
            for idx in range(t):
                scratch.qpos[:]=q[idx];scratch.qvel[:]=dq[idx]
                mj.mj_kinematics(model,scratch);mj.mj_comPos(model,scratch);mj.mj_comVel(model,scratch)
                assert np.allclose(scratch.geom_xpos[ids],c[idx],atol=1e-13,rtol=0)
                for k,ID in enumerate(ids):
                    v=np.zeros(6);mj.mj_objectVelocity(model,scratch,mj.mjtObj.mjOBJ_GEOM,ID,v,0)
                    velocity[idx,k]=v[3:]+np.cross(v[:3],off[idx,k])
            allowed={tuple(sorted([model.geom('object_geom').id,model.geom('table').id]))}
            contact=data['contacts']; contact_pairs={tuple(sorted(a.astype(int))) for a in contact[:,:2]}
            assert len(data['contact_offsets'])==t+1 and data['contact_offsets'][-1]==len(contact)
            bad=contact_pairs-allowed
            by_pair={};max_residual=0.;zero_count=0
            for p,(i,j) in enumerate(pairs):
                separation,axis=sat(c,r,h,i,j); assert np.all(separation>0),(n,i,j)
                # For each interval keep its first SAT direction fixed in world coordinates.
                # Bernstein controls of each vertex bound this specified cubic for all t.
                dirs=axis[:-1,None,:]
                def extent(k,minimum):
                    projections=np.stack([dot(a,dirs) for a in [vertices[:-1,k],vertices[:-1,k]+velocity[:-1,k]/720,
                              vertices[1:,k]-velocity[1:,k]/720,vertices[1:,k]]],axis=2)
                    return (np.min if minimum else np.max)(projections,axis=(1,2))
                hermite=extent(j,True)-extent(i,False)
                key=names[i]+'/'+names[j]
                detail=dict(sat_min_m=float(separation.min()),hermite_lower_m=float(hermite.min()))
                if j==2 and i in [0,1]:
                    distance=exact(vertices,c,r,h,i,j);k=int(distance.argmin())
                    valid=raw[:,p]>0
                    residual=np.max(abs(raw[valid,p]-distance[valid]),initial=0)
                    max_residual=max(max_residual,residual)
                    # Native numerical zero is ambiguous; test positive native results independently.
                    assert residual<1e-8,(n,key,residual)
                    assert np.all(distance+1e-12>=separation)
                    zero_count+=int((~valid).sum())
                    detail.update(minimum_distance_m=float(distance[k]),minimum_relative_tick=k,
                                  at_source_step_plus=int(steps[k]-1264),start_m=float(distance[0]),end_m=float(distance[-1]),
                                  native_zero_count=int((~valid).sum()))
                by_pair[key]=detail
            results[n]=dict(samples=t,by_pair=by_pair,unplanned_contact_pairs=[list(v) for v in bad],
                    force_min_N=float(contact[:,3].min()),force_max_N=float(contact[:,3].max()),
                    zero_native_finger_block_distances=zero_count,positive_native_max_disagreement_m=float(max_residual))
        if n=='immediate-0':
            # Shift only a synthetic box center onto its neighbour: the separating-axis test must reject.
            ctest=c[:1].copy();ctest[:,1]=ctest[:,2]
            numerical_controls['intersecting_boxes_denied']=bool(sat(ctest,r[:1],h,1,2)[0][0]<0)
            numerical_controls['left_right_indices_distinct']=bool(pairs.index([0,2])!=pairs.index([1,2]))
    stops={n:v for n,v in results.items() if not n.endswith('prefix')}
    rr='right_finger_geom/object_geom'
    worst=min(stops,key=lambda n:stops[n]['by_pair'][rr]['minimum_distance_m'])
    smallest=min((pair['hermite_lower_m'],label,n) for n,row in results.items() for label,pair in row['by_pair'].items())
    return dict(branches=25,new_steps=7288,source_sha256=sha(OUT/'seal.json'),worst_right_stop=worst,
       right_stop_minimum=stops[worst]['by_pair'][rr],minimum_hermite_all_m=smallest,
       unplanned_contacts=any(v['unplanned_contact_pairs'] for v in results.values()),controls=numerical_controls,paths=results)
print(json.dumps(verify(),indent=2,sort_keys=True))
