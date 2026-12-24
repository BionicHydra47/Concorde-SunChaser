"""CPU check for broad blur and single-pixel outliers in native-resolution plates.
The edge width is a screen-space proxy on isolated high-contrast steps, not an
optical MTF or a guarantee about any particular rivet, reflection or frame.
"""
from pathlib import Path
import argparse,json,hashlib
from PIL import Image,ImageFilter
import numpy as np
ROOT=Path(__file__).resolve().parent

def profiles(a,stride=7,window=False):
    # Select a local slope maximum along a row, with six context samples either side.
    y=np.arange(3,len(a)-3,stride)
    z=a[y].astype('i2')
    g=np.abs(np.diff(z,axis=1))
    sl=g[:,6:-6]
    i,j=np.nonzero((sl>8)&(sl>g[:,5:-7])&(sl>=g[:,7:-5]))
    yy=y[i]
    xx=j+6
    cross=np.abs(a[yy-1,xx].astype('i2')-a[yy+1,xx])
    cross2=np.abs(a[yy-1,xx+1].astype('i2')-a[yy+1,xx+1])
    keep=(cross+cross2)<(g[i,xx]*2+8)
    yy=yy[keep];xx=xx[keep]
    q=a[yy[:,None],xx[:,None]+np.arange(-6,8)].astype('f')
    if window:
        # Report the initial full-window test too. It can merge multiple strokes
        # and exclude thin lines when both ends fall back on their background.
        L,R=q[:,:2].mean(1),q[:,-2:].mean(1)
    else:
        # Delimit one continuous edge. Stop at a local max, min or plateau,
        # so that the two edges of a wire count separately. The first slope
        # must still exceed the original 8 levels and span more than 40 levels.
        direction=np.sign(q[:,7]-q[:,6])
        ds=np.diff(q,axis=1)*direction[:,None]
        before=np.sum(np.cumprod(ds[:,5::-1]>2,axis=1),axis=1)
        after=np.sum(np.cumprod(ds[:,7:]>2,axis=1),axis=1)
        q=np.take_along_axis(q,np.clip(np.arange(14),6-before[:,None],7+after[:,None]),axis=1)
        L,R=q[:,0],q[:,-1]
    keep=(abs(R-L)>40)&(abs(q[:,1]-q[:,0])<7)&(abs(q[:,-1]-q[:,-2])<7)
    n=(q[keep]-L[keep,None])/(R[keep,None]-L[keep,None])
    mono=(np.diff(n,axis=1).min(1)>-.09)&(n.max(1)<1.08)&(n.min(1)>-.08)
    n=n[mono]
    if not len(n):return np.array([]),np.array([],bool)
    def position(v):
        right=np.argmax(n>=v,axis=1)
        r=np.arange(len(n))
        lo=n[r,right-1]
        hi=n[r,right]
        return right-1+(v-lo)/np.maximum(hi-lo,.00001)
    width=position(.90)-position(.10)
    central=(abs(xx[keep][mono]/a.shape[1]-.5)<.375)&(abs(yy[keep][mono]/len(a)-.5)<.375)
    return width,central

def widths(a,window=False):
    vals,center=zip(profiles(a,window=window),profiles(a.T,window=window))
    vals=np.concatenate(vals)
    center=np.concatenate(center)
    def band(z):
        if len(z)==0:return dict(count=0)
        p=np.quantile(z,[.5,.9])
        return dict(count=len(z),median_px=round(float(p[0]),3),p90_px=round(float(p[1]),3))
    return dict(global_edges=band(vals),central_edges=band(vals[center]))

def specks(a,details=False):
    # Distinctive bright pixels surrounded by eight uniformly dark neighbours.
    # Tiny geometry also produces such pixels, so this is a candidate count.
    w=a[1:-1,1:-1]
    lo=np.full(w.shape,255,'u1')
    hi=np.zeros(w.shape,'u1')
    for dx in range(3):
        for dy in range(3):
            if dx==dy==1:continue
            v=a[dy:dy+w.shape[0],dx:dx+w.shape[1]]
            np.maximum(hi,v,out=hi);np.minimum(lo,v,out=lo)
    sel=(hi-lo<=14)&(w.astype('i2')-hi>48)
    if details:
        return [dict(x=int(x+1),y=int(y+1),luminance=int(w[y,x]),delta=int(w[y,x]-hi[y,x]))
                for y,x in zip(*np.nonzero(sel))]
    return int(sel.sum())

def regress():
    step=np.zeros((256,256),'u1')
    step[:,110:]=172
    sharp=widths(step)
    smear=widths(np.asarray(Image.fromarray(step).filter(ImageFilter.GaussianBlur(1.64))))
    assert sharp['central_edges']['median_px']<.83,sharp
    assert smear['central_edges']['median_px']>3.5,smear
    assert specks(step)==0
    step[41,41]=221;step[73,73]=58
    assert specks(step)==2
    step[73,74]=45
    assert specks(step)==1
    wires=np.zeros_like(step)
    wires[:,12::24]=203
    wires[:,13::24]=203
    lines=widths(wires)
    lines_soft=widths(np.asarray(Image.fromarray(wires).filter(ImageFilter.GaussianBlur(1.64))))
    assert widths(wires,window=True)['global_edges']['count']==0
    assert lines['central_edges']['median_px']<.83
    assert lines_soft['central_edges']['median_px']>2.5
    return dict(clean=sharp,soft=smear,thin_lines=lines,thin_lines_soft=lines_soft,isolated_pixel_test=True)

def run(d,complete=True):
    test=regress()
    files=sorted(d.glob('*.png'))
    if complete:assert [int(p.stem) for p in files]==list(range(178))
    rows=[]
    for path in files:
        receipt=json.loads((d/'receipts'/(path.stem+'.json')).read_text())
        with path.open('rb') as fp:
            assert receipt['png']==hashlib.file_digest(fp,'sha256').hexdigest()
        with Image.open(path) as im:
            assert im.size==(3840,1608) and im.mode=='RGB'
            a=np.asarray(im.convert('L'))
        item=widths(a)
        spots=specks(a,details=True)
        item.update(frame=int(path.stem),bright_candidates=len(spots),points=spots,full_window=widths(a,window=True))
        rows.append(item)
    assert rows
    scope={}
    for title,first,last in [('outline',0,31),('material',31,119),('interior',119,178)]:
        relevant=[q for q in rows if first<=q['frame']<last]
        if not relevant:continue
        center=[q['central_edges'] for q in relevant]
        assert min(q['count'] for q in center)>1000,title
        scope[title]=dict(count=len(relevant),min_edges=min(q['count'] for q in center),
                  highest_median_px=max(q['median_px'] for q in center),
                  highest_p90_px=max(q['p90_px'] for q in center),
                  full_window_flags=[q['frame'] for q in relevant if q['full_window']['central_edges'].get('median_px',999.)>=2.5],
                  max_isolated_bright_candidates=max(q['bright_candidates'] for q in relevant))
    result=dict(source=d.name,count=len(rows),complete=complete,regression=test,sections=scope,detail=rows)
    out='edge-width.json' if complete else d.name+'-edge-width.json'
    (ROOT/out).write_text(json.dumps(result,indent=2))
    print(scope)
    assert all(s['highest_median_px']<2.5 for s in scope.values()),scope
    return result
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--folder',default='final4k');ap.add_argument('--partial',action='store_true')
    opts=ap.parse_args()
    run(ROOT/opts.folder,not opts.partial)
