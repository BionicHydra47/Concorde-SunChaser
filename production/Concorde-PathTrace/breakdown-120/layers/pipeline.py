"""Long breakdown: Ray traced Adrar lead-in and earth/umbra technical passes."""
from pathlib import Path
import sys,math,argparse,hashlib,json,functools,time,importlib.util
import numpy as np
from PIL import Image,ImageDraw,ImageFont
sys.dont_write_bytecode=True
D=Path(__file__).resolve().parent
ROOT=D.parents[1]
SRC=ROOT/'vnext/release-vnext04/phase2/flight'
PREV=ROOT/'breakdown/flight'
T=ROOT/'terrain'
sys.path.insert(0,str(ROOT/'vnext/pursuit'))
import render as hw
import route
assert Path(hw.__file__).resolve()==ROOT/'vnext/pursuit/render.py'
spec=importlib.util.spec_from_file_location('terrain_backend',T/'render.py')
tb=importlib.util.module_from_spec(spec);spec.loader.exec_module(tb)
gl=hw.gl
U=hw.uniform
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def htext(v):
    return hashlib.sha256(v.encode()).hexdigest()
def read(p):
    return p.read_text(encoding='utf-8-sig')
def js(p,v):
    dst=p.with_suffix('.partmeta')
    dst.write_text(json.dumps(v,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf8')
    dst.replace(p)
def rem(v,x,y):
    assert v.count(x)==1,(x,v.count(x))
    return v.replace(x,y)
def ss(a,b,f):
    q=max(0.,min(1.,(f-a)/(b-a)))
    return q*q*(3.-2.*q)
def getscene(t):
    # Push in as the shadow overtakes the Richat; retain frame time and sun trajectory.
    v=tb.orig.views(t)
    k=ss(-.65,2.85,t)
    v['cam'][0]+=5.15+10.3*k
    v['cam'][1]-=1.65+.51*k
    v['scale']*=.949-.158*k
    a=-.049+.073*k
    v['right'],v['up']=v['right']*math.cos(a)+v['up']*math.sin(a),v['up']*math.cos(a)-v['right']*math.sin(a)
    return v
def frame(ctx,fb,w,h):
    ctx.finish()
    return Image.frombytes('RGB',(w,h),fb.read(components=3,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
def vals(d):
    return {k:np.asarray(a).tolist() for k,a in d.items()}
def check4(tex):
    a=np.frombuffer(tex.read(),np.float32).reshape(-1,4)
    assert np.isfinite(a).all()
    return a.sum(axis=0,dtype='f8')
class Eye:
    def __init__(self,w,h):
        self.w,self.h=w,h
        self.ctx=ctx=gl.create_standalone_context(require=430)
        self.device=ctx.info['GL_RENDERER']
        rgba,hi,elev=tb.land()
        # Preserve solar visibility, shaded terrain and all orders of ice scattering.
        entry=tb.makeSource()
        entry=rem(entry,'vec3(.029,.066,.126)','vec3(.037,.079,.149)')
        entry=rem(entry,'vec3(.011,.033,.085)','vec3(.012,.033,.079)')
        entry=rem(entry,'vec3(2.56,2.56,1.)','vec3(2.79,2.79,1.)')
        # A fine, world-locked albedo variation suggests dune ripples on the
        # 80 m survey. It does not move the DEM, its normals or the shadow edge.
        entry=rem(entry,'vec3 c=atlas(p,lod).rgb;', '''vec3 c=atlas(p,lod).rgb;
  vec2 q=mat2(.82,.573,-.573,.82)*p;
  float ridge=noise(q*vec2(12.6,6.7))-.5;
  float flake=noise(q*vec2(22.4,16.55))-.5;
  float detail=clamp(2.9*(elev(p)-.244),.11,1.);
  float surface=mix(ridge*.091+flake*.046,ridge*.074+flake*.075,detail);
  c*=1.+surface*(1.-smoothstep(.20,1.36,lod));''')
        grade=rem(read(tb.R/'C02-source/film.glsl'),'g*.014','g*.0055')
        grade=rem(grade,'z*=1.06','z*=1.026')
        grade=rem(grade,'1.+28.*pow','1.+40.*pow')
        quad=read(tb.orig.E/'settings23/quad.glsl')
        resolve=read(T/'resolve.glsl')
        compute=read(T/'ice.comp')
        self.info=dict(device=self.device,shader=htext(entry),grade=htext(grade),ice=htext(compute),
           resolve=htext(resolve),dem=hashlib.sha256(elev).hexdigest(),texture=hashlib.sha256(rgba).hexdigest(),
           shutter_degrees=26,dimension=[w,h],samples='Stratified shutter, Adrar DEM 80m with procedural albedo microdetail, layered ice transport, max 5 Lambert contacts and 6 HG scattering vertices')
        self.geom=ctx.program(vertex_shader=quad,fragment_shader=entry)
        self.resolve=ctx.program(vertex_shader=quad,fragment_shader=resolve)
        self.grade=ctx.program(vertex_shader=quad,fragment_shader=grade)
        self.cloud=ctx.compute_shader(compute)
        self.scan,self.rebuild,self.display=[ctx.vertex_array(p,[]) for p in (self.geom,self.resolve,self.grade)]
        self.atlas=ctx.texture((4500,3600),4,rgba)
        self.atlas.build_mipmaps();self.atlas.repeat_x=self.atlas.repeat_y=False;self.atlas.use(5)
        self.dem=ctx.texture((4500,3600),1,elev,dtype='f4')
        self.dem.repeat_x=self.dem.repeat_y=False;self.dem.use(8)
        self.peak=ctx.texture((hi.shape[1],hi.shape[0]),1,hi,dtype='f4')
        self.peak.repeat_x=self.peak.repeat_y=False;self.peak.use(6)
        vol=np.random.default_rng(5080).integers(0,256,size=(128,128,128),dtype='u1')
        self.tile=ctx.texture3d((128,128,128),1,vol)
        self.tile.build_mipmaps();self.tile.use(9)
        self.field=ctx.texture3d(tb.DIMS,2,dtype='f2')
        self.field.repeat_x=self.field.repeat_y=self.field.repeat_z=False
        self.field.filter=(gl.LINEAR,gl.LINEAR)
        self.field.bind_to_image(0,read=False,write=True)
        U(self.cloud,randvol=9,bounds=tb.bounds,extent=tb.extent)
        for z in range(0,tb.DIMS[2],4):
            U(self.cloud,zbase=z)
            self.cloud.run(tb.DIMS[0]//8,tb.DIMS[1]//8,4);ctx.memory_barrier()
        self.field.use(7);ctx.finish()
        def tex(unit,fmt='f4'):
            t=ctx.texture((w,h),4,dtype=fmt)
            t.repeat_x=t.repeat_y=False;t.use(unit)
            return t
        self.raw=[tex(i) for i in (1,2,10,11,12)]
        self.path=ctx.framebuffer(self.raw)
        self.hdr=ctx.framebuffer([tex(3)])
        self.out=ctx.framebuffer([tex(4,'f1')])
        U(self.geom,dim=(w,h),sun=tb.orig.norm([-.54,.81,.29]),farmap=5,max8=6,field=7,dem=8,bounds=tb.bounds,extent=tb.extent)
        U(self.resolve,mainPath=1,bounced=2,directOnly=0)
        U(self.grade,total=3)
        print('Adrar ready',self.device,w,h,flush=True)
    def render(self,f,n):
        ctx=self.ctx
        self.path.use();self.path.clear()
        ctx.disable(gl.DEPTH_TEST)
        ctx.enable(gl.BLEND);ctx.blend_func=(gl.ONE,gl.ONE)
        U(self.geom,count=n)
        for j in range(n):
            t=(f+((j+.5)/n-.5)*26./360.)/24.
            jitter=(tb.orig.sequence(j)+.5/n-.5,((j*73+.5)/n)%1.-.5)
            U(self.geom,**getscene(t),jitter=jitter,jseed=j,gain=1./n)
            self.scan.render(vertices=3)
            if j%16==15: ctx.finish()
        ctx.disable(gl.BLEND)
        self.hdr.use();self.rebuild.render(vertices=3)
        self.out.use();U(self.grade,tick=f);self.display.render(vertices=3)
        im=frame(ctx,self.out,self.w,self.h)
        counts={}
        if f in [0,12,24,32,39,55]:
            a,b=check4(self.raw[2]),check4(self.raw[3])
            assert a[3]==0 and b[3]>.99*self.w*self.h*n,(a,b)
            counts=dict(dem_hits=int(b[3]),step_exhaustions=int(a[3]),indirect_contacts=int(a[1]),ice_scatters=int(b[1]))
        return im,dict(frame=f,source_time=(582+f)/24,view=vals(getscene(f/24)),spp=n,**self.info,**counts)
