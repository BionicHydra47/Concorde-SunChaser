"""Concorde / afterburner pass reveal; no writes outside this folder."""
import sys, os, argparse, pathlib, math, json, hashlib, time, csv
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw
sys.dont_write_bytecode=True
D=Path(__file__).resolve().parent
PT=D.parents[1]
S=PT/'vnext/finish/ignition'
NATIVE=PT/'breakdown/native'
sys.path.insert(0,str(S))
import match as m
assert m.R==S and Path(m.burnE.__file__).parent==S
def digest(f):
 with f.open('rb') as a:return hashlib.file_digest(a,'sha256').hexdigest()
def write(f,d):
 f.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
def shaders():
 source=(S/'follow/shader.glsl').read_text('utf8')
 ref=json.loads((S/'follow/F0461.json').read_text())
 assert m.sha(source.encode())==ref['compute_sha256'] and m.sha(m.burnE.lens.encode())==ref['grade_sha256']
 stem=source.replace('#define LEAF 10\n#define PROOF 1\n\n','')
 assert stem==m.accelerator.faster(m.engine_shader())
 cs=stem.replace('void main(){',(D/'surface.glsl').read_text('utf8')+'\nvoid main(){')
 cs=cs.replace('vec4 audit=vec4(0.);','vec4 audit=vec4(0.); vec3 wire=vec3(.028,.055,.079);')
 cs=cs.replace('vec3 from=p+.00022*ng+.00004*n;','''if(depth==0){
    wire=study(tr,bary,d,ng,n,p,t);
    if(bounces<1)break;
   }
   vec3 from=p+.00022*ng+.00004*n;''')
 cs=cs.replace('imageLoad(counts,px))+audit','imageLoad(counts,px))+vec4(wire,0.)/float(spp)')
 pre=m.burnE.lens.split('void main(){')[0]
 # Duplicate just the gas integration for a deterministic grid display.
 gas=pre[pre.index('vec3 exhaust('):].replace('vec3 exhaust(', 'vec3 studyGas(')
 gas=gas.replace('float stepJit=.3+.4*grain(gl_FragCoord.xy);','float stepJit=.5;')
 gas=gas.replace('(tz-tx)/18.;','(tz-tx)/54.;').replace('i<18;i++','i<54;i++')
 assert 'stepJit=.5;' in gas and 'i<54' in gas and 'tx)/54.' in gas
 fs=pre+gas+(D/'layers.glsl').read_text('utf8')
 assert 'wire=study' in cs and 'vec4(wire' in cs and 'vec3 glow=exhaust' in fs
 return cs,fs,ref
def u(t):return min(1.,max(0.,t))
def ease(t):x=u(t);return x*x*(3.-2.*x)
def source_time(t):
 # ignition keys: output 53 -> F443, 59 -> F446, 124 -> F473.
 if t<53:return 0.
 if t<=59:return .5*(t-53.)
 if t>=124:return t-94.
 # Hermite segment keeps original strike speed at handoff.
 s=(t-59)/65.
 return 3.+27*(3*s*s-2*s**3)+65*(.5*s*(1.-s)**2+s*s*(s-1.))
def pose(t):
 k=source_time(t)
 if k>40:
  return m.setup_pose(m.burnE.shot('strike',k-41.))
 a=m.setup_pose(m.burnE.shot('ignition',k))
 if t>=53:return a
 p=u(t/53.)
 v=.19*p+.81*ease(p)
 def lerp(x,y):return np.array(x)*(1-v)+np.array(y)*v
 cam=lerp([-21.23,-6.97,-1.01],[-22.63,-5.92,-1.33])+np.array([.025,.40,-.57])*math.sin(v*math.pi)
 target=lerp([-20.02,-5.603,-1.5],[-19.9,-5.19,-1.48])
 roll=lerp(-.335,.066)
 a.update(m.burnE.look(cam,target,lerp(.487,.396),roll,2.34*ease((p-.81)/.19),0.))
 a.update(power=float(a['power'])*ease((t-50)/3))
 return a
def camera_check():
 for t in range(178):
  p=pose(t)
  ax=np.stack([p['right'],p['up'],p['fw']])
  assert np.max(np.abs(ax@ax.T-np.eye(3)))<1.e-5
 assert abs(source_time(59)-3)<1.e-5 and source_time(124)==30 and source_time(177)==83
 assert min(np.diff([source_time(x) for x in np.arange(53,124,.25)]))>0.
 assert all(pose(k)['power']==0 for k in range(51))
 assert pose(65)['power']>.8
