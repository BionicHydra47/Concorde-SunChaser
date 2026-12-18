"""Concorde VNext04 Phase 2. Full native strip and print, after sealed Step 1 only.
This script cannot render or modify any Phase 1 branch, nor deliver a movie.
Use --preflight for CPU source/path validation before Step 1 finishes.
"""
from pathlib import Path
import sys, time, json, hashlib, argparse, shutil, struct
from concurrent.futures import ThreadPoolExecutor
sys.dont_write_bytecode=True
import numpy as np
from PIL import Image
from sampling import improve
OUT=Path(__file__).resolve().parent
assert OUT==(Path(__file__).resolve().parents[5] / 'Concorde-PathTrace/vnext/release-vnext04/phase2/film')
P2=OUT.parent
RELEASE=P2.parent
CAM=P2/'vfx-final'
FR=OUT/'frames'
PROOF=OUT/'proof'
BASE=RELEASE/'film'/'phase1-b2'
CODE=RELEASE/'film'/'src'
LANDING=RELEASE/'phase1p6-optics-abc'/'B-portal'/'landing'
NEAR_SHADER=RELEASE/'vfx'/'phase1'/'optics-hemisphere'/'optics-bead-nearside.comp'
W,H=2560,1072
WIDE=(W,W); NATIVE=(W,H)
REF_FRAMES=CAM/'frames'
RX48=CAM/'masters5k'
DAY=235;NIGHT=110
sys.path.insert(0,str(CODE))
import shaders as sh, geometry as geo, measure
sys.path.insert(0,str(sh.ENGINE/'runtime'))
import moderngl
PRIOR={
 'landing': (LANDING/'meta'/'exposure.glsl','367cc4ddfce6c5df309185ed69788aeb155b887e1749f31e22fcfb1d9148ae43'),
 'strip': (BASE/'proof'/'strip-active.glsl','2ec4c9cb2e4e777ca3131fee46df2b5125d45da6709463b9c773051fb9263b29'),
 'print': (BASE/'proof'/'print-active.glsl','adbee76627ec1b31f3acb4af8a4057fd8a9370ac982605578846121070f4f08e'),
}
def file_sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def raw_sha(b):return hashlib.sha256(b).hexdigest()
def info(p):return dict(path=str(p),sha256=file_sha(p),bytes=p.stat().st_size)
def load(p):return json.loads(p.read_text('utf-8-sig'))
def safe(p):
 assert p.resolve().is_relative_to(OUT),f'write path escaped production film: {p}'
 return p
def json_write(p,data):
 safe(p)
 tmp=safe(p.with_suffix(p.suffix+'.part'))
 tmp.write_text(json.dumps(data,default=lambda x:x.tolist(),ensure_ascii=False,allow_nan=False,indent=2)+'\n',encoding='utf8')
 if p.exists():
  assert json.loads(tmp.read_text('utf8'))==load(p),('Existing production proof differs',p)
  tmp.unlink(missing_ok=False)
 else:tmp.replace(p)
def shader_write(p,s):
 safe(p)
 if p.exists():
  assert p.read_text('utf-8-sig')==s,('Existing active shader differs',p)
 else:
  with p.open('x',encoding='utf8',newline='\n') as o:o.write(s)
 return info(p)
def still(p,size=NATIVE):
 with p.open('rb') as f:header=f.read(29)
 assert header[:8]==b'\x89PNG\r\n\x1a\n' and header[12:16]==b'IHDR',p
 assert struct.unpack('>IIBB',header[16:26])==(*size,8,2),f'Expected lossless RGB24 {size}, {p}'
 im=Image.open(p);im.load()
 assert im.size==size and im.mode=='RGB',p
 return im
def able():
 return not any((d/'STOP').exists() for d in (OUT,P2,RELEASE))
def ready_frame(ready,f):
 key=str(f)
 assert key in ready['frames']
 return ready['frames'][key]
