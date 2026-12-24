"""World-space grouped travel and projection evidence. Parameter q goes from closed to open."""
from blocking import *
import itertools
FRAMES=tuple(range(149))+tuple(range(238,313))
NAMES=('Body','Wing','Fin','Olympus','Gear','Science')
def timing(rig,track,lens):
    # Sum distances travelled by sample corners of every part's own 3D box. This
    # also counts the effect of rotations on rings with a stationary pivot.
    boxes=np.asarray([list(itertools.product(*np.asarray(p['bounds']).T)) for p in rig.parts])
    centers=boxes.mean(1)
    groups={g:np.nonzero(rig.cls==g)[0] for g in NAMES}
    def world(t,pts):return pts@t[:,:3,:3].transpose(0,2,1)+t[:,None,:3,3]
    def image(t):
        pts=world(t,centers[:,None,:])[:,0,:]
        vp=lens.project()[0]
        q=pts@vp[:,:3].T+vp[:,3]
        return q[:,:2]/q[:,3:]*[1920,-804]+[1920,804]
    qs=np.linspace(0.,1.,601)
    curve=np.zeros((len(qs),len(NAMES)),'f8')
    prev=world(track.full(0.),boxes)
    proper=0.
    for j,q in enumerate(qs[1:],1):
        t=track.full(q)
        proper=max(proper,float(abs(np.linalg.det(t[:,:3,:3])-1.).max()))
        now=world(t,boxes)
        step=np.linalg.norm(now-prev,axis=2).mean(1)
        curve[j]=curve[j-1]+[step[groups[g]].sum() for g in NAMES]
        prev=now
    assert proper<1.e-5
    curve/=curve[-1]
    def point(q,k):return float(np.interp(q,qs,curve[:,k]))
    data=[];v0=None
    for f in FRAMES:
        q=command(f)
        t=track.full(q)
        projected=image(t)
        speeds=np.linalg.norm(projected-v0,axis=1) if v0 is not None else np.zeros(len(t))
        v0=projected
        assert np.array_equal(t,track.full(q))
        if f in (0,300,312):assert np.array_equal(t,track.closed)
        if 75<=f<=148 or f==238:assert np.array_equal(t,track.open)
        if 282<=f<=296:assert np.array_equal(t,track.full(.19))
        strokes=smooth((q-track.lo)/track.span)
        row=dict(frame=f,gate='T' if 90<=f<=148 else 'B',q=round(float(q),8),
                 projection_step_B_median_px=round(float(np.median(speeds)),4),
                 projection_step_B_max_px=round(float(speeds.max()),4))
        for j,g in enumerate(NAMES):
            row[g]=round(point(q,j),7)
            row[g+'_join']=round(1.-point(q,j),7)
        for j,label in enumerate(['release','panel','detail']):
            for g in NAMES:
                row[g+'_'+label]=round(float(strokes[groups[g][0],j]),7)
        row['Olympus_rail']=round(float(smooth((q-.17)/.59)),7)
        data.append(row)
    lock=[r for r in data if 296<=r['frame']<=301]
    assert max(lock,key=lambda v:v['projection_step_B_median_px'])['frame']==298
    assert max(lock,key=lambda v:v['projection_step_B_max_px'])['frame']==298
    assert all(r['projection_step_B_max_px']==0 for r in data if 283<=r['frame']<=296 or r['frame']>300)
    for group in NAMES:
        assert np.diff([p[group] for p in data if p['frame']<149]).min()>=0.
        assert np.diff([p[group] for p in data if p['frame']>237]).max()<=0.
    return data
if __name__=='__main__':
    r=cine.Animated10(PROD/'D10-rig')
    data=timing(r,Track(r),Lens('B'))
    with (ROOT/'travel.csv').open('x',encoding='utf-8',newline='') as fp:
        out=csv.DictWriter(fp,fieldnames=data[0].keys())
        out.writeheader();out.writerows(data)
    compact=[]
    for row in data:
        if row['frame'] in (0,7,11,15,30,45,60,75,90,148,238,253,268,282,296,297,298,299,300,312):
            compact.append({k:row[k] for k in list(row)[:17]})
    write('travel-key.json',compact)
    print('frames',len(data),'hang and snap',[(q['frame'],q['projection_step_B_max_px']) for q in compact[-6:]])
