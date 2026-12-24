import ctypes as ct
from power import *
fn=ct.CDLL(str(HERE/'framing.dll')).photo
ptr=ct.c_void_p
fn.restype=None
fn.argtypes=[ct.c_int,ct.c_int,ptr,ptr,ct.c_int,ptr,ptr,ptr,ptr,ptr,ptr]
def photo(scene,pose,f,w=592,solo=None):
    h=round(w*1072/2560)
    vp,eye=view(pose)
    m=scene.calc(f)
    if solo is not None:
        for i,n in enumerate(scene.names):
            if not solo(n): m[i,:3,3]=[0,700,200]
    depth=np.zeros((h,w),dtype='f')
    ids=np.zeros((h,w),dtype=np.uint16)
    rgb=np.zeros((h,w,3),dtype=np.uint8)
    arr=[np.ascontiguousarray(x,'f') for x in [m,eye,vp]]+[depth,ids,rgb]
    fn(w,h,scene.mesh.ctypes.data,scene.ids.ctypes.data,len(scene.mesh),*[x.ctypes.data for x in arr])
    return Image.fromarray(rgb),depth,ids
def survey(shots,frames,cols=4,w=480,output='study.jpg',details=True):
    scene=Machine()
    h=round(w*1072/2560)
    canvas=Image.new("RGB",(w*cols,(h+20)*((len(frames)+cols-1)//cols)),(8,14,21))
    draw=ImageDraw.Draw(canvas)
    for i,(p,f) in enumerate(zip(shots,frames)):
        im,d,t=photo(scene,p,f,w)
        count=np.bincount(t.ravel(),minlength=len(scene.names)+1)[1:]/t.size
        order=np.argsort(-count)
        top=' '.join(f'{scene.names[k]} {count[k]*100:.0f}' for k in order[:3])
        left=i%cols*w;topline=i//cols*(h+20)
        canvas.paste(im,(left,topline));draw.text((left+4,topline+h+1),f'{f:03d}  {top}',fill='#b9cfdb')
        if details:print(f'{f:03d}',top,round(1/max(.0001,float(d.max())),2))
    canvas.save(HERE/output,quality=96)
if __name__=='__main__':
    p=[(90,0,0,2.9,V(-10.,0,0),x,.0,None) for x in [7.,4.,3.,1.5,1,.6,.35]]
    p+=[(-90,0,0,3.8,V(-19.7,0,0),x,.0,None) for x in (6.,3.,1.4)]
    p+=[(a,e,0,w,V(-13.5,0,0),14.,0,None) for a,e,w in ((38,-12,13.),(-38,-12,13.),(0,10,14.),(75,-10,7.))]
    survey(p,range(len(p)))
