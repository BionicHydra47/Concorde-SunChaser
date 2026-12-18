"""OpenGL compute only. All rendering is local. Pixel rows are top to bottom, throughout."""
import sys
sys.dont_write_bytecode=True
from camera import *
import json,time,hashlib,os,argparse
from PIL import Image
import moderngl as gl
def sha(obj):
    if isinstance(obj,Path):obj=obj.read_bytes()
    if isinstance(obj,str):obj=obj.encode('utf8')
    return hashlib.sha256(obj).hexdigest()
def uniform(prog,**kwargs):
    for k,v in kwargs.items():
        if k in prog:
            if isinstance(v,(tuple,list,np.ndarray)):
                prog[k].value=tuple(float(x) for x in v)
            else:
                prog[k].value=v
def dispatch(ctx,cs,dims):
    cs.run(*[(x+7)//8 for x in dims],1)
    ctx.memory_barrier()
def code(f):
    return (here/f).read_text(encoding='utf8')
def texarray(t):
    return np.frombuffer(t.read(),dtype={'f4':np.float32,'f2':np.float16,'f1':np.uint8}[t.dtype]).reshape(t.height,t.width,t.components)
def write_im(pix,out):
    Image.fromarray(pix).save(here/out,compress_level=3)
def tone(col):
    y=.24*col[:,:,0]+.66*col[:,:,1]+.10*col[:,:,2]
    f=(1.+(y*.06))/(1.+y*1.05)
    rgb=col*f[:,:,None]
    return (np.clip(rgb,0,1)**(1/2.2)*255.+.5).astype('uint8')
class GPU:
    def __init__(self,dims=(W,H),steps=48):
        self.ctx=ctx=gl.create_standalone_context(require=430)
        self.gpu=ctx.info['GL_RENDERER'];self.gl=ctx.info['GL_VERSION']
        assert ctx.version_code >= 430, self.gl
        self.dims=dims;self.wh=(dims[0]/W);self.steps=steps
        print(self.gpu,self.gl,dims,flush=True)
        self.sources={}
        self.skyCS=self.compute('sunpass.comp',code('sunpass.comp').replace('// SOLAR','#define Z_STEPS %d\n'%steps+code('solar.glsl')))
        noise=np.random.default_rng(70813).uniform(-1.,1.,(96,96,96,4)).astype('f2')
        self.noise=ctx.texture3d((96,96,96),4,noise,dtype='f2')
        self.noise.filter=gl.LINEAR,gl.LINEAR
        self.noise.use(0)
        self.sky=self.tex()
        self.map=self.tex((512,512))
    def tex(self,size=None,fmt='f4',ch=4):
        t=self.ctx.texture(size or self.dims,ch,dtype=fmt)
        t.repeat_x=t.repeat_y=False
        if fmt!='f1':t.filter=gl.LINEAR,gl.LINEAR
        return t
    def compute(self,tag,text):
        self.sources[tag]=sha(text)
        return self.ctx.compute_shader(text)
    def sunpass(self,a,proposal=False,target=None,offset=(0,0),factor=None,pupil=(0.,0.)):
        t=target if target is not None else (self.map if proposal else self.sky)
        t.bind_to_image(0,read=False,write=True)
        self.noise.use(0)
        nozzle=project(a,[[-20.117954,y,-1.524348] for y in [-5.636708,-4.219292,4.219292,5.636708]])
        rear=project(a,[-21.117954,-5.636708,-1.524348])-nozzle[0]
        uniform(self.skyCS,**a,fieldNoise=0,frameScale=factor or self.wh,cropOffset=offset,pupil=pupil,mode=int(proposal),
            nozzle01=nozzle[:2].flatten(),nozzle23=nozzle[2:].flatten(),wakeAxis=rear,heatScale=getattr(self,'heatScale',1.))
        dispatch(self.ctx,self.skyCS,t.size)
        return t
    def release(self):self.ctx.release()
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--step',type=int,default=48)
    p.add_argument('--width',type=int,default=1280)
    p.add_argument('--frames',default='99')
    p.add_argument('--tag',default='test')
    p=p.parse_args()
    r=GPU((p.width,round(p.width*H/W)),p.step)
    for i in map(int,p.frames.split(',')):
        t0=time.perf_counter()
        tex=r.sunpass(camera(i));pix=texarray(tex)
        print(i,time.perf_counter()-t0,pix.max(),pix.min(),np.percentile(pix[:,:,1],[25,50,90,95,99]))
        write_im(tone(pix[:,:,:3]),p.tag+str(i)+'.png')
    r.release()