def init(w):
 cs,fs,ref=shaders()
 v,cache,proof=m.geometry(True)
 assert m.sha(np.ascontiguousarray(v[:,:,:13]))==ref['geometry_sha256']
 m.accelerator.cached=cache
 old=m.flight_pt.build_bvh;m.flight_pt.build_bvh=m.accelerator.construct
 try:r=m.Render((w,w*67//160),True,2048 if w==2560 else 640,mesh=v,shader=cs)
 finally:m.flight_pt.build_bvh=old
 tbl=m.pathnets()
 assert m.sha(tbl)==ref['net_sha256']
 r.table=r.ctx.buffer(tbl);r.table.bind_to_storage_buffer(3)
 r.stat.use(7);r.proof=False
 return r,fs
def render(r,fs,i,spp):
 def get(t):
  a=pose(t)
  a.update(design=7)
  return a
 n=spp if i>=21 else min(spp,32)
 depth=6 if i>=21 else 0
 im,rep=r.render(get,i,n,depth,.34,m.burnE.SKY,fs,orb=False)
 info={s:rep[s] for s in ['camera','geometry_sha256','compute_sha256','grade_sha256','sky_sha256','spp','shutter_frames','max_secondary','nonfinite','wall_s','triangles','environment_size']}
 info['source_pose']=443+source_time(i) if i>=53 else None
 if i>=119:
  prev=read_native(i,im.width)[0]
  info['handoff_mean_abs']=round(float(np.mean(np.abs(np.asarray(im,dtype='int16')-np.asarray(prev)))),4)
  blend=ease((i-119)/5)
  im=Image.blend(im,prev,blend);info['original_blend']=blend
 info['method']='matched primary surface wire' if not depth else 'matched path shader and aperture-clipped gas'
 return im,info
def hashes():
 with (PT/'vnext/release-vnext04/delivery/per-frame.csv').open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
REF=hashes()
def read_native(i,width=2560):
 k=i+349
 p=NATIVE/f'{k:04}.png'
 with Image.open(p) as f:im=f.convert('RGB')
 sig=m.sha(im.tobytes())
 assert sig==REF[k]['canonical_rgb24_sha256'],(k,sig)
 if width<2560:im=im.resize((width,width*67//160),Image.Resampling.LANCZOS)
 return im,dict(source_pose=k,method='VNext04 native RGB',canonical=sig)
def output(dest,k,im,info,revision):
 p=dest/f'{k:04}.png'
 tmp=p.with_suffix('.render')
 im.save(tmp,'PNG',compress_level=2)
 tmp.replace(p)
 info.update(index=k,file_sha256=digest(p),revision=revision)
 write(dest/f'{k:04}.json',info)
def board(dest,idx,outname,width=480,cols=4):
 h=round(width*67/160)
 panel=Image.new('RGB',(width*cols,(h+24)*math.ceil(len(idx)/cols)),(9,16,24))
 d=ImageDraw.Draw(panel)
 for j,i in enumerate(idx):
  p=dest/f'{i:04}.png'
  with Image.open(p) as im:
   x=j%cols*width;y=j//cols*(h+24)
   panel.paste(im.resize((width,h),Image.Resampling.LANCZOS),(x,y))
   d.text((x+8,y+h+4),f'{i:03}   {i/24:05.2f}s',fill=(235,221,199))
 panel.save(D/outname,quality=94,subsampling=0)
def main():
 p=argparse.ArgumentParser()
 p.add_argument('--dest',default='pilot')
 p.add_argument('--width',default=800,type=int)
 p.add_argument('--spp',default=12,type=int)
 p.add_argument('--first',default=0,type=int)
 p.add_argument('--stop',default=178,type=int)
 p.add_argument('--frames',default='')
 p.add_argument('--preflight',action='store_true')
 p.add_argument('--native-only',action='store_true')
 args=p.parse_args()
 camera_check();shaders()
 if args.preflight:print('Camera, engine source and shader verified.');return
 dest=(D/args.dest).resolve()
 assert dest.is_relative_to(D) and dest!=D
 dest.mkdir(exist_ok=True,parents=True)
 assert args.width%160==0 and 1<=args.spp<=256
 full=args.width==2560
 ids=[0,7,14,22,30,39,46,53,58,59,63,69,78,85,91,96,101,106,111,117,123,127,133,136,141,149,161,177]
 wanted=list(range(args.first,args.stop)) if full else ids
 if args.frames:wanted=list(map(int,args.frames.split(',')))
 if args.native_only:wanted=[i for i in wanted if i>=124]
 revision=m.sha((''.join(digest(D/q) for q in ('ignition.py','surface.glsl','layers.glsl'))+f'{args.width}-{args.spp}').encode())
 def ready(i):
  f=dest/f'{i:04}.json';p=dest/f'{i:04}.png'
  if not f.exists() or not p.exists():return False
  data=json.loads(f.read_text('utf8'))
  return data['file_sha256']==digest(p) and (data['revision']==revision or (full and i>=124 and data.get('canonical')))
 jobs=[i for i in wanted if not ready(i)]
 r=None
 if any(i<124 for i in jobs):
  r,fs=init(args.width)
 with ThreadPoolExecutor(2) as workers:
  rest=[]
  for i in jobs:
   if (D/'STOP').exists() or (D.parent/'STOP').exists():break
   if i>=124:im,info=read_native(i,args.width)
   else:im,info=render(r,fs,i,args.spp)
   rest.append(workers.submit(output,dest,i,im,info,revision))
   if len(rest)>3:rest.pop(0).result()
   if i%8==0 or not full:print(i,info.get('wall_s','native'),info.get('handoff_mean_abs',''),flush=True)
  for task in rest:task.result()
 if r:r.ctx.release()
 if all((dest/f'{i:04}.png').exists() for i in ids):board(dest,ids,args.dest+'.jpg')
if __name__=='__main__':main()
