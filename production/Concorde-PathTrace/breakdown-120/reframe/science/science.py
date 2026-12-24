"""D10 orbit. Run from this folder through ../gpu.py. Original scene and shaders are read only."""
from pathlib import Path
import sys,math
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent
SRC=ROOT.parents[3]/'Concorde-Production/Atelier-001'
sys.path.insert(0,str(SRC))
import cine10 as cine
import numpy as np
from cine10 import V,gl
def transforms(rig,f=0):
 if not hasattr(rig,'original'):rig.original=rig.calc(13)
 return rig.original
def camera(pose,asp,jx=0.,jy=0.):
 az,el,roll,width,x,z,dist=pose
 m=cine.basis(az,el,roll);eye=V(x,-.074,z)+m[2]*dist
 v=np.eye(4);v[:3,:3]=m;v[:3,3]=-m@eye
 f=2*dist/width;near=.035;far=328.
 P=np.array([[f,0,-jx,0],[0,f*asp,-jy,0],[0,0,-(far+near)/(far-near),-2*far*near/(far-near)],[0,0,-1.,0.]])
 return (P@v).astype('f'),eye,m,f

from PIL import Image
import time,argparse,json,hashlib
from concurrent.futures import ThreadPoolExecutor
import stella
from bvh import perframe
from sampler import pattern,shutter
def digest(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
class View:
 def __init__(self,w):
  self.size=(w,round(w*1072/2560))
  self.scene=cine.Animated10(SRC/'D10-rig')
  r=self.scene
  assert len(r.parts)==805 and len(r.mesh)==1126392
  c=self.c=gl.create_standalone_context(require=430)
  print(c.info['GL_RENDERER'],self.size,flush=True)
  section=(ROOT/'section.glsl').read_text()
  g=stella.G.replace('void main(){',section+'\nvoid main(){').replace('positionId=vec4(', 'if(removed(oid,p))discard;gl_FragDepth=(1./gl_FragCoord.w-.035)/(328.-.035);positionId=vec4(')
  self.geom=c.program(vertex_shader=stella.VRT,fragment_shader=g)
  self.vao=c.vertex_array(self.geom,[(c.buffer(r.vertex),'3f 3f 3f 4f 1f','P','N','color','attr','obj')])
  sub=SRC/'D10-acceleration'
  self.tr=stella.alloc(c,1,transforms(r).transpose(0,2,1))
  self.bot=stella.alloc(c,2,np.load(sub/'trees.npy',mmap_mode='r'))
  self.geo=stella.alloc(c,3,np.load(sub/'points.npy',mmap_mode='r'))
  tags=[]
  for name in r.names:
   group=name.split('/')[0]
   kind=0
   if group=='Olympus':
    kind=1
    if any(q in name for q in ['compressor','combustion','turbine','carrier']):kind=2
    if 'fastener_ring' in name:kind=3
   if group=='Body' and '/frame' in name:kind=4
   if group=='Science':kind=5
   if group=='Wing':
    kind=6
    if any(q in name for q in ['spar','lattice','cap','jack']):kind=7
   if group=='Gear':kind=8
   if group=='Fin':kind=9
   tags.append(kind)
  self.tag=c.buffer(np.asarray(tags,'i4'));self.tag.bind_to_storage_buffer(6)
  self.bounds=np.load(sub/'bounds.npy');self.addr=stella.alloc(c,5,self.bounds)
  tlas=perframe(self.bounds,transforms(r))
  self.top=stella.alloc(c,4,tlas)
  self.g=[c.texture(self.size,4,dtype=x) for x in ('f4','f2','f2','f2')]
  self.gbuf=c.framebuffer(self.g,c.depth_renderbuffer(self.size))
  base=(SRC/'trace10.glsl').read_text(encoding='utf-8-sig').split('void main()')[0]
  assert base.count('if(x>.00045&&x<hit.dist)')==1
  base=base.replace('struct Hit {',section+'\nstruct Hit {').replace('if(x>.00045&&x<hit.dist)', 'if(x>.00045&&x<hit.dist&&!removed(id,o+rd*x))')
  self.rt=c.program(vertex_shader=cine.QUAD,fragment_shader=base+(ROOT/'science.glsl').read_text(encoding='utf8'))
  for j,key in enumerate(('positionId','refNormal','paintMat','features')):
   if key in self.rt:self.rt[key]=j
  if 'count' in self.rt:self.rt['count']=len(tlas)
  self.raster=c.vertex_array(self.rt,[])
  self.acc=c.texture(self.size,4,dtype='f4')
  self.acc.repeat_x=self.acc.repeat_y=False
  self.accum=c.framebuffer([self.acc])
  self.post=c.program(vertex_shader=cine.QUAD,fragment_shader=(ROOT/'finish4k.glsl').read_text(encoding='utf8'))
  self.post['hdr']=6;self.post['lightBleed']=7
  shape=(self.size[0]//2,self.size[1]//2)
  self.bleed=[]
  source=[self.acc]
  for step,count in [('STAGE_EXTRACT',1),('STAGE_H',3),('STAGE_V',1)]:
   body='#version 430\n#define '+step+' 1\n'+(ROOT/'halo4k.glsl').read_text()
   pd=c.program(vertex_shader=cine.QUAD,fragment_shader=body)
   for idx,key in enumerate(['sourceHDR','midPass','farPass']):
    if key in pd:pd[key]=idx
   if 'res' in pd:pd['res']=shape
   textures=[c.texture(shape,4,dtype='f2') for _ in range(count)]
   for q in textures:q.repeat_x=q.repeat_y=False
   self.bleed.append((pd,c.vertex_array(pd,[]),c.framebuffer(textures),source))
   source=textures
  self.halo=source[0]
  self.quad=c.vertex_array(self.post,[])
  self.out=c.framebuffer([c.texture(self.size,4)])
  self.rig0=None
 def draw(self,pose,reveal,n,span=(-9.09,-6.36),trace=True):
  w,h=self.size;c=self.c
  self.accum.use();self.accum.clear(0,0,0,0)
  k=0
  for p in [self.geom,self.rt]:
   p['reveal']=float(reveal)
   p['sliceX']=tuple(span)
  for j,(dt,jx,jy,ox,oy) in enumerate(pattern(n)):
   t=110.
   vp,eye,M,focal=camera(pose,w/h,jx*2/w,jy*2/h)
   tr=transforms(self.scene,t)
   if self.rig0 is None or not np.array_equal(tr,self.rig0):
    self.tr.write(np.ascontiguousarray(tr.transpose(0,2,1),'f'))
    self.top.write(perframe(self.bounds,tr).tobytes());self.rig0=tr
   self.gbuf.use();self.gbuf.clear(0,0,0,0,depth=1)
   c.enable_only(gl.DEPTH_TEST);cine.matrix(self.geom,'VP',vp)
   self.vao.render()
   self.accum.use()
   for i,x in enumerate(self.g):x.use(i)
   for key,val in dict(eye=tuple(eye),seed=j,samples=n,transport=int(trace),clock_=t,viewport=self.size,sun=tuple(cine.unit(V(-.31,.33,.84))),focal=float(focal),X=tuple(M[0]),Y=tuple(M[1]),Z=tuple(M[2])).items():
    if key in self.rt:self.rt[key]=val
   c.enable_only(gl.BLEND);c.blend_func=gl.ONE,gl.ONE
   self.raster.render(vertices=3)
  c.enable_only(0)
  for pd,blit,fb,source in self.bleed:
   fb.use()
   if 'k' in pd:pd['k']=1./n
   for j,tex in enumerate(source):tex.use(j)
   blit.render(vertices=3)
  self.out.use();self.acc.use(6);self.halo.use(7)
  for name,v in dict(scale=1./n,res=self.size,frame=float(k)).items():
   if name in self.post:self.post[name]=v
  self.quad.render(vertices=3)
  return Image.frombytes('RGB',self.size,self.out.read(components=3,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
 def idpass(self,pose,reveal,span):
  w,h=self.size;vp,_,_,_=camera(pose,w/h)
  c=self.c;self.gbuf.use();self.gbuf.clear(0,0,0,0,depth=1)
  self.geom['reveal']=float(reveal);self.geom['sliceX']=tuple(span)
  c.enable_only(gl.DEPTH_TEST);cine.matrix(self.geom,'VP',vp);self.vao.render()
  ids=np.frombuffer(self.gbuf.read(components=4,attachment=0,dtype='f4'),'<f4').reshape(h,w,4)[::-1,:,3].astype('i4')-1
  self.ids=ids
  return {self.scene.names[i]:int((ids==i).sum()) for i in range(344,354)}
wide=(8,15,0,8.5,-7.16,.615,16)
one=(8,11,0,5.80,-7.32,.545,12)
side=(-12,14,0,5.93,-7.32,.541,13)
macro=(0,6.,0,4.76,-7.53,.652,11.)
shots=[
 (wide,0,(-9.09,-6.36)),
 (wide,1,(-9.09,-6.36)),
 (one,0,(-9.09,-6.36)),
 (one,1,(-9.09,-6.36)),
 (side,0,(-9.09,-6.36)),
 (side,1,(-9.09,-6.36)),
 (macro,0,(-9.09,-6.36)),
 (macro,1,(-9.09,-6.36)),
]
def sheet(folder,keys,w=735,columns=2):
 h=round(w*1072/2560)
 out=Image.new('RGB',((w+4)*columns-4,(h+4)*math.ceil(len(keys)/columns)-4),'#182031')
 for i,k in enumerate(keys):
  with Image.open(folder/f'{k:02}.png') as im:out.paste(im.resize((w,h),Image.Resampling.LANCZOS),((w+4)*(i%columns),(h+4)*(i//columns)))
 out.save(folder/'sheet.jpg',quality=96,subsampling=0)
def draw(shots,name,width=1280,spp=12,indices=None):
 target=ROOT/name
 target.mkdir(exist_ok=True)
 scene=View(width)
 print('max distance from neutral',np.abs(transforms(scene.scene)-np.eye(4)[None,:,:]).max())
 keys=indices or list(range(len(shots)))
 for i in keys:
  pose,r,span=shots[i]
  tic=time.perf_counter()
  im=scene.draw(pose,r,spp,span)
  im.save(target/f'{i:02}.png',compress_level=2)
  vis=scene.idpass(pose,r,span)
  print(i,round(time.perf_counter()-tic,2),[vis[a] for a in vis],flush=True)
  (target/f'{i:02}.json').write_text(json.dumps(dict(visible=vis,pose=pose,reveal=r,span=span,spp=spp,width=width,sha256=digest(target/f'{i:02}.png')),indent=2))
 sheet(target,keys)
if __name__=='__main__':draw(shots,'pilot')


