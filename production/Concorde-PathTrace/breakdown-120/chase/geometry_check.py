"""CPU-only body clearance and coverage using all camera triangles, including the folded deck."""
from camera import *
from importlib.util import spec_from_file_location,module_from_spec
def geometry():
    mod=spec_from_file_location('flight_deck',ROOT/'vnext/direction/deck.py')
    deck=module_from_spec(mod);mod.loader.exec_module(deck)
    base=np.memmap(MESH,'<f','r').reshape(-1,25)
    vals=np.concatenate((base[:,:18].reshape(-1,3,6)[:,:,:3],
                         np.load(ROOT/'pursuit/cowl-r2/addon.npy',allow_pickle=False)[:,:,:3],
                         deck.form()[:,:,:3]),axis=0)
    assert vals.shape==(486632,3,3)
    return vals
def nearest_sq(p,t):
    # Triangle closest point. Interior projection plus the three clamped edge projections.
    a=t.astype(float)-p
    edge=np.roll(a,-1,axis=1)-a
    dot=lambda x,y:np.sum(x*y,axis=-1)
    u=np.clip(-dot(a,edge)/np.maximum(dot(edge,edge),1e-24),0.,1.)
    foot=a+edge*u[:,:,None]
    edge_dist=dot(foot,foot).min()
    AB=edge[:,0];AC=-edge[:,2];AP=-a[:,0]
    xx=dot(AB,AB);xy=dot(AB,AC);yy=dot(AC,AC)
    tx,ty=dot(AB,AP),dot(AC,AP)
    det=xx*yy-xy*xy
    i=(tx*yy-ty*xy);j=(ty*xx-tx*xy)
    inside=(i>=0)&(j>=0)&(i+j<=det)&(det>1.e-21)
    if inside.any():
        n=np.cross(AB[inside],AC[inside])
        return min(edge_dist,(dot(AP[inside],n)**2/dot(n,n)).min())
    return edge_dist
def speed_limit():
    # For a cubic segment, its derivative lies in the convex hull of its three
    # quadratic Bernstein control vectors. Recover them exactly at 0, .5, 1.
    limits=[]
    def pos(t):return track(t)[:3]
    for start,end in zip(PATH[:-1,0],PATH[1:,0]):
        h=end-start
        u=np.array([0.,1./3.,2./3.,1.])
        A=np.stack([(1.-u)**3,3.*(1.-u)**2*u,3.*(1.-u)*u*u,u**3],axis=1)
        b=np.stack([pos(start+h*x) for x in u])
        controls=np.linalg.solve(A,b)
        d=3.*np.diff(controls,axis=0)/h
        limits.append(float(np.linalg.norm(d,axis=1).max()))
    limits.append(float(np.linalg.norm(pos(297.)-pos(296.))))
    limits.append(float(np.linalg.norm(pos(0.)-pos(-1.))))
    return max(limits)
def clearance(t):
    # Conservative AABB broad phase. Refine all surviving candidates against all triangle faces.
    L=t.min(1);U=t.max(1);bound_lo=L.min(0);bound_hi=U.max(0)
    starts=np.arange(0,len(t),24)
    boxes=np.minimum.reduceat(L,starts,axis=0),np.maximum.reduceat(U,starts,axis=0)
    times=np.arange(-2,296*8+3)*.125
    order=times[np.argsort(abs(times-146.))]
    best=np.inf;when=None
    for x in order:
        point=track(x)[:3]
        d=np.maximum(0.,np.maximum(bound_lo-point,point-bound_hi))
        if d@d>=best:continue
        a=np.maximum(0.,np.maximum(boxes[0]-point,point-boxes[1]))
        ids=np.nonzero(np.einsum('ij,ij->i',a,a)<best)[0]
        if not len(ids):continue
        ids=np.minimum(len(t)-1,(starts[ids,None]+np.arange(24)).ravel())
        if np.isinf(best):
            # A conservative first feasible distance to an actual vertex.
            best=float(np.linalg.norm(t[::47,0]-point,axis=1).min()**2);when=x
        a=np.maximum(0.,np.maximum(L[ids]-point,point-U[ids]))
        ids=ids[np.einsum('ij,ij->i',a,a)<best]
        if not len(ids):continue
        value=float(nearest_sq(point,t[ids]))
        if value<best:best=value;when=x
    speed=speed_limit();min_sample=math.sqrt(best)
    return dict(sampled_closest_m=min_sample,subframe=when,samples_per_frame=8,
                speed_bound_m_per_frame=speed,continuous_clearance_lower_bound_m=min_sample-speed/16.)
def spans(x):
    x=np.array(x,dtype=int)
    return [[int(y[0]),int(y[-1])] for y in np.split(x,np.where(np.diff(x)!=1)[0]+1) if len(y)]
def coverage(t):
    # Whole-mesh clipping test, independent of the graphics API.
    v=t.reshape(-1,3).astype('f')
    full=[];minNose=1.e6
    for frame in range(N):
        s=pose(frame);cam=s['cam'];fw=s['fw'];r=s['right'];up=s['up']
        sw=s['scale']*fw;sh=sw*(1608/3840.)
        G=np.stack([sw-r,sw+r,sh-up,sh+up]).astype('f')
        # Check each plane separately, with early exit on the first out-of-frame vertex.
        fits=True
        for n in G:
            low=float((v[:,0]*n[0]+v[:,1]*n[1]+v[:,2]*n[2]).min()-cam@n)
            if low<-1.e-5:fits=False;break
        if fits:full.append(frame)
        nose,z=route.project(s,route.FUSE[:1],3840,1608)
        nx,ny=nose[0]
        minNose=min(float(min(nx,3840.-nx,ny,1608.-ny)),minNose)
    assert minNose>30
    assert 0 in full and 296 in full
    return dict(whole_mesh_visible_intervals=spans(full),count_full=len(full),nose_clearance_px=minNose)
def main():
    assert abs(nearest_sq(np.array([.1,.2,3.]),np.array([[[0,0,0],[1,0,0],[0,1,0]]]))-9.)<1.e-8
    assert abs(nearest_sq(np.array([1.,1.,3.]),np.array([[[0,0,0],[1,0,0],[0,1,0]]]))-9.5)<1.e-8
    t=geometry()
    out={'triangles':len(t),'camera_sha256':digest(D/'camera.py'),'test_sha256':digest(Path(__file__)),
         'geometry_positions_sha256':hashlib.sha256(np.ascontiguousarray(t)).hexdigest()}
    out.update(clearance(t));assert out['continuous_clearance_lower_bound_m']>3.
    out.update(coverage(t))
    print(json.dumps(out,indent=2))
    (D/'geometry4k.json').write_text(json.dumps(out,indent=2),encoding='utf8')
if __name__=='__main__':main()
