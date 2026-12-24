"""Controlled 4K render-stage diagnostic, same rig, camera keys, shading and A exposure samples.
Run via python -B ../gpu.py python -B isolate.py. Never renders or mutates release frames.
"""
from pathlib import Path
import sys, hashlib, json, time
sys.dont_write_bytecode=True
HOME=Path(__file__).resolve().parent
D=HOME/'isolation'
sys.path.insert(0,str(D))
import render_A as A
import numpy as np
from PIL import Image
from path import camera,curve,cine,ROOT
assert ROOT==HOME==A.ROOT
ABASE=HOME/'sample4k'
BASE=json.loads((ABASE/'version.json').read_text())['versions']
assert A.digest(D/'render_A.py')==BASE['render.py']
for name,digest in A.version().items():
 if name!='render.py':assert BASE[name]==digest,name
REGIONS={0:(2172,140,896,460),92:(360,235,896,460)}
# motion, aperture, reflection type, image sampling jitter, stochastic light variation
OPTIONS={
 'A_original': (1,1,'all',1,1),
 'B_shutter_off': (0,1,'all',1,1),
 'C_lens_off': (1,0,'all',1,1),
 'D_static_reflections': (0,0,'all',1,1),
 'E_static_no_reflections': (0,0,'none',1,1),
 'F_no_raster_jitter': (0,0,'none',0,1),
 'G_fixed_geometry': (0,0,'none',0,0),
 'H_static_no_secondary': (0,0,'environment',1,1),
}
def cut(buffer,region,attachment,comps,dtype='f4'):
 x,y,w,h=region
 data=buffer.read(viewport=(x,1608-y-h,w,h),components=comps,attachment=attachment,dtype=dtype,alignment=1)
 v=np.frombuffer(data,{'f4':'<f4','f2':'<f2'}[dtype]).reshape(h,w,comps)
 return np.ascontiguousarray(v[::-1])
def write8(data,path):
 a=np.clip(data,0.,1.)
 Image.fromarray(np.rint(a*255).astype('u1')).save(path,compress_level=2)
def geometry(scene,region,tgt):
 pos_id=cut(scene.gbuf,region,0,4)
 normals=cut(scene.gbuf,region,1,4)
 mats=cut(scene.gbuf,region,2,4)
 features=cut(scene.gbuf,region,3,4)
 depth=cut(scene.gbuf,region,-1,1)[:,:,0]
 assert np.isfinite(depth).all()
 m=pos_id[:,:,3]>.5
 assert np.array_equal(m,depth<1.)
 metres=.035+(328.-.035)*depth
 np.savez_compressed(tgt/'gbuffer.npz',world_xyz_id=pos_id,normal_roughness=normals,albedo_metal=mats,extra=features,depth_window=depth,linear_z_m=metres)
 write8(np.clip(mats[:,:,:3],0,1)**(1./2.2),tgt/'material.png')
 write8((normals[:,:,:3]*.5+.5)*m[:,:,None],tgt/'normals.png')
 lo,hi=np.percentile(metres[m],[1.,99.])
 write8((1.-(metres-lo)/(hi-lo))*m,tgt/'depth.png')
 idx=pos_id[:,:,3].astype(np.int32)
 Image.fromarray(idx.astype('uint16')).save(tgt/'id16.png')
 write8(((idx[:,:,None]*np.array([.618034,.732051,.314159]))%1.)*m[:,:,None],tgt/'parts.png')
 return dict(linear_depth_display_metres=[float(lo),float(hi)],visible_pixels=int(m.sum()),parts={str(i):scene.scene.names[i-1] for i in np.unique(idx) if i>0})
