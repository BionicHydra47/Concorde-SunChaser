"""Frame-local light-point diagnostics using the original D10 triangles on CPU.
A centre ray is a guide to the surface beneath the spot, not a lighting attribution.
No points or frames are modified. Run optics.py first.
"""
from check_path import ROOT,rig,camera,transforms,np,json
from move import taps,shutter,wide,interior
from pattern import pattern
from PIL import Image,ImageDraw
from collections import Counter
import sys
bounds=np.asarray([p['bounds'] for p in rig.parts])

def nearest(origin,ray,tri):
    # Double-sided triangle hit. No dependency on the rendering shader.
    A,B,C=tri.transpose(1,0,2)
    e1=B-A;e2=C-A
    pv=np.cross(ray,e2)
    det=(e1*pv).sum(1)
    visible=np.abs(det)>1.e-14
    iv=1./np.where(visible,det,1.)
    diff=origin-A
    u=iv*(diff*pv).sum(1)
    q=np.cross(diff,e1)
    v=iv*(q*ray).sum(1)
    t=iv*(q*e2).sum(1)
    valid=visible&(u>=0)&(v>=0)&(u+v<=1)&(t>.035)
    return float(np.where(valid,t,np.inf).min())
def ray_part(frame,x,y,pose=(0.,0.,0.,0.,0.)):
    dt,jx,jy,ox,oy=pose
    frame=frame+dt*shutter(frame)
    mats=transforms(rig,frame)
    lens=(wide(frame) if frame<118.5 else interior(frame))[1]
    dof,r=lens[-2:]
    _,eye,m,focal=camera(frame,160/67,jx*2/3840,jy*2/1608,.045*ox,.045*oy)
    x=x-jx-1920*.045*ox*r*focal/dof
    y=y+jy+1920*.045*oy*r*focal/dof
    direction=(x+.5-1920)*m[0].astype('f8')/1920+(804-y-.5)*m[1].astype('f8')/1920-focal*m[2]
    direction/=np.linalg.norm(direction)
    local=np.einsum('bji,bj->bi',mats[:,:3,:3],eye-mats[:,:3,3])
    rays=np.einsum('bji,j->bi',mats[:,:3,:3],direction)
    spans=(bounds-local[:,None,:])/np.where(abs(rays[:,None,:])<1.e-15,1.e-15,rays[:,None,:])
    lo=spans.min(1).max(1);hi=spans.max(1).min(1)
    valid=(hi>.035)&(lo<=hi)
    lo=np.where(valid,lo,np.inf);hit=None;best=328.
    for idx in lo.argsort():
        if lo[idx]>=best:break
        p=rig.parts[idx]
        q=rig.mesh[p['start']:p['start']+p['n'],:18].reshape(-1,3,6)[:,:,:3].astype('f8')
        t=nearest(local[idx],rays[idx],q)
        if t<best:
            best=t
            hit=dict(id=int(idx),part=rig.names[idx],distance=round(t,5))
    return hit
def sample(frame,x,y):
    centre=ray_part(frame,x,y)
    if centre:
        centre['first_hit']='central'
        return centre
    # Subpixel hardware and grazing roof panels can miss the central ray.
    for j,pose in enumerate(pattern(taps(frame))):
        result=ray_part(frame,x,y,pose)
        if result is not None:
            result['first_hit']=j
            return result
    return dict(id=None,part='no surface on tested rays')
def report(d):
    partial=d=='final4k-partial'
    if partial:d='final4k'
    prefix='' if d=='final4k' and not partial else d+'-'
    summary=json.loads((ROOT/(prefix+'edge-width.json')).read_text())
    cases=np.array([[[1,-1,2.],[-1,-1,2.],[0,1,2.]],[[1,-1,4.],[-1,-1,4.],[0,1,4.]]])
    assert nearest(np.zeros(3),np.array([0,0,1]),cases)==2.
    assert nearest(np.zeros(3),np.array([1,0,0]),cases)==np.inf
    # A known grazing part in the new shot exposes offset-sign errors.
    assert ray_part(118,1468,385) is None
    assert sample(118,1468,385)['part']=='Science/station3/roof2'
    rows=[]
    for entry in summary['detail']:
        k=entry['frame']
        for pt in entry['points']:
            hit=sample(k,pt['x'],pt['y'])
            rows.append({**pt,'frame':k,**hit})
    nohit=[v for v in rows if v['id'] is None]
    groups=Counter(v['part'].split('/')[0] for v in rows)
    result=dict(shots=d,detected=len(rows),no_surface=len(nohit),families=dict(groups),points=rows)
    (ROOT/(prefix+'spotcheck.json')).write_text(json.dumps(result,indent=1))
    if not rows:return
    # Include surface-free points first, then one high-contrast example from each frame.
    seen=set();selected=[]
    for e in sorted(rows,key=lambda p:(p['id'] is not None,-p['delta'])):
        if e['frame'] in seen and e['id'] is not None:continue
        selected.append(e)
        seen.add(e['frame'])
        if len(selected)>=16:break
    plate=Image.new('RGB',(1600,252*((len(selected)+3)//4)),'#070b11')
    dr=ImageDraw.Draw(plate)
    for n,e in enumerate(selected):
        x,y,k=e['x'],e['y'],e['frame'];u=n%4*400;v=n//4*252
        with Image.open(ROOT/d/f'{k:04}.png') as im:
            tile=im.crop((x-99,y-51,x+100,y+52)).resize((398,206),Image.Resampling.NEAREST)
        plate.paste(tile,(u,v))
        dr.text((u+4,v+210),f"F{k:04}   [{x} {y}]   +{e['delta']}  /  2x",fill='white')
        dr.text((u+4,v+228),e['part'],fill='#9dbdd8')
        dr.line((u+199,v,u+199,v+12),fill='orange',width=2)
        dr.line((u,v+103,u+12,v+103),fill='orange',width=2)
    plate.save(ROOT/(prefix+'spotcheck.png'),compress_level=3)
    print(result['detected'],result['families'],'no geometry',len(nohit))
if __name__=='__main__':report(sys.argv[1] if len(sys.argv)>1 else 'final4k')
