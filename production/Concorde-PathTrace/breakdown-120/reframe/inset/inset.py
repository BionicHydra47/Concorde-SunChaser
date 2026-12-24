"""VNext04 F1108-1204, original camera, thin-lens model and timed shutter.
Uses the separately rendered B2 empty sky and the new 4K emulsion, without copying edit RGB.
"""
import sys,time,hashlib,json,argparse,math,copy
sys.dont_write_bytecode=True
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[2]
LONG=HERE.parents[1]
PLATE=PROJECT/'vnext/release-vnext04/phase2/lens'
sys.path.insert(0,str(PLATE))
import production_lens as lens
SKY=LONG/'sun/clean'
FIRST=LONG/'film/strip4k/0000.png'
ORIG=PLATE/'frames/meta'
KEYS=[0,14,28,38,39,48,54,60,65,68,70,73,77,80,85,88,91,92,94,96]
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def save(p,data):
 q=p.with_suffix('.part')
 q.write_text(json.dumps(data,indent=1,ensure_ascii=False,allow_nan=False),encoding='utf8')
 q.replace(p)
def desc(p,size,moon,radius,digest):
 with Image.open(p) as im:assert im.size==size and im.mode=='RGB'
 assert lens.sha(p)==digest
 return dict(path=str(p),dimensions=list(size),moon_xy_top=moon,reference_radius_px=radius,sha256=digest)
def inputs():
 native=read(PLATE/'input-lock.json')['input_roles']
 shots={}
 for k,name in [('B2Head','F1440.png'),('B2Wide','F1440-clean-wide.png')]:
  p=SKY/name
  d=read(p.with_suffix('.json'))
  assert d['parts']>=32 and d['steps']>=384
  shots[k]=desc(p,tuple(d['dimensions']),d['moonXY'],d['radius'],d['sha256'])
 j=read(FIRST.parent/'info/0000.json')
 assert j['idx']==0 and j['size']==[3840,1608] and j['kind']=='strip'
 xy=[v*1.5 for v in native['emulsion1205']['moon_xy_top']]
 rad=native['emulsion1205']['reference_radius_px']*1.5
 assert np.max(np.abs(np.array(j['limb_3840'])-[*xy,rad]))<.5
 shots['emulsion1205']=desc(FIRST,(3840,1608),xy,rad,j['sha256'])
 for k,item in shots.items():
  assert item['sha256']!=native[k]['sha256'] and Path(item['path']).is_relative_to(LONG)
  assert np.allclose(item['moon_xy_top'],np.asarray(native[k]['moon_xy_top'])*1.5,atol=.001,rtol=0.)
  assert abs(item['reference_radius_px']-native[k]['reference_radius_px']*1.5)<.001
 return shots
def boot(mode,roles):
 # Compile the exact approved transport and original port shaders.
 code,shader=lens.make(mode)
 assert code==(PLATE/f'phase2-{mode}-transport.py').read_text('utf8')
 assert shader==(PLATE/f'phase2-{mode}-port.glsl').read_text('utf8')
 g=lens.wet(dict(input_roles=copy.deepcopy(roles)),mode)
 return g
def screen(g):
 # Texture coordinates at upload used the full 3840 dimensions. Now specify
 # projection of that emulsion in the unchanged native 2560 sensor coordinates.
 old=read(PLATE/'input-lock.json')['input_roles']['emulsion1205']
 emu=g['INPUTS']['emulsion1205']
 emu.update(moon_xy_top=old['moon_xy_top'],reference_radius_px=old['reference_radius_px'])
def compare_camera(g,f):
 original=read(ORIG/f'F{f}.json')
 a=g['view'](float(f))
 for k,v in original['camera'].items():
  assert np.array_equal(np.asarray(a[k]),np.asarray(v)),(f,k,a[k],v)
 xyr=[2.*v for v in g['previous'].coords(a)]
 assert np.array_equal(np.array(xyr),original['lensXYR_2560'])
 sh=.34*(1.-.57*g['e'](1174.,1204.,f))
 assert sh==original['shutter_frames']
 return original,xyr,sh