def assign(scene,ref,random):
 # Only the reflected radiance contribution is toggled. The analytic lamp BRDF is untouched.
 base=(A.SRC/'trace10.glsl').read_text(encoding='utf-8-sig').split('void main()')[0]
 frag=(ROOT/'rig.glsl').read_text(encoding='utf8')
 if ref=='none':
  key='vec3 base=direct(p,N,V,dye,met,rough,feat.y,vis,o,reflected);'
  assert frag.count(key)==1
  frag=frag.replace(key,key.replace(',reflected);',',vec3(0.));'))
 elif ref=='environment':
  key='if(met>.36||dot(V,N)<.39){'
  assert frag.count(key)==1
  frag=frag.replace(key,'if(false){')
 if not random:
  assert frag.count('float(seed)')==2
  frag=frag.replace('float(seed)','0.')
 source=base+frag
 sig=hashlib.sha256(source.encode()).hexdigest()
 scene.rt=scene.c.program(vertex_shader=cine.QUAD,fragment_shader=source)
 for i,key in enumerate(('positionId','refNormal','paintMat','features')):
  if key in scene.rt:scene.rt[key]=i
 if 'count' in scene.rt:scene.rt['count']=len(A.perframe(scene.bounds,A.transforms(scene.scene)))
 scene.raster=scene.c.vertex_array(scene.rt,[])
 return sig
def benchmark():
 scene=A.View(3840)
 assert scene.size==(3840,1608)
 records=[]
 for k,region in REGIONS.items():
  n=A.taps(k)
  src=json.loads((ABASE/'receipts'/f'{k:04}.json').read_text())
  assert n==src['spp'] and src['png']==A.digest(ABASE/f'{k:04}.png')
  for name,(motion,aperture,ref,jitter,random) in OPTIONS.items():
   start=time.monotonic(); t=D/f'F{k:04}'/name;t.mkdir(exist_ok=True,parents=True)
   A.curve=curve if motion else lambda keys,f: np.array([0.])
   A.camera=lambda f,asp,jx,jy,ox,oy:camera(f,asp,jx*jitter,jy*jitter,ox*aperture,oy*aperture)
   glsl=assign(scene,ref,random)
   image=scene.draw(k,n,True)
   assert image.size==(3840,1608)
   rgb=hashlib.sha256(image.tobytes()).hexdigest()
   if name=='A_original':assert rgb==src['rgb'],(rgb,src['rgb'])
   x,y,w,h=region
   image.crop((x,y,x+w,y+h)).save(t/'final.png',compress_level=2)
   # The FP32 accumulated RGBA is captured before the finishing shader.
   raw=cut(scene.accum,region,0,4)
   linear=raw[:,:,:3]/np.float32(n)
   assert np.isfinite(raw).all()
   np.save(t/'linear.npy',linear)
   np.save(t/'coverage.npy',raw[:,:,3]/np.float32(n))
   write8(np.clip(linear,0.,1.)**(1./2.2),t/'linear-display.png')
   rec=dict(name=name,frame=k,source_A_rgb=src['rgb'],whole_frame_rgb=rgb,roi_xywh=region,samples=n,projection_jitter=jitter,stochastic_lights=random,reflection=ref,shutter_enabled=motion,lens_enabled=aperture,shader=glsl,linear_sha=A.digest(t/'linear.npy'),final_sha=A.digest(t/'final.png'))
   if name=='G_fixed_geometry':rec['geometry']=geometry(scene,region,t)
   rec['seconds']=round(time.monotonic()-start,3)
   (t/'receipt.json').write_text(json.dumps(rec,indent=1),encoding='utf8')
   print(k,name,rec['seconds'],rgb[:10],flush=True)
   records.append(rec)
 (D/'run.json').write_text(json.dumps(dict(renderer=scene.c.info['GL_RENDERER'],sources=BASE,script=A.digest(HOME/'isolate.py'),samples=records),indent=1),encoding='utf8')
if __name__=='__main__':
 if '--check-source' in sys.argv:print('Source-locked A:',A.digest(D/'render_A.py'),A.taps(0),A.taps(92))
 else:benchmark()

