"""Rerender and verify the tangency of the two original deck panels, three horizontal rib caps and the moving cut."""
from production import ROOT,SPP,VARIANT,RECEIPTS,TARGET,digest,sources,fingerprint,settings
from studio_tangent import View
from PIL import Image
import time,numpy as np,json,sys
E=ROOT/'cut-tangent'
A=E/'before';B=E/'after'
def covered_frames():
 """Conservative world-space intersection, rounded outward by 2 µm."""
 from audit import parts,tri
 zfaces=[]
 for name in (106,119,135,136,162):
  p=parts[name]
  assert p['name'].endswith('/deck') or '/frame' in p['name']
  pts=tri[p['start']:p['start']+p['n']].astype('f8')
  lo=pts.min(1);hi=pts.max(1)
  fl=(lo[:,0]<-6.6+.008)&(hi[:,0]>-8.46-.008)&(lo[:,1]<-.389+.008)
  n=np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0])
  flat=np.abs(n[:,2])>.994*np.linalg.norm(n,axis=1)
  zfaces.extend(zip(lo[fl&flat,2],hi[fl&flat,2]))
 frames=[]
 for k in range(89):
  h=1.66-2.30*settings(k+149)[1]
  if any(a-.008002<h<b+.008002 for a,b in zfaces):frames.append(k)
 assert frames==[35,36,37,38],frames
 return frames
def corrected_signature():
 return {str(ROOT/n):digest(ROOT/n) for n in ['studio_tangent.py','studio-capped.glsl','wall-tangent.glsl','edgepass2.py']}
def correct():
 E.mkdir(exist_ok=True);B.mkdir(exist_ok=True)
 frames=covered_frames()
 stamp=json.loads((ROOT/'render-inputs.json').read_bytes())
 assert stamp['digest']==fingerprint(sources())
 code=corrected_signature()
 m=dict(frames=frames,base=stamp['digest'],files=code,effective_source=fingerprint(dict(base=stamp['digest'],delta=code)))
 if (E/'pass.json').is_file():assert json.loads((E/'pass.json').read_bytes())==m
 else:(E/'pass.json').write_text(json.dumps(m,indent=1))
 view=View(3840,VARIANT)
 for k in frames:
  if (ROOT.parent/'STOP').exists():raise SystemExit(37)
  f=B/f'{k:04d}.png';j=f.with_suffix('.json')
  if j.exists():
   assert json.loads(j.read_bytes())['sha256']==digest(f)
   continue
  start=time.perf_counter()
  pose,v,xr=settings(k+149)
  im=view.draw(pose,v,SPP,xr,frame=k)
  im.save(f,format='PNG',compress_level=2)
  with Image.open(f) as reopened: assert reopened.mode=='RGB' and reopened.size==(3840,1608) and reopened.tobytes()==im.tobytes()
  prior=json.loads((RECEIPTS/j.name).read_bytes())
  assert prior['sha256']==digest(TARGET/f.name)
  prior.update(supersedes_sha256=prior['sha256'],superseded_seconds=prior['took'],effective_source=m['effective_source'],
               sha256=digest(f),bytes=f.stat().st_size,took=round(time.perf_counter()-start,2))
  j.write_text(json.dumps(prior,indent=1))
  print(k,prior['took'],prior['sha256'],flush=True)
if __name__=='__main__':correct()
