"""Verify final flight reshoots and issue editorial links and timings."""
from pathlib import Path
import argparse,json,hashlib,sys,runpy,types,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont
B=Path(__file__).resolve().parent
r=types.SimpleNamespace(**runpy.run_path(str(B/'render.py')))
def refmeta(f):
 p=(r.R/'vnext/finish'/('strike_test' if f in [527,560,575] else 'strike_fill')/'wing' if f<638 else r.V/'phase2/flight/frames')/f'F{f:04}.json'
 return json.loads(p.read_text('utf8'))
def table(frames,proof=None):
 def one(f):
  fn,k,sh,spp=r.plan(f)
  v=fn(k)
  def proj(z):
   u=fn(z);xyz=np.array([[29.3,0,.25],[.0,-1.34,0],[-20.1,-5.64,-1.52],[-22,0,6.4],[-12,-14,0]],dtype='f')
   p=xyz-u['cam']
   return (p@np.c_[u['right'],u['up']]/(p@u['fw'])[:,None])*(1920/u['scale'])*[1,-1]+[1920,804]
  blur=np.linalg.norm(proj(k+sh*.5)-proj(k-sh*.5),axis=1)
  return dict(global_frame=f,index=f-r.SIZES[r.unit(f)][0],part=r.unit(f),spp=spp,shutter=round(360*sh,3),hfov=round(2*math.degrees(math.atan(v['scale'])),3),lens_xyz=np.asarray(v['cam']).round(6).tolist(),samples=proj(k).round(1).tolist(),blur=blur.round(2).tolist())
 rows=[one(f) for f in frames]
 (B/'projection.json').write_text(json.dumps(dict(dims=r.DIM,points=['nose','fuselage','left nozzle','fin','wing'],coordinates='4K gate, top left. Anchor locations are illustrative hull coordinates and may be out of shot.',data=rows),indent=2),encoding='utf8')
