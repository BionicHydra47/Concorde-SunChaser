"""Re-expose the film and matching print with new 4K photographic inputs.
Run with python -B ../gpu.py python -B film.py strip --keys 0,8,..."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import sys,hashlib,os,time,struct,json,argparse,subprocess
sys.dont_write_bytecode=True
import numpy as np
from PIL import Image
from stock import film_objects,print_objects,HOME,sh
import geometry as geo,measure
sys.path.insert(0,str(sh.ENGINE/'runtime'))
import moderngl
W,H=3840,1608
SCALE=W/2560
SRC=HOME.parents[1]/'vnext/release-vnext04/phase2/film/proof'
SUN=HOME.parent/'sun'
CLEAN=SUN/'clean'
PORT=HOME.parent/'port/final4k/0237.png'
OUT={'strip':HOME/'strip4k','print':HOME/'print4k'}
# Normalized sensor coordinates use the original 2560 virtual units, *not* the raster.
entry=np.array([1282.7808,541.92047,119.60351135959345])
head=np.array([1698.,388.381384835,298.])
advance=np.array([-.294200470063,.076756087226,.008405727716])
target=np.array([1033.,413.,317.])
bbox=np.array([1347.57115184,329.83214737,2225.12012792,775.23536229])
axis=np.array([1561.41836618,653.71982264])-head[:2]
axis/=np.linalg.norm(axis)
def digest(p):
 with Path(p).open('rb') as src:return hashlib.file_digest(src,'sha256').hexdigest()
def record(p,data):
 assert Path(p).resolve().is_relative_to(HOME)
 Path(p).write_text(json.dumps(data,ensure_ascii=False,default=lambda x:x.tolist(),indent=1,allow_nan=False),encoding='utf8')
def metadata(v):
 return dict(camera=dict(moonXY=v[:2],radius=v[2]),plane_bbox=bbox)
def params(kind):
 if kind=='strip':
  return geo.frame_motion(metadata(head),metadata(head+advance),entry)
 return geo.print_motion(metadata(target))
def substitute(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b)
def shader(kind):
 if kind=='print':
  s=(SRC/'print-active.glsl').read_text(encoding='utf-8-sig')
  # Reduce shutter, keep enough lens samples for 4k. Stop before the original blackout.
  s=substitute(s,'c*=1.-ss(91.,109.,tick);','// Hold the developed paper through the last frame.')
  s=substitute(s,'float tau=.84*','float tau=.62*')
  s=substitute(s,'21:7','27:7')
  s=substitute(s,'box(printLocal,vec2(.215,span.y*.5),.00008)','box(printLocal,vec2(.215,span.y*.5),.00008*develop)')
  s=substitute(s,'-1.)*.013*detail','-1.)*.0075*detail')
  s=substitute(s,'softness+.17','max(0.,softness-.16)')
  s=substitute(s,'float softness=.14+','float softness=.04+')
  s=substitute(s,'textureLod(wood,bg,1.0+softness)','textureLod(wood,bg,.36+softness)')
  s=substitute(s,'textureLod(paper,p0,softness+1.)','textureLod(paper,p0,softness+.26)')
  # Retain shadows under the tape and the slight specular boundary of glossy stock.
  s=substitute(s,'c=mix(c,vec3(.85,.779,.561)*(.76+.28*fibre),.69*develop*(1.-ss(-px,px,tape)));','''c*=1.-.15*develop*exp(-max(.0,tape)*770.);
 c=mix(c,vec3(.83,.77,.59)*(.78+.21*fibre),.62*develop*(1.-ss(-px,px,tape)));
 c+=vec3(.075,.064,.044)*exp(-abs(tape)*1150.)*develop;''')
  return s
 s=(SRC/'landing-active.glsl').read_text(encoding='utf-8-sig')
 # Carry the same aperture into the film transport. Blend to the original
 # transport formula smoothly, without the former F1219/F1220 shader swap.
 # Match zero initial radial speed at the port and the carrier's analytic
 # first derivative at t=24. The original switch caused a brief zoom reversal.
 i=s.index('  float atJoin=');j=s.index('  tracing=width*rho;',i)
 s=s[:i]+'''  float u=clamp((t-2.)/22.,0.,1.);
  float rho=.14375+(.09488289919212077-.14375)*u*u*(.78185770870768+.21814229129232*u);
  tracing=t<24.?width*rho:mix(.722*portHole.z/2560.,tracing,soft(1.,28.,t));
 '''+s[j+len('  tracing=width*rho;'):]
 s=substitute(s,'col=mix(col,printCurve,filterWeight);','col=mix(col,printCurve,min(filterWeight,1.)*(1.-soft(12.,25.,tick)));')
 s=substitute(s,'mix(.009,.019,ss(2.,19.,tick))','mix(.006,.011,ss(2.,19.,tick))')
 s=substitute(s,'17:7','23:9')
 s=substitute(s,'float tau=2.*(float(i)+.5)/float(bins)-1.;','float tau=.70*(2.*(float(i)+.5)/float(bins)-1.);')
 s=substitute(s,'zblur*2.13','zblur*1.28')
 s=substitute(s,'max(.55,log2(256.*width*34./dim.x)-.27)','max(.0,log2(256.*width*34./dim.x)-.50)')
 s=substitute(s,'float scratch=.072','float scratch=.052')
 s=substitute(s,'uniform sampler2D airFrame,airWide,radial;','uniform sampler2D airFrame,airWide,solar8k;')
 s=substitute(s,'vec3 primary=textureLod(airFrame,pixel/dim,mip).rgb;',
              '''vec3 primary=textureLod(airFrame,pixel/dim,mip).rgb;
 if(tick<224.) {
  vec3 solarFine=textureLod(solar8k,pixel/dim,max(0.,mip+.52)).rgb;
  primary=mix(solarFine,primary,ss(211.,224.,tick));
 }''')
 # Fine irregularity and reflected silver along the base.
 s=substitute(s,'base+=vec3(.104,.104,.097)*exp(-abs(bound)*391.);','''base+=vec3(.132,.127,.119)*exp(-abs(bound)*440.);
 base+=vec3(.091,.074,.052)*exp(-abs(hbox-.0016)*710.)*.8;
 base+=vec3(.018,.016,.014)*(1.-ss(0.,.032,abs(fp.y-.313)));''')
 return s
def read_rgb(path,size):
 path=Path(path)
 with path.open('rb') as handle:data=handle.read(26)
 assert struct.unpack('>IIBB',data[16:26])==(*size,8,2),path
 im=Image.open(path);im.load(); assert im.mode=='RGB'
 return im
def bind_images(kind,p):
 if kind=='strip':
  img=film_objects()
  inputs=[CLEAN/'F1440.png',CLEAN/'F1440-clean-wide.png',CLEAN/'F1440-wide.png']
  primary,wide,full=inputs
  for path in inputs:
   data=json.loads(path.with_suffix('.json').read_text('utf8'))
   assert digest(path)==data['sha256'],path
   assert data['steps']>=320 and data['parts']>=16
  with full.open('rb') as fd:assert struct.unpack('>IIBB',fd.read(26)[16:])==(7680,3216,16,2)
  img['airFrame']=read_rgb(primary,(W,H));img['airWide']=read_rgb(wide,(W,W));img['solar8k']=full
  scene=measure.disk(np.asarray(img['airFrame']),head,10.)
  assert np.linalg.norm(scene['center_radius']-head)<2,scene
  opts=dict(moonPixel=tuple(head[:2]*SCALE),moonRadius=float(head[2]*SCALE),filmAnchor=tuple(p['anchor']),beadAxis=tuple(axis),padTop=float((W-H)/2),endWidth=float(p['wf']),portHole=tuple(entry))
 else:
  img=print_objects()
  inputs=[SUN/'final4k/0263.png']
  img['shot']=read_rgb(inputs[0],(W,H))
  opts={}
 return img,opts,{str(x.relative_to(HOME.parent)):digest(x) for x in inputs}
def upload(ctx,image,i,repeat):
 if isinstance(image,Path):
  t=ctx.texture((2*W,2*H),3,dtype='f2')
  cmd=['ffmpeg','-v','error','-threads','1','-i',str(image),'-frames:v','1','-filter_threads','1','-pix_fmt','rgb48le','-f','rawvideo','pipe:1']
  with subprocess.Popen(cmd,stdout=subprocess.PIPE) as fd:
   for y in range(0,H*2,96):
    rows=min(H*2-y,96)
    raw=fd.stdout.read(rows*W*12)
    data=np.frombuffer(raw,dtype='<u2').reshape(rows,W*2,3)
    t.write((data.astype('f4')/65535.).astype('f2').tobytes(),viewport=(0,y,2*W,rows),alignment=1)
   assert not fd.stdout.read(1) and fd.wait()==0
 else:t=ctx.texture(image.size,len(image.getbands()),image.tobytes(),alignment=1)
 t.build_mipmaps()
 t.repeat_x=t.repeat_y=repeat
 t.filter=(moderngl.LINEAR_MIPMAP_LINEAR,moderngl.LINEAR)
 t.use(i)
 return t
def save(out,index,a,meta):
 file=out/('%04d.png'%index)
 stage=file.with_suffix('.part')
 assert a.size==W*H*3 and a.dtype==np.uint8
 Image.fromarray(a).save(stage,format='PNG',compress_level=2)
 b=read_rgb(stage,(W,H)).tobytes()
 assert b==a.tobytes()
 stage.replace(file)
 row={**meta,'idx':index,'sha256':digest(file),'rgb_sha256':hashlib.sha256(b).hexdigest()}
 record(out/'info'/('%04d.json'%index),row)
 return row
def render(kind,idx,folder):
 started=time.monotonic()
 out=(HOME/folder if folder else OUT[kind]).resolve()
 assert out.is_relative_to(HOME)
 out.mkdir(exist_ok=True);(out/'info').mkdir(exist_ok=True)
 p=params(kind);img,opts,inputs=bind_images(kind,p)
 glsl=shader(kind)
 src_sha=hashlib.sha256(glsl.encode()).hexdigest()
 (out/'active.glsl').write_text(glsl,encoding='utf8')
 trace_sha=digest(HOME/'stock.py')
 ctx=moderngl.create_standalone_context(require=430)
 fb=ctx.simple_framebuffer((W,H),components=4)
 pg=ctx.program(vertex_shader=sh.VERTEX.read_text('utf-8-sig'),fragment_shader=glsl)
 vao=ctx.vertex_array(pg,[])
 tx=[]
 for i,(k,pic) in enumerate(img.items()):
  if k in pg:tx.append(upload(ctx,pic,i,k=='grain'));pg[k].value=i
 for key,value in opts.items():
  if key in pg:pg[key].value=value
 pg['dim'].value=(W,H)
 print(kind,ctx.info['GL_RENDERER'],inputs,flush=True)
 pose=geo.strip_path if kind=='strip' else geo.print_path
 counts=[]
 with ThreadPoolExecutor(2) as pool:
  pending=[]
  for j in idx:
   meta=dict(size=[W,H],kind=kind,shader=src_sha,stock=trace_sha,inputs=inputs,gpu=ctx.info['GL_RENDERER'])
   t=j+2. if kind=='strip' else float(j)
   pg['tick'].value=t
   shutter=[pose(0. if t==0 else t+ds,p) for ds in geo.SHUTTER]
   for ii,k in enumerate(('view','detail')):pg[k].write(np.asarray([v[ii] for v in shutter],dtype='f4').tobytes())
   meta['pose']=shutter[1]
   target=out/('%04d.png'%j)
   if target.exists():
    old=json.loads((out/'info'/('%04d.json'%j)).read_text('utf8'))
    assert old['shader']==src_sha and old['stock']==trace_sha and old['inputs']==inputs and digest(target)==old['sha256'] and np.allclose(old['pose'],shutter[1])
    continue
   fb.use();vao.render(vertices=3)
   rgba=np.frombuffer(fb.read(components=4,alignment=1),dtype='u1').reshape(H,W,4)[::-1]
   assert np.min(rgba[:,:,3])==255,('outside aperture',j)
   x=rgba[:,:,:3].copy()
   if kind=='print' and not j:assert x.tobytes()==img['shot'].tobytes()
   if kind=='strip' and j in (0,234):
    guess=[*entry[:2],368] if j==0 else list(head)
    fit=measure.disk(x,guess,16.)
    assert np.linalg.norm(fit['center_radius'][:2]-guess[:2])<1.1 and abs(fit['center_radius'][2]-guess[2])<3.5,(j,fit)
    meta['limb_3840']=(fit['center_radius']*SCALE).tolist()
    print('limb',meta['limb_3840'],flush=True)
   pending.append(pool.submit(save,out,j,x,meta))
   if len(pending)>3:counts.append(pending.pop(0).result())
   if j%24==0:print('frame',j,'wall',round(time.monotonic()-started,2),flush=True)
  counts.extend(k.result() for k in pending)
 for obj in [vao,pg,*tx,fb,ctx]:obj.release()
 print('completed',kind,len(counts),round(time.monotonic()-started,3),'s')
def setup():
 for kind in ['strip','print']:
  p=params(kind)
  if kind=='strip':
   s=geo.strip_proof(p); print(s['cut_center_px'],s['cut_radius_px'],s['terminal_gate_width'])
  else:
   s=geo.print_proof(p);print(s['min_margin_px'])
  print(kind,len(shader(kind)))
if __name__=='__main__':
 a=argparse.ArgumentParser()
 a.add_argument('stage',choices=['strip','print','setup'])
 a.add_argument('--folder');a.add_argument('--keys')
 a.add_argument('--start',type=int,default=0);a.add_argument('--stop',type=int,default=None)
 args=a.parse_args()
 if args.stage=='setup':setup()
 else:
  n=235 if args.stage=='strip' else 91
  seq=[int(v) for v in args.keys.split(',')] if args.keys else list(range(args.start,args.stop or n))
  assert min(seq)>=0 and max(seq)<n
  render(args.stage,seq,args.folder)