def verify_mother(ready,p,f,wide=False):
 size=WIDE if wide else NATIVE
 im=still(p,size)
 m=load(p.with_suffix('.json'))
 r=ready['wide'] if wide else ready_frame(ready,f)
 assert m==r and m['frame']==f
 assert m['phase2'] is True and m['phase1'] is False
 assert m['branch']=='B2-nearside' and m['nonfinite']==0
 assert m['dimensions']==list(size) and m['render_dimensions']==[2*size[0],2*size[1]]
 assert m['png_sha256']==file_sha(p) and m['raw_sha256']==raw_sha(im.tobytes())
 assert 'Lanczos3' in m['downsample']
 assert (m['aircraft_spp'],m['solar_shutter_strata'],m['solar_integral_samples'])==(512,16,320),('Not final Step 1 budget',p)
 if wide:
  assert m['print_grain']==0.
  assert m['wide_y_origin_2560']==-744.  # Original sensor top = row 744 in wide.
 if f in (1440,1661):
  master=Path(m['master']).resolve()
  assert master.is_relative_to(RX48) and file_sha(master)==m['master_sha256']
  with master.open('rb') as fp:b=fp.read(29)
  assert b[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>IIBB',b[16:26])==(*(2*x for x in size),16,2),(master,m['render_dimensions'])
 return im,m
def cpu_preflight():
 preserve=(
  sh.SUN/'focalE.py',sh.SUN/'returnC.py',sh.WOOD,sh.PAPER,sh.VERTEX,
  BASE/'strip-report.json',BASE/'print-report.json',NEAR_SHADER,
  Path(__file__).resolve(),OUT/'sampling.py',CODE/'geometry.py',CODE/'shaders.py',CODE/'measure.py')
 for p in preserve:assert p.is_file(),p
 for tag,(p,h) in PRIOR.items():assert file_sha(p)==h,('Authored shader changed',tag,p)
 floor=load(BASE/'strip-report.json')['geometry']['entry_ring']
 assert len(floor)==3 and 110.<floor[2]<130.
 mats=sh.extract()
 for k in ('place','noise','result','mark','foot'):
  im=mats[k]();assert all(x>120 for x in im.size)
 for kind,(p,h) in PRIOR.items():
  active(p,kind)
 assert shutil.disk_usage(OUT).free>6_000_000_000
 print('CPU preflight passed; no OpenGL context opened. All unchanged approved shaders and prop textures verified.',flush=True)
 return preserve,floor
def active(path,kind):
 s=path.read_text('utf-8-sig')
 if kind=='strip':
  locked=' if(n==0. && t<10.)sensor=turn(-0.8947095572*(1.-soft(.0,10.,t)))*sensor;\n'
  assert s.count(locked)==1
  s=s.replace(locked,'') # Dead code: this shader only runs F1220 and later.
 if kind=='landing':
  assert 'entryOptics' not in s and 'focalPlane' not in s
 out=improve(s,kind)
 assert '#version 430' in out and 'uniform vec2 dim;' in out and 'print_delta' not in out
 return out
def verify_inputs():
 sources,floor=cpu_preflight()
 ready_path=CAM/'READY.json';ready=load(ready_path)
 assert ready['status']=='verified' and ready['branch']=='B2'
 assert sorted(map(int,ready['frames']))==list(range(1440,1662)),('Step 1 incomplete',ready_path)
 assert ready['shader_sha256']==file_sha(NEAR_SHADER)
 paths={'incoming':REF_FRAMES/'F1440.png','next_picture':REF_FRAMES/'F1441.png',
        'wide':CAM/'reference'/'F1440-clean-wide.png','hero':REF_FRAMES/'F1661.png'}
 head,m0=verify_mother(ready,paths['incoming'],1440)
 _,m1=verify_mother(ready,paths['next_picture'],1441)
 wide,mw=verify_mother(ready,paths['wide'],1440,True)
 hero,mh=verify_mother(ready,paths['hero'],1661)
 assert abs(m0['exposure_EV']-mw['exposure_EV'])<.00001
 assert np.allclose(geo.tri(m0),geo.tri(mw),rtol=0,atol=1e-4)
 assert m0['primary_hits']==0
 pad=(W-H)//2
 seam_mae=float(np.abs(np.asarray(wide)[pad:pad+H].astype('i2')-np.asarray(head)).mean())
 assert seam_mae<7.
 p=geo.frame_motion(m0,m1,np.array(floor))
 sp=geo.strip_proof(p)
 sp.update(wide_overlap_mae=seam_mae,wide_pad_pixels=pad,registration_fit_only=floor)
 axis=np.array([m0['bead']['bead_x'],m0['bead']['bead_y']])-p['moon'][:2]
 axis/=np.linalg.norm(axis)
 assert 'plane_bbox' in mh
 pp=geo.print_motion(mh)
 pr=geo.print_proof(pp)
 for name,item in tuple(paths.items()):
  paths[name+'_record']=item.with_suffix('.json')
 paths.update(motherplate_seal=ready_path,motherplate_op_shader=NEAR_SHADER,
              head_rgb48=Path(m0['master']),tail_rgb48=Path(mh['master']),wide_rgb48=Path(mw['master']))
 return paths,(head,wide,hero), (p,sp,axis), (pp,pr), sources
def tex_upload(ctx,im,repeated,idx):
 t=ctx.texture(im.size,len(im.getbands()),im.tobytes(),alignment=1)
 t.build_mipmaps()
 t.repeat_x=t.repeat_y=repeated
 t.filter=(moderngl.LINEAR_MIPMAP_LINEAR,moderngl.LINEAR)
 t.use(idx)
 return t
class Render:
 def __init__(self,ctx,s,vals,images):
  self.ctx=ctx;self.src=s
  self.prog=ctx.program(vertex_shader=sh.VERTEX.read_text('utf-8-sig'),fragment_shader=s)
  self.quad=ctx.vertex_array(self.prog,[])
  self.refs=[]
  self.slots={}
  for i,(k,img) in enumerate(images.items()):
   if k in self.prog:
    self.slots[k]=i
    self.refs.append(tex_upload(ctx,img,k=='grain',i))
    self.prog[k].value=i
  for k,v in vals.items():
   if k in self.prog:self.prog[k].value=v
  self.prog['dim'].value=NATIVE
 def bind(self):
  for i,tex in zip(self.slots.values(),self.refs):tex.use(i)
 def pixel(self,fb,f,lo,pose,solution):
  tick=float(f-lo);self.prog['tick'].value=tick
  shutter=[pose(0. if tick==0. else tick+ds,solution) for ds in geo.SHUTTER]
  for j,k in enumerate(('view','detail')):
   self.prog[k].write(np.ascontiguousarray([r[j] for r in shutter],dtype='f4').tobytes())
  fb.use();self.quad.render(vertices=3)
  q=np.frombuffer(fb.read(components=4,alignment=1),dtype='uint8').reshape(H,W,4)[::-1]
  if not np.all(q[:,:,3]==255):
   raise RuntimeError(f'Film aperture/quality guard F{f}: {np.sum(q[:,:,3]!=255)}')
  return q[:,:,:3].copy(),shutter[1]
 def release(self):
  self.quad.release();self.prog.release()
  for t in self.refs:t.release()
def frame_record(f,p):
 return dict(frame=f,pts_24000=f*1000,dim=[W,H],type='native-carrier-gpu',phase=2,phase1_preview_used=False,sequence=p)
def save(f,x,r):
 p=FR/f'F{f:04d}.png';safe(p)
 tmp=safe(p.with_suffix('.part'))
 assert x.shape==(H,W,3) and x.dtype==np.uint8
 im=Image.fromarray(x)
 im.save(tmp,format='PNG',compress_level=2)
 with Image.open(tmp) as z:assert z.mode=='RGB' and z.size==NATIVE and z.tobytes()==im.tobytes()
 if p.exists():
  assert file_sha(tmp)==file_sha(p),('Existing production frame bytes differ',p)
  tmp.unlink()
 else:tmp.replace(p)
 q=dict(**info(p),**r,raw_rgb24=raw_sha(x.tobytes()))
 json_write(p.with_suffix('.json'),q)
 return q
def require_existing(f,must):
 p=FR/f'F{f:04d}.png'
 if not p.exists():return None
 meta=p.with_suffix('.json')
 if not meta.exists():
  # PNG written atomically before reporting in an interrupted run.
  return None
 q=load(meta)
 assert q['sha256']==file_sha(p) and q['raw_rgb24']==raw_sha(still(p).tobytes())
 for k,x in must.items():
  assert q.get(k)==x,('Attempt to overwrite another render',f,k)
 return q
def measure_anchor(a,p):
 # Same approved cell and carrier placement as the signed B-Refined entry.
 # Declaration is pixel centre / top-left at 2560, not preview coordinates.
 xy=np.array(p['entry'][:2])
 fit=measure.disk(a,[*xy,368.],18.)
 fit=fit['center_radius']
 assert np.linalg.norm(fit[:2]-xy)<1.2 and abs(fit[2]-368.)<7.
 return dict(moonXY=fit[:2],radius=fit[2],designed_moonXY=xy,designed_radius=368.,coordinate_basis='2560x1072 pixel centres, y down')
def verify_final_frame_sequence(rows):
 assert len(rows)==DAY+NIGHT
 assert [r['frame'] for r in rows]==list(range(1205,1440))+list(range(1662,1772))
 assert all(r['dim']==[W,H] and r['phase']==2 and not r['phase1_preview_used'] for r in rows)
 paths=[Path(r['path']) for r in rows]
 assert all(p.is_relative_to(FR) and p.name==f"F{r['frame']:04d}.png" for p,r in zip(paths,rows))
 with ThreadPoolExecutor(max_workers=4) as pool:
  def check(r):
   p=Path(r['path'])
   return file_sha(p)==r['sha256'] and raw_sha(still(p).tobytes())==r['raw_rgb24']
  assert all(pool.map(check,rows))
 assert len(set(r['raw_rgb24'] for r in rows))==DAY+NIGHT
 print('Production film decoded',len(rows),'PNG and RGB hashes match',flush=True)
def record_before(kind,ctx,assets,params,images):
 file=PROOF/(kind+'-active.glsl')
 s=active(PRIOR[kind][0],kind)
 return Render(ctx,s,params,images),shader_write(file,s)
def production(mode):
 assert able(), 'Stopped before Step 2'
 paths,(head,wide,hero),(sp,geom_s,axis),(pp,geom_p),sources=verify_inputs()
 t0=time.perf_counter()
 assert not (OUT/'READY.json').exists(),'Step 2 production already sealed'
 for d in (FR,PROOF):safe(d).mkdir(exist_ok=True)
 asset_info={k:info(p) for k,p in paths.items()}
 for s in sources:
  asset_info['readonly:'+s.name]=info(s)
 for k,(source,h) in PRIOR.items():
  asset_info['winning_shader:'+k]=info(source)
 json_write(OUT/'input-lock.json',asset_info)
 assert able()
 assets=sh.extract()
 ctx=moderngl.create_standalone_context(require=430)
 assert '5080' in ctx.info['GL_RENDERER']
 fb=ctx.simple_framebuffer(NATIVE,components=4)
 lut=Image.fromarray(measure.ring_lut(np.asarray(head),sp['moon'],sp['entry']))
 strip_images={'airFrame':head,'airWide':wide,'stick':assets['place'](),'grain':assets['noise'](),'stamp':assets['mark'](),'radial':lut}
 strip_uniforms=dict(moonPixel=tuple(sp['moon'][:2]),moonRadius=float(sp['moon'][2]),padTop=744.,
       filmAnchor=tuple(sp['anchor']),endWidth=float(sp['wf']),beadAxis=tuple(axis),portHole=tuple(sp['entry']))
 rs=[];wall={}
 t0=time.perf_counter()
 try:
  for kind,start,stop in [('landing',1205,1206 if mode=='anchor' else 1220),('strip',1220,1440),('print',1662,1772)]:
   if mode=='anchor' and kind!='landing':break
   if not able():return
   sun=(kind!='print')
   if sun:
    r,shader=record_before(kind,ctx,assets,strip_uniforms,strip_images)
    lo=1203;p=sp;pose=geo.strip_path
   else:
    prints={'wood':Image.open(sh.WOOD).convert('RGB'),'paper':Image.open(sh.PAPER).convert('L'),
            'slip':assets['result'](),'shot':hero,'grain':assets['noise'](),'tag':assets['foot']()}
    r,shader=record_before(kind,ctx,assets,{},prints)
    lo=1662;p=pp;pose=geo.print_path
   started=time.perf_counter()
   print(kind,ctx.info['GL_RENDERER'],'PRODUCTION',start,stop-1,flush=True)
   r.bind()
   try:
    with ThreadPoolExecutor(max_workers=3) as pool:
     queue=[]
     for f in range(start,stop):
      if not able():return
      tag=frame_record(f,kind)
      tag.update(gpu=ctx.info['GL_RENDERER'],shader_sha256=shader['sha256'],
                 b2_head_sha256=asset_info['incoming']['sha256'],b2_wide_sha256=asset_info['wide']['sha256'],
                 b2_F1661_sha256=asset_info['hero']['sha256'],sources_lock_sha256=file_sha(OUT/'input-lock.json'))
      present=require_existing(f,tag)
      if present:q=present
      else:
       x,cam=r.pixel(fb,f,lo,pose,p)
       tag['projection']=cam
       if f==1205:tag['registration']=measure_anchor(x,p)
       if f==1662:
        assert x.tobytes()==hero.tobytes(),('F1661 identity failure',int(np.abs(x.astype('i2')-np.asarray(hero)).max()))
        geom_p['identity_max_rgb_code_error']=0
       if f==1771:assert not np.any(x),'F1771 is not black'
       if f==1205:q=save(f,x,tag)
       else:
        queue.append(pool.submit(save,f,x,tag));q=None
        if len(queue)>6:rs.append(queue.pop(0).result())
      if q:rs.append(q)
      if f==1662 and q:
       assert q['raw_rgb24']==raw_sha(hero.tobytes())
       geom_p['identity_max_rgb_code_error']=0
      if f==1205:
       clip={**q,'inputs':{k:asset_info[k] for k in ('incoming','wide','hero','motherplate_seal')},
             'note':'Full-resolution B-Refined landing; no Phase 1 pixels. Ready for lens F1108–F1204.'}
       json_write(OUT/'ANCHOR-F1205.json',clip)
       print('ANCHOR-F1205',q['sha256'],q['registration'],flush=True)
      if f%24==0 or f in (1205,1219,1439,1662,1771):
       print(f,'wall_s',round(time.perf_counter()-started,2),flush=True)
     rs.extend(q.result() for q in queue)
   finally:r.release()
   wall[kind]=round(time.perf_counter()-started,2)
 finally:
  fb.release();ctx.release()
 if mode=='anchor':
  assert len(rs)==1
  return
 assert able()
 rs.sort(key=lambda r:r['frame'])
 verify_final_frame_sequence(rs)
 assert all(file_sha(Path(a['path']))==a['sha256'] for a in asset_info.values())
 json_write(OUT/'manifest.json',rs)
 shared={'fps':24,'phase':2,'trial':False,'full_surface':True,'film_dimensions':[W,H],
         'gpu':rs[0]['gpu'],'wall_seconds':wall,'preview_1280_inputs':False}
 both={key:asset_info[key] for key in ('motherplate_seal','motherplate_op_shader','winning_shader:strip','winning_shader:print')}
 json_write(OUT/'strip-report.json',{**shared,'phase2_section':'#14 Dual film strips',
   'frame_range':[1205,1439],'geometry':geom_s,'inputs':{**both, **{n:asset_info[n] for n in
       ('incoming','incoming_record','wide','wide_record','next_picture','next_picture_record','winning_shader:landing')}},
   'anchor':info(OUT/'ANCHOR-F1205.json'),'frames':rs[:DAY]})
 images_only={**both,'incoming':asset_info['hero'],'incoming_record':asset_info['hero_record'],'master48':asset_info['tail_rgb48']}
 json_write(OUT/'print-report.json',{**shared,'phase2_section':'#16 Commemorative print',
   'frame_range':[1662,1771],'source_frame':1661,'geometry':geom_p,'inputs':images_only,'frames':rs[DAY:]})
 print('All film frames ready for QA in',round(time.perf_counter()-t0,2),'s',flush=True)
if __name__=='__main__':
 cli=argparse.ArgumentParser()
 cli.add_argument('action',choices=['preflight','anchor','render'])
 option=cli.parse_args()
 if option.action=='preflight':cpu_preflight()
 else:production(option.action)