def scan(folder,partial,report):
 sdk=r.source_hashes()
 views={};results={};statistics={};logs=[]
 check=set()
 for name,(start,end) in r.SIZES.items():
  prev=None; arr=[]
  for f in range(start,end+1):
   path=r.output(name,f,folder)
   if partial and not(path.exists() and path.with_suffix('.json').exists()):continue
   meta=json.loads(path.with_suffix('.json').read_text('utf8'))
   fn,k,sh,spp=r.plan(f)
   assert meta['frame']==f and meta['index']==f-start and meta['local']==k and meta['kind']==name
   assert all(np.allclose(meta['camera'][key],val,atol=1e-9,rtol=0) for key,val in fn(k).items())
   ref=refmeta(f)
   assert meta['geometry_sha256']==r.GEOM and meta['triangles']==486632
   assert meta['source_rgb_used']==False and meta['nonfinite']==0 and meta['max_secondary']==6
   assert meta['spp']>0 and meta['camera_paths']==r.DIM[0]*r.DIM[1]*meta['spp']
   if not folder:
    assert meta['spp']==spp and meta['shutter_frames']==sh and meta['sources']==sdk
   assert r.fhash(path)==meta['sha256'] and meta['rgb_sha256'] not in check
   check.add(meta['rgb_sha256'])
   with Image.open(path) as im:
    assert im.size==r.DIM and im.mode=='RGB'
    im.load();assert r.digest(im.tobytes())==meta['rgb_sha256']
    small=im.resize((480,201),Image.Resampling.BOX)
    x=np.asarray(small).astype('f')
    y=x@np.array([.2126,.7152,.0722],'f')
    warm=int(((x[:,:,0]-x[:,:,2]>43)&(x[:,:,0]>90)).sum())
    dx=None if prev is None else round(float(np.mean(abs(x-prev))),4)
    prev=x
    if dx is not None and not partial:assert dx>0 and dx<150,(f,dx)
    assert y.mean()>12 and y.max()>27,(f,y.mean(),y.max())
    cov=meta['primary_hits']/meta['camera_paths']
    oldcov=ref['primary_hits']/ref['camera_paths']
    assert cov>0 and abs(cov-oldcov)<.04,(f,cov,oldcov)
    if f>=715:
     opt=meta['optical'];assert opt['occulted_photosphere_max']==0.
     assert 0<=opt['flux_streak']<=1.000001
    stat=dict(frame=f,coverage=round(cov,7),coverage_delta=round(cov-oldcov,7),warm_pixels_480=warm,luma=round(float(y.mean()),3),frame_diff=dx,elapsed=meta['elapsed'],sha256=meta['sha256'],spp=meta['spp'],bytes=path.stat().st_size)
    if f>=715:stat['visible_slit']=round(meta['optical']['flux_streak'],6)
    arr.append(stat)
    views[f]=small
    logs.append(meta['sha256']+'  '+str(path.relative_to(B)))
    if f in [527,548,560,578,660,667,670,671,672,677,681,754,757,764,774]:
     loc={527:(2930,910),548:(2900,840),560:(2050,800),578:(2330,680),660:(1900,755),667:(1970,794),670:(1200,600),671:(1095,510),672:(1690,613),677:(2035,685),681:(2280,644),754:(1608,743),757:(1667,800),764:(1797,842),774:(2160,957)}[f]
     xx,yy=loc
     crop=im.crop((xx-512,yy-288,xx+512,yy+288))
     report.mkdir(exist_ok=True)
     crop.save(report/f'crop-F{f:04}.png')
  if not arr:continue
  results[name]=dict(frames=len(arr),run_seconds=round(sum(s['elapsed'] for s in arr),3),peak_megabytes=round(max(s['bytes'] for s in arr)/1e6,2),bytes=sum(s['bytes'] for s in arr),largest_change=sorted([(s['frame_diff'],s['frame']) for s in arr if s['frame_diff']!=None],reverse=True)[:6])
  statistics.update({s['frame']:s for s in arr})
  print(name,results[name],flush=True)
 if not partial:
  assert len(statistics)==182
  assert statistics[671]['warm_pixels_480']>statistics[670]['warm_pixels_480']+500
  assert statistics[671]['warm_pixels_480']>0 and statistics[672]['warm_pixels_480']>0
  assert statistics[757]['visible_slit']>.8 and max(statistics[f]['visible_slit'] for f in [765,766,767])<.02 and statistics[774]['visible_slit']>.99
 report.mkdir(exist_ok=True)
 sel=[527,535,548,560,570,581,638,655,662,665,668,670,671,672,675,683,693,704,715,737,749,757,763,774]
 if partial:sel=sorted(views)
 def mont(lst,name,nc):
  canvas=Image.new('RGB',(480*nc,225*((len(lst)+nc-1)//nc)),'#090f15')
  draw=ImageDraw.Draw(canvas)
  for j,f in enumerate(lst):
   x=j%nc*480;y=j//nc*225
   canvas.paste(views[f],(x,y))
   draw.text((x+6,y+204),f'F{f:04d}     {r.unit(f).upper()}    {statistics[f]["spp"]} SPP',fill='#ffbd70',font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',15))
  canvas.save(report/name,quality=94,subsampling=0)
 mont(sel,'contact.jpg',3 if partial else 4)
 if not partial:
  mont(list(range(663,681)),'pass.jpg',3)
  mont(list(range(757,775)),'crescent.jpg',3)
 (report/'SHA256.txt').write_text('\n'.join(logs)+'\n',encoding='utf8')
 (report/'QC.json').write_text(json.dumps(dict(partial=partial,dimensions=r.DIM,stage=folder or 'production',fps=24,frames=len(statistics),sources=sdk,totals=results,results=statistics),indent=2),encoding='utf8')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--sample',default='');p.add_argument('--camera',action='store_true');p.add_argument('--partial',action='store_true')
 arg=p.parse_args()
 frames=[i for a,b in r.SIZES.values() for i in range(a,b+1)]
 if arg.camera:
  for f in frames:r.check_pose(f)
  table(frames)
  print('all poses verified',len(frames))
 else:scan(arg.sample,bool(arg.sample) or arg.partial,(B/arg.sample if arg.sample else B)/('proof' if not arg.partial else 'progress'))
