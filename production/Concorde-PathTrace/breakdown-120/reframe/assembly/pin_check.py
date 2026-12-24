"""Independent CPU centre-ray check of the planned label marks."""
from blocking import *
def nearest(o,r,t):
    a,b,c=t.transpose(1,0,2)
    e=b-a;d=c-a;p=np.cross(r,d)
    det=(p*e).sum(1)
    regular=abs(det)>1.e-14;delta=o-a
    recip=1./np.where(regular,det,1.)
    u=recip*(p*delta).sum(1)
    h=np.cross(delta,e)
    v=recip*(r*h).sum(1);k=recip*(d*h).sum(1)
    return np.where(regular&(u>=0)&(v>=0)&(u+v<=1)&(k>.035),k,np.inf).min()
def hit(px,py,lens,rt):
    vp=lens.project()[0]
    h=np.linalg.solve(vp,[2.*(px+.5)/3840-1.,1.-2.*(py+.5)/1608,0.,1.])
    direction=h[:3]/h[3]-lens.eye
    direction/=np.linalg.norm(direction)
    # Use the direct camera basis instead of cancellation between long-distance points.
    sx=lens.shift[0]+(px+.5)/1920.-1
    sy=(lens.shift[1]+1.-(py+.5)/804.)*804./1920.
    d=np.array([sx,sy,-lens.focal])@lens.basis
    d/=np.linalg.norm(d)
    assert d@direction>.9999
    rot=rt[:,:3,:3].astype('f8')
    start=np.einsum('bji,bj->bi',rot,lens.eye-rt[:,:3,3])
    rays=np.einsum('bji,j->bi',rot,d)
    bounds=np.asarray([p['bounds'] for p in rig.parts])
    spans=(bounds-start[:,None,:])/np.where(abs(rays[:,None,:])<1.e-15,1.e-15,rays[:,None,:])
    near=spans.min(1).max(1);far=spans.max(1).min(1)
    near=np.where((near<=far)&(far>0),near,np.inf)
    best=328.;item=None
    for i in near.argsort():
        if near[i]>best:break
        part=rig.parts[i]
        tris=rig.vertex[part['start']:part['start']+part['n'],:,:3].astype('f8')
        t=nearest(start[i],rays[i],tris)
        if t<best:best=t;item=rig.names[i]
    return item
def center(parts,lens,transforms):
    ll=[];vp=lens.project()[0]
    for i in parts:
        p=rig.parts[i]
        vertices=rig.vertex[p['start']:p['start']+p['n'],:,:3].reshape(-1,3)
        m=vp@transforms[i]
        q=vertices@m[:,:3].T+m[:,3]
        ll.append(q[:,:2]/q[:,3:]*[1920,-804]+[1920,804])
    allp=np.concatenate(ll,0)
    return np.round(.5*(allp.min(0)+allp.max(0)),3).tolist()
if __name__=='__main__':
    rig=cine.Animated10(PROD/'D10-rig')
    track=Track(rig)
    out={}
    for marker in ('B','T','closed'):
        body=track.closed if marker=='closed' else track.open
        lens=Lens('K' if marker=='T' else 'B')
        base=json.loads((ROOT/'size-proof/B.json').read_text())
        record={key:center(ids,lens,body) for key,ids in [('barrel',[350]),('glass',[345]),('photographic_system',[350,351,352,353]),('s1',[347,348,349,350,351,352,353])]}
        if marker!='closed':
            for p in ['s0','barrel','s2','s3']:
                x,y,_=base[p]['aim']
                if marker=='T':x=round(1920+(x+.5-1421.67)*2.60-.5);y=round(804+(y+.5-891)*2.60-.5)
                found=hit(x,y,lens,body)
                assert found and found.startswith('Science'),(marker,p,x,y,found)
                record['aim_'+p]=[x,y,found]
        else:
            for i,p in enumerate([336,345,355,364]):
                x,y=center([p],lens,body)
                x=int(x);y=int(y)
                found=hit(x,y,lens,body)
                record[f'window{i}']=[x,y,found]
        print(marker,record)
        out[marker]=record
    write('pin-check.json',out)
