"""Independent CPU verification: centre of optical source vs exact production triangles."""
from shoot import pose, tr, home as HOME, np, json
import camera as cam
ROOT=HOME.parents[1]
import hashlib
def geometry():
    raw=np.memmap(tr.PLANE,dtype='<f4',mode='r').reshape(-1,25)
    g=raw[:,:18].reshape(-1,3,6)[:,:,:3]
    h=hashlib.sha256()
    for q in range(0,len(g),50000):h.update(g[q:q+50000].tobytes())
    path,=list((ROOT/'flight'/'mesh-cache').glob(h.hexdigest()[:20]+'-*.tree'))
    m,n,depth,_,leaves=np.fromfile(path,dtype='<i4',count=5)
    assert n==len(raw)
    box=np.memmap(path,mode='r',dtype='<f4',offset=20,shape=(int(m),2,4))
    idx=np.memmap(path,mode='r',dtype='<i4',offset=20+int(m)*32,shape=(int(n),))
    return g,box,idx
def nearest(t,geom):
    g,box,idx=geom
    k=pose(t)
    a=cam.camera(k)
    b=cam.bead_xy(k)
    d=tr.norm(a['fw']+((b[0]-1280.)*a['rt']-(b[1]-536.)*a['up'])/a['fpx'])
    o=a['cam']
    inv=1./np.where(abs(d)>1.e-15,d,1.e-15)
    todo=[1];best=(np.inf,-1)
    while todo:
        i=todo.pop()
        item=box[i];z=(item[:,:3]-o)*inv
        if z.min(axis=0).max()>min(z.max(axis=0).min(),best[0]):continue
        if item[0,3]>=0:
            k=int(item[1,3]);todo.extend((k,k+1));continue
        k=-int(item[0,3])-1
        for m in idx[k:k+int(item[1,3])]:
            A,B,C=g[int(m)].astype('float64')
            r=np.cross(d,C-A)
            det=(B-A)@r
            if abs(det)<1e-15:continue
            r0=o-A
            u=(r0@r)/det
            if not(0<=u<=1.):continue
            q=np.cross(r0,B-A);v=d@q/det
            if v<0 or v+u>1.:continue
            z=(C-A)@q/det
            if 0<z<best[0]:best=(z,int(m))
    if best[1]<0:return None
    meta=json.loads(tr.PLANE.with_suffix('.json').read_text('utf8'))
    name=next(name for name,it in meta.items() if it['first']<=best[1]<it['first']+it['n'])
    return dict(hit=name,body=(o+best[0]*d).tolist(),id=best[1])

def compute():
    geom=geometry()
    records=[]
    for t in range(264):
        hit=nearest(t,geom)
        k=pose(t)
        c=cam.camera(k)
        b=cam.bead_xy(k)
        assert k>=0 and k<=221
        assert 0<b[0]<2560 and 0<b[1]<1072
        if t>=106:
            assert k==t-42
            moon=tr.framing(k)
            assert np.linalg.norm(np.array(moon[:2])-c['moonXY'])<1.e-4
        if not records or records[-1]['hit']!=((hit or {}).get('hit')):print('crossing',t,ascii(hit))
        records.append(dict(index=t,phase=k,spot=(b*1.5).tolist(),hit=(hit or {}).get('hit'),
                        xyz=(hit or {}).get('body'),moon=(c['moonXY']*1.5).tolist(),radius=float(c['radius']*1.5)))
    assert all(v['hit'] is None for v in records[:100])
    assert [v['index'] for v in records if v['hit']]==list(range(168,225))
    assert np.linalg.norm(np.array(records[1]['moon'])-records[0]['moon']-[-.44130071,.11513413])<.00001
    assert np.min(np.diff([v['phase'] for v in records]))>.32
    assert np.max([v['radius'] for v in records])>3800.
    (HOME/'cpu-geometry.json').write_text(json.dumps(records,indent=1),encoding='utf8')
if __name__=='__main__':compute()
