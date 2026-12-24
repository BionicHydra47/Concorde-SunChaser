"""D10 blueprint reveal and interior. Run from this folder through ../gpu.py. Original scene and shaders are read only."""
from move import *
from pattern import pattern
from PIL import Image
import subprocess
import time,argparse,json,hashlib
from concurrent.futures import ThreadPoolExecutor
import stella
from bvh import perframe
TAKES=[0,4,9,15,21,26,31,38,46,55,60,66,72,79,87,95,103,112,115,118,119,124,130,136,143,149,156,162,170,177]
SRCKEY=['pattern.py','match.py','move.py','render.py','studio.glsl','blue.glsl','grade.glsl','halo.glsl']
def digest(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def version():
 return {Path(p).name:digest(p) for p in [*[ROOT/x for x in SRCKEY],SRC/'trace10.glsl',SRC/'stella.py',SRC/'cine10.py',SRC/'D10-rig/mesh.npy',SRC/'D10-rig/rig.json',SRC/'layout4.py',SRC/'motion5.py',SRC/'motion6.py',SRC/'stage4.py',SRC/'bvh.py',*[SRC/'D10-acceleration'/x for x in ('trees.npy','bounds.npy','points.npy')]]}
class View:
 def __init__(self,w):
  self.size=(w,round(w*1072/2560))
  self.scene=cine.Animated10(SRC/'D10-rig')
  r=self.scene
  assert len(r.parts)==805 and len(r.mesh)==1126392
  c=self.c=gl.create_standalone_context(require=430)
  print(c.info['GL_RENDERER'],self.size,flush=True)
  self.geom=c.program(vertex_shader=stella.VRT,fragment_shader=stella.G.replace('positionId=vec4(', 'gl_FragDepth=(1./gl_FragCoord.w-.035)/(328.-.035);positionId=vec4('))
  self.buff=c.buffer(r.vertex)
  self.vao=c.vertex_array(self.geom,[(self.buff,'3f 3f 3f 4f 1f','P','N','color','attr','obj')])
  sub=SRC/'D10-acceleration'
  self.tr=stella.alloc(c,1,transforms(r).transpose(0,2,1))
  self.bot=stella.alloc(c,2,np.load(sub/'trees.npy',mmap_mode='r'))
  self.geo=stella.alloc(c,3,np.load(sub/'points.npy',mmap_mode='r'))
  tags=[];details=[];anatomy=[]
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
   elem=name.split('/')[-1];d=0
   if group=='Body':
    d=1 if elem.startswith('frame') else 2 if elem.startswith(('stringer','conduit','coupling')) else 3 if elem.startswith('rack') else 4 if elem.startswith('deck') else 5
   if group=='Wing' and kind==7:d=6
   if group=='Olympus' and kind in (2,3):d=7
   if group=='Science':d=8
   details.append(d)
   if d in (1,2,3,6,7,8) or kind==8:anatomy.append(len(tags)-1)
  dimensions=np.zeros((len(r.parts),2,4),'f')
  for k,part in enumerate(r.parts):
   lo,hi=np.asarray(part['bounds'])
   dimensions[k,0,:3]=(lo+hi)*.5
   dimensions[k,1,:3]=(hi-lo)*.5
  self.dim=c.buffer(dimensions);self.dim.bind_to_storage_buffer(0)
  self.details=c.buffer(np.asarray(details,'i4'));self.details.bind_to_storage_buffer(7)
  # The X-ray image uses the same transforms and perspective, drawing only interior geometry.
  self.ins=c.program(vertex_shader=stella.VRT,fragment_shader="""#version 430
flat in int oid;
layout(location=0) out float id;
void main(){id=float(oid+1);}
""")
  idx=np.concatenate([np.arange(r.parts[k]['start']*3,(r.parts[k]['start']+r.parts[k]['n'])*3,dtype=np.uint32) for k in anatomy])
  self.inner=c.vertex_array(self.ins,[(self.buff,'3f 40x 1f','P','obj')],index_buffer=c.buffer(idx))
  self.insids=c.texture(self.size,1,dtype='f2')
  self.insbuf=c.framebuffer([self.insids],c.depth_renderbuffer(self.size))
  self.tag=c.buffer(np.asarray(tags,'i4'));self.tag.bind_to_storage_buffer(6)
  self.bounds=np.load(sub/'bounds.npy');self.addr=stella.alloc(c,5,self.bounds)
  tlas=perframe(self.bounds,transforms(r))
  self.top=stella.alloc(c,4,tlas)
  self.g=[c.texture(self.size,4,dtype=x) for x in ('f4','f2','f2','f2')]
  self.gbuf=c.framebuffer(self.g,c.depth_renderbuffer(self.size))
  base=(SRC/'trace10.glsl').read_text(encoding='utf-8-sig').split('void main()')[0]
  src=(ROOT/'studio.glsl').read_text(encoding='utf8')
  assert src.count('void main()')==1
  src=src.replace('void main()','void lit()')
  self.rt=c.program(vertex_shader=cine.QUAD,fragment_shader=base+src+'\n'+(ROOT/'blue.glsl').read_text(encoding='utf8'))
  self.rt['inside']=5
  for j,key in enumerate(('positionId','refNormal','paintMat','features')):
   if key in self.rt:self.rt[key]=j
  if 'count' in self.rt:self.rt['count']=len(tlas)
  self.raster=c.vertex_array(self.rt,[])
  self.acc=c.texture(self.size,4,dtype='f4')
  self.acc.repeat_x=self.acc.repeat_y=False
  self.accum=c.framebuffer([self.acc])
  self.post=c.program(vertex_shader=cine.QUAD,fragment_shader=(ROOT/'grade.glsl').read_text(encoding='utf8'))
  self.post['hdr']=6;self.post['lightBleed']=7
  shape=(self.size[0]//2,self.size[1]//2)
  self.bleed=[]
  source=[self.acc]
  for step,count in [('STAGE_EXTRACT',1),('STAGE_H',3),('STAGE_V',1)]:
   body='#version 430\n#define '+step+' 1\n'+(ROOT/'halo.glsl').read_text()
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
 def draw(self,k,n,trace=True):
  w,h=self.size;c=self.c
  self.accum.use();self.accum.clear(0,0,0,0)
  # Short exposures for the tight passage, broader exposure only for the slow overview.
  exposure=shutter(k)
  for j,(dt,jx,jy,ox,oy) in enumerate(pattern(n)):
   t=float(k)+dt*exposure
   vp,eye,M,focal=camera(t,w/h,jx*2/w,jy*2/h,.045*ox,.045*oy)
   tr=transforms(self.scene,t)
   if self.rig0 is None or not np.array_equal(tr,self.rig0):
    self.tr.write(np.ascontiguousarray(tr.transpose(0,2,1),'f'))
    self.top.write(perframe(self.bounds,tr).tobytes());self.rig0=tr
   if k<31:
    self.insbuf.use();self.insbuf.clear(0,0,0,0,depth=1)
    c.enable_only(gl.DEPTH_TEST);cine.matrix(self.ins,'VP',vp)
    self.inner.render()
   self.gbuf.use();self.gbuf.clear(0,0,0,0,depth=1)
   c.enable_only(gl.DEPTH_TEST);cine.matrix(self.geom,'VP',vp)
   self.vao.render()
   self.accum.use()
   for i,x in enumerate(self.g):x.use(i)
   self.insids.use(5)
   for key,val in dict(eye=tuple(eye),seed=j,samples=n,transport=int(trace),clock_=t-119.,frameNo=t,viewport=self.size,sun=tuple(cine.unit(V(-.31,.33,.84))),focal=float(focal),X=tuple(M[0]),Y=tuple(M[1]),Z=tuple(M[2])).items():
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
  for name,v in dict(scale=1./n,res=self.size,frame=float(k-119)).items():
   if name in self.post:self.post[name]=v
  self.quad.render(vertices=3)
  return Image.frombytes('RGB',self.size,self.out.read(components=3,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
def contact(folder,indices,path,cols=5,pw=394):
 ph=round(pw*1072/2560)
 out=Image.new('RGB',((pw+2)*cols-2,(ph+2)*math.ceil(len(indices)/cols)-2),'#11141a')
 for i,k in enumerate(indices):
  with Image.open(folder/f'{k:04}.png') as im:out.paste(im.resize((pw,ph),Image.Resampling.LANCZOS),((i%cols)*(pw+2),(i//cols)*(ph+2)))
 out.save(path,quality=95,subsampling=0)
def output(folder,im,k,n,sec):
 path=folder/f'{k:04}.png';sig=folder/'receipts'/f'{k:04}.json'
 im.save(path,compress_level=2)
 sig.write_text(json.dumps(dict(k=k,spp=n,seconds=round(sec,4),png=digest(path),rgb=hashlib.sha256(im.tobytes()).hexdigest())),encoding='utf8')
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('--target',default='preview');p.add_argument('--width',type=int,default=960)
 p.add_argument('--no-trace',action='store_true')
 p.add_argument('--frames',nargs='+',type=int);p.add_argument('--taps',type=int)
 p.add_argument('--first',type=int,default=0);p.add_argument('--stop',type=int,default=178)
 a=p.parse_args()
 final=a.target=='final4k'
 if final:assert a.width==3840 and not a.no_trace and a.taps is None
 folder=(ROOT/a.target).resolve()
 assert folder.parent==ROOT
 folder.mkdir(exist_ok=True)
 (folder/'receipts').mkdir(exist_ok=True)
 release=folder/'version.json'
 flags=dict(versions=version(),width=a.width,trace=not a.no_trace,samples=a.taps)
 if release.exists():assert json.loads(release.read_text())==flags,'Use a new folder for a different version.'
 else:release.write_text(json.dumps(flags,indent=1))
 indices=a.frames or (list(range(a.first,a.stop)) if final else TAKES)
 t0=time.perf_counter()
 scene=View(a.width)
 with ThreadPoolExecutor(max_workers=3) as workers:
  jobs=[]
  for k in indices:
   if (ROOT/'STOP').exists():break
   assert 0<=k<178
   name=folder/f'{k:04}.png';proof=folder/'receipts'/f'{k:04}.json'
   if proof.exists() and name.exists() and digest(name)==json.loads(proof.read_text())['png']:continue
   t=time.perf_counter()
   n=a.taps or (taps(k) if final or a.width==3840 else 2)
   img=scene.draw(k,n,not a.no_trace)
   sec=time.perf_counter()-t
   jobs.append(workers.submit(output,folder,img,k,n,sec))
   if len(jobs)>4:jobs.pop(0).result()
   if k%3==0 or not final:print(k,n,round(sec,3),round(time.perf_counter()-t0,2),flush=True)
  for job in jobs:job.result()
 if not final:contact(folder,indices,ROOT/f'{folder.name}.jpg')
 print('finished',round(time.perf_counter()-t0,2),flush=True)
 if a.target=='lookB' and not (ROOT/'STOP').exists():
  # The preview run covers a contact sheet, then a separate diagnostic pass
  # at final sensor resolution. This subprocess stays under the same GPU lock.
  scene.c.release()
  import gc
  del scene;gc.collect()
  subprocess.run([sys.executable,'-B',str(ROOT/'render.py'),'--target','sensorB','--width','3840',
                  '--frames','0','8','27','48','66','84','105','118','119','133','145','152','168','177'],check=True)