def audit_positions():
 roles=inputs()
 cams=[]
 for mode,seq in [('early',range(1108,1147)),('refined',range(1147,1205))]:
  g=boot(mode,roles)
  screen(g)
  for frame in seq:
   o,coord,sh=compare_camera(g,frame)
   cams.append(dict(frame=frame,mode=mode,window=coord,portField=o['camera']['portField'],shutter=sh))
 print('Camera match',len(cams))
 save(HERE/'camera-lock.json',dict(inputs=roles,views=cams))
def board(ids,src,dst,w=500,n=4):
 h=round(w*67/160);stride=25+h
 im=Image.new('RGB',(n*w,math.ceil(len(ids)/n)*stride),(8,13,22));d=ImageDraw.Draw(im)
 for j,i in enumerate(ids):
  with Image.open(src/f'{i:04d}.png') as a:
   x=(j%n)*w;y=j//n*stride
   im.paste(a.resize((w,h),Image.Resampling.LANCZOS),(x,y))
   d.text((x+6,y+h+3),f'{i:04d}       VNext04  F{1108+i}       {i/24:.03f} s',fill=(230,193,151))
 im.save(dst,quality=95,subsampling=0)
def output(im,dst):
 tmp=dst.with_suffix('.part')
 im.save(tmp,format='PNG',compress_level=2)
 tmp.replace(dst)
 return lens.sha(dst)
def run(keys):
 dirs=[HERE/f for f in ('native','final','receipt')]
 for d in dirs:d.mkdir(exist_ok=True)
 roles=inputs()
 signature={'script':lens.sha(Path(__file__)),'roles':roles,'lens':lens.sha(PLATE/'production_lens.py')}
 token=lens.sha_text(json.dumps(signature,sort_keys=True))
 if (HERE/'render-sources.json').exists():assert read(HERE/'render-sources.json')==signature
 else:save(HERE/'render-sources.json',signature)
 for mode,seq in [('early',range(0,39)),('refined',range(39,97))]:
  todo=[]
  for i in seq:
   if i not in keys:continue
   paths=[p/(f'{i:04d}'+ext) for p,ext in zip(dirs,('.png','.png','.json'))]
   if all(f.is_file() for f in paths):
    a=read(paths[-1]);assert a['signature']==token and a['native_sha256']==lens.sha(paths[0]) and a['inset_sha256']==lens.sha(paths[1])
   else: todo.append(i)
  if not todo:continue
  g=boot(mode,roles)
  r,env,sky,grade,mapping=g['engine']()
  screen(g)
  assert r.ntri==486632
  for i in todo:
   if (HERE/'STOP').exists() or (HERE.parent/'STOP').exists():raise SystemExit(37)
   f=1108+i
   old,coord,sh=compare_camera(g,f)
   assert old['source_mode']==mode
   pic,m=r.render(g['view'],f,256,6,sh,sky,grade,envsrc=mapping)
   assert pic.size==(2560,1072) and pic.mode=='RGB'
   m=json.loads(json.dumps(m,allow_nan=False))
   for k in ('geometry_sha256','compute_sha256','sky_sha256','indirect_env_sha256','grade_sha256','spp','shutter_frames','max_secondary','camera','dims','triangles','nonfinite'):
    assert old[k]==m[k],(f,k,old[k],m[k])
   arr=np.frombuffer(r.aovs[-1].read(),np.float32).reshape(1072,2560,4)
   assert np.isfinite(arr).all()
   m.update(index=i,frame=f,mode=mode,lensXYR_2560=coord,through=float(arr[:,:,3].mean()),signature=token)
   m['native_sha256']=output(pic,dirs[0]/f'{i:04d}.png')
   m['inset_sha256']=output(pic.resize((1280,536),Image.Resampling.LANCZOS),dirs[1]/f'{i:04d}.png')
   save(dirs[2]/f'{i:04d}.json',m)
   print(i,'source',f,'spp',m['spp'],'through',round(m['through'],5),'s',m['wall_s'],flush=True)
  r.ctx.release()
 if all((dirs[1]/f'{i:04d}.png').is_file() for i in KEYS):
  board(KEYS,dirs[1],HERE/'overview.jpg',432)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('--probe',action='store_true')
 p.add_argument('--keys',default='')
 a=p.parse_args()
 audit_positions()
 if not a.probe:
  run(list(map(int,a.keys.split(','))) if a.keys else range(97))

