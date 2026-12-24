"""Independent ray registrations + final background drift check, CPU only."""
from track import *
from angles import flight
from PIL import Image
def check_rays():
 # Independent Möller-Trumbore using the verified flight geometry.
 rp=flight();h,arrays=rp.hw.rig(1)
 _,vertices,mat=arrays
 assert vertices.shape==(486632,3,4)
 A,B,C=[vertices[:,i,:3].astype('f8') for i in range(3)]
 low=np.minimum(A,np.minimum(A+B,A+C));high=np.maximum(A,np.maximum(A+B,A+C))
 def first(o,p):
  d=unit(p-o);q=(low-o)/d;r=(high-o)/d
  tmin=np.minimum(q,r).max(1);tmax=np.maximum(q,r).min(1)
  ids=np.flatnonzero((tmax>0)&(tmin<=tmax+1.e-7))
  e0=B[ids];e1=C[ids];s=o-A[ids]
  P=np.cross(d,e1);Q=np.cross(s,e0)
  dot=lambda v,w:np.einsum('ij,ij->i',v,w)
  det=dot(e0,P)
  inv=np.divide(1.,det,out=np.zeros_like(det),where=abs(det)>1.e-14)
  u=dot(s,P)*inv;v=(Q@d)*inv;t=dot(e1,Q)*inv
  valid=(u>=-1.e-6)&(v>=-1.e-6)&(u+v<=1.000001)&(t>0.)
  assert valid.sum()>0
  i=np.argmin(np.where(valid,t,np.inf));hit=o+t[i]*d
  return dict(bvh_triangle=int(ids[i]),material=float(mat[ids[i],4,3]),hit_m=hit,offset_mm=1000*np.linalg.norm(p-hit))
 data=load(HOME/'camera-track.json')
 checks=[]
 for f in (0,44,52,59,82,102):
  rec=data['frames'][f];c=rec['camera']
  for k,b in rec['points'].items():
   if not b['in_frame']:continue
   p=np.array(data['points_m'][k])
   e=first(np.array(c['cam']),p)
   e.update(point=k,frame=f)
   if k.startswith('station'):
    assert abs(e['material']-.917)<1.e-5, e
   if k=='upper_wing':
    assert e['offset_mm']<.5,e
   if k=='D11':
    assert 90<e['offset_mm']<350,e
   checks.append(e)
 return checks
def old_optic_register():
 # Reproject the measured CloudA mission glass against all 97 V04 lens
 # metadata records. Do not open an image from the old film.
 out=[]
 for f in range(1108,1205):
  d=load(V04/f'phase2/lens/frames/meta/F{f}.json')
  a=d['camera'];actual=np.array(d['lensXYR_2560'])
  p=project(a,C,2560,1072);pred=np.array([*p[:2],1280.*.0592/p[2]/a['scale']])
  err=float(np.max(np.abs(pred-actual)))
  assert err<1.e-7 and d['triangles']==486632
  out.append(dict(frame=f,camera_m=a['cam'],distance_m=np.linalg.norm(C-a['cam']),
   axis_depth_m=p[2],predicted_xyr=pred,recorded_xyr=actual,max_error_px=err))
 a=load(V04/'phase2/lens/frames/meta/F1108.json')['camera']
 b=load(FR/'F1107.json')['camera']
 seam={k:float(np.linalg.norm(np.array(a[k])-b[k])) for k in ('cam','fw','up','right','scale')}
 assert max(seam.values())<1.e-9
 return dict(hero_m=C,nominal_aperture_radius_m=.0592,
  description='Nominal projected centre/radius at the V04 2560 x 1072 gate; these are calibration values, not the visible ellipse major/minor axes.',
  F1107_to_F1108_delta=seam,peak_error_px=max(r['max_error_px'] for r in out),frames=out)
def compare_drift():
 # Independent projection prediction using locally flat terrain and cloud base.
 f0,f1=96,102
 c0=cam(f0);c1=cam(f1)
 M=np.array([c0[k] for k in ('worldX','worldY','worldZ')])
 def predict(x,y,height):
  r=np.asarray(c0['fw'])+c0['scale']*((x*2/W-1)*np.asarray(c0['right'])+((H-2*y)/W)*np.asarray(c0['up']))
  wdir=M@r
  start=np.array([*c0['worldPlane'],17.])+.001*M@c0['cam']
  mark=start+wdir*(height-start[2])/wdir[2]
  p1=1000*M.T@(mark-np.array([*c1['worldPlane'],17.]))
  return project(c1,p1)[:2]-[x,y]
 first,end=[np.asarray(Image.open(HOME/f'final4k/{f:04}.png').convert('L')) for f in (f0,f1)]
 def estimate(p):
  x,y=p
  target=first[y-64:y+64:2,x-64:x+64:2].astype('f')
  def score(u,v):
   cand=end[y+v-64:y+v+64:2,x+u-64:x+u+64:2]
   return float(np.abs(cand-target).mean())
  error,u,v=min((score(u,v),u,v) for u in range(-56,2,2) for v in range(-2,26,2))
  error,u,v=min((score(u0,v0),u0,v0) for u0 in range(u-2,u+3) for v0 in range(v-2,v+3))
  return dict(start_xy=p,fit_px=[u,v],static_mae=score(0,0),fit_mae=error)
 results=[]
 for label,x,y,h in [('ground',160,70,.5),('ground',1181,400,.5),('cloud',1055,258,3.1),('cloud',935,458,3.1)]:
  result=estimate((3*x,3*y));result.update(surface=label,model_px=predict(x*3,y*3,h))
  delta=np.linalg.norm(result['model_px']-result['fit_px'])
  assert result['fit_mae']<result['static_mae']*.62 and delta<7.,result
  results.append(result)
 return dict(frames=[f0,f1],description='128 px patches, half resolution sample grid, minimum L1 luminance drift from dry desert and two independent cloud features. Approximate prediction assumes flat 0.5 / 3.1 km surfaces.',patches=results)
if __name__=='__main__':
 tests=check_rays()
 flow=compare_drift()
 print(len(tests),'registration rays',[(x['point'],round(x['offset_mm'],3)) for x in tests[-6:]])
 print(flow)
 save('evidence.json',dict(registration=tests,motion=flow,original_camera=old_optic_register()))
