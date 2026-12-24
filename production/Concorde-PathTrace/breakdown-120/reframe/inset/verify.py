"""CPU-only QA. The original RGB is opened for comparison only after rendering."""
from concurrent.futures import ThreadPoolExecutor
from inset import HERE, PLATE, FIRST, ORIG, read, save, inputs, lens, board
from PIL import Image, ImageDraw
import hashlib, json
import numpy as np

IDS=range(97)
NATIVE=(2560,1072)
FINAL=(1280,536)
INUSE=(640,268)
LANCZOS=Image.Resampling.LANCZOS
FIELDS=('frame','camera','lensXYR_2560','geometry_sha256','compute_sha256','sky_sha256',
        'indirect_env_sha256','grade_sha256','triangles','shutter_frames','max_secondary',
        'spp','camera_paths','nonfinite','dims')
def check(i,token):
 f=1108+i
 name=f'{i:04d}.png'
 native=HERE/'native'/name
 final=HERE/'final'/name
 original=PLATE/'frames'/f'F{f}.png'
 m=read(HERE/'receipt'/f'{i:04d}.json')
 o=read(ORIG/f'F{f}.json')
 assert lens.sha(original)==o['sha256']
 assert m['index']==i and m['frame']==f and m['signature']==token and m['mode']==o['source_mode']
 assert m['through']==o['bore_coverage'][0]
 assert m['native_sha256']==lens.sha(native) and m['inset_sha256']==lens.sha(final)
 assert m['nonfinite']==0 and m['camera_paths']==2560*1072*256 and m['triangles']==486632
 for field in FIELDS:
  assert o[field]==m[field],(i,field)
 with Image.open(native) as a,Image.open(final) as b,Image.open(original) as c:
  assert a.size==NATIVE and b.size==FINAL and c.size==NATIVE and a.mode==b.mode==c.mode=='RGB'
  assert b.tobytes()==a.resize(FINAL,LANCZOS).tobytes()
  da=np.abs(np.asarray(a,dtype=np.int16)-np.asarray(c))
  db=np.abs(np.asarray(b.resize(INUSE,LANCZOS),dtype=np.int16)-np.asarray(c.resize(FINAL,LANCZOS).resize(INUSE,LANCZOS)))
  pix=hashlib.sha256(b.tobytes()).hexdigest()
  return dict(index=i,source=f,mode=m['mode'],native_sha256=m['native_sha256'],inset_sha256=m['inset_sha256'],
      inset_pixels=pix,reference_sha256=o['sha256'],native_mae=float(da.mean()),native_max=int(da.max()),in_use_mae=float(db.mean()),
      in_use_max=int(db.max()),sensor_coverage=m['through'],window_center_and_radius=m['lensXYR_2560'],render_s=m['wall_s'])

def seam():
 role=read(PLATE/'input-lock.json')['input_roles']['emulsion1205']
 with Image.open(HERE/'native/0096.png') as last,Image.open(FIRST) as first:
  a=np.asarray(last)
  b=np.asarray(first.resize(NATIVE,LANCZOS))
 p,q=[lens.glow_measure(img,role['moon_xy_top'],role['reference_radius_px']) for img in (a,b)]
 d=float(np.linalg.norm(np.subtract(p['center_px_top'],q['center_px_top'])))
 r=abs(p['radius_px']-q['radius_px'])
 v=float(abs(a.mean()-b.mean()))
 ma=float(np.abs(a.astype(np.int16)-b).mean())
 # VNext04 lens acceptance bands, using this production's 4K film as the next frame.
 assert ma<2.10 and d<.5 and r<.5 and v<.6,(ma,d,r,v)
 return dict(sensor=NATIVE,frame_1204=p,film_1205=q,mean_abs_rgb_delta=ma,average_code_delta=v,centroid_delta_px=d,radius_delta_px=r)

def pair_report(rows):
 ids=[0,48,68,80,87,93,96]
 w,h=512,214
 im=Image.new('RGB',(w*2+4,(h+24)*len(ids)),(8,13,22))
 dr=ImageDraw.Draw(im)
 for j,i in enumerate(ids):
  y=(h+24)*j
  with Image.open(PLATE/'frames'/f'F{1108+i}.png') as old,Image.open(HERE/'native'/f'{i:04d}.png') as new:
   im.paste(old.resize((w,h),LANCZOS),(0,y))
   im.paste(new.resize((w,h),LANCZOS),(w+4,y))
  dr.text((8,y+h+4),f'VNext04  /  F{1108+i}    source reference',fill=(226,208,176))
  dr.text((w+12,y+h+4),f'Re-render   /   {i:04d}        RGB mean absolute difference   {rows[i]["native_mae"]:.5f} / 255',fill=(226,208,176))
 im.save(HERE/'match.jpg',quality=97,subsampling=0)
 board([0,48,60,68,74,80,87,93,96],HERE/'final',HERE/'preview.jpg',640,3)

def main():
 for directory,suffix in [('native','png'),('final','png'),('receipt','json')]:
  folder=HERE/directory
  assert sorted(x.name for x in folder.iterdir())==[f'{i:04d}.{suffix}' for i in IDS],directory
 s=read(HERE/'render-sources.json')
 assert s['roles']==inputs() and s['script']==lens.sha(HERE/'inset.py') and s['lens']==lens.sha(PLATE/'production_lens.py')
 token=lens.sha_text(json.dumps(s,sort_keys=True))
 with ThreadPoolExecutor(max_workers=4) as pool:
  rows=list(pool.map(lambda i:check(i,token),IDS))
 assert len(set(row['inset_pixels'] for row in rows))==97
 q=dict(count=len(rows),source_range=[1108,1204],native=NATIVE,final=FINAL,in_use=INUSE,fps=24,frames_unique=True,
        checked_matching_fields=FIELDS,render_signature=token,all_coverage_matches=True,
        native_equal_count=sum(x['native_max']==0 for x in rows),native_max_mae=max(x['native_mae'] for x in rows),
        in_use_max_mae=max(x['in_use_mae'] for x in rows),total_render_s=sum(x['render_s'] for x in rows),film_seam=seam())
 assert q['native_max_mae']<1 and q['in_use_max_mae']<1
 print(json.dumps(q,indent=2))
 pair_report(rows)
 save(HERE/'QC.json',dict(**q,frames=rows))

if __name__=='__main__':main()

