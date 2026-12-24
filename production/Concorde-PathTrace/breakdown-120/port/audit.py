"""Validation of the 238 optical reconstruction frames. No OpenGL context."""
from port import *
from PIL import ImageStat, ImageChops
g['SZ']=(3840,1608)
def positions():
 seq=[]
 for f in np.arange(0,237.01,.25):
  c=camera(float(f))
  m=np.stack((c['fw'],c['up'],c['right']))
  assert np.max(abs((m@m.T)-np.eye(3)))<1e-8
  assert c['thinLens'][1]>.5
  assert np.dot((c['cam']-C),N)>.45
  ll=np.array(Z.coords(c))*2
  assert np.linalg.norm(ll[:2]-[1280,536])<500
  seq.append(dict(cam=c['cam'],look=c['fw'],d=ll,r=c['portField'][2]))
 a0=camera(237.);a1=g['view'](1204.)
 for field in ('cam','fw','up','right','scale'):
  assert np.allclose(a0[field],a1[field],atol=1e-8,rtol=1e-9),field
 xy=roles['emulsion1205']['moon_xy_top']
 assert np.allclose(a0['portField'],[xy[0],1608-xy[1],552.,1204.],atol=1.e-6,rtol=0.)
 dist=np.asarray([v['cam'] for v in seq])-C
 look=np.array([v['look'] for v in seq])
 turns=np.arccos(np.clip((look[1:]*look[:-1]).sum(1),-1,1))*4/deg
 assert max(turns)<1.4
 return dict(samples=len(seq),min_port_distance_m=float(min(np.linalg.norm(dist,axis=1))),
             max_angle_deg_per_frame=round(float(max(turns)),6),pose_matched_F1204=True)
def verify(dst):
 keys=range(238)
 assert set(p.name for p in dst.glob('*.png'))=={f'{i:04}.png' for i in keys}
 hashes={}; lum=[];diff=[];prev=None;coverage=[];times=[];shaders=set()
 script_sha=lens.sha(HERE/'port.py');artifact_sha=lens.sha(HERE/'light.glsl')
 srcgeom=lens.load(PLATE/'frames/meta/F1186.json')['geometry_sha256']
 inputs=lens.load(dst/'meta/inputs.json')
 for key,v in inputs.items():
  f=Path(v['path'])
  assert f==Path(roles[key]['path']) and f.is_relative_to(HERE.parent)
  assert v['sha256']==lens.sha(f)
 for i in keys:
  p=dst/f'{i:04}.png'; meta=lens.load(dst/f'meta/{i:04}.json')
  assert meta['script']==script_sha and meta['optics']==artifact_sha
  assert meta['frame']==i and tuple(meta['dims'])==(3840,1608) and meta['spp']>=192
  assert meta['nonfinite']==0 and '5080' in meta['gpu'] and meta['geometry_sha256']==srcgeom
  assert meta['triangles']==486632
  assert lens.sha(p)==meta['sha256']
  hashes[p.name]=meta['sha256']
  shaders.add(meta['compute_sha256'])
  c=camera(float(i))
  for k in ['cam','fw','up','right','scale','portField','thinLens']:
   assert np.allclose(meta['camera'][k],c[k],rtol=1e-9,atol=1e-8),k
  coverage.append(meta['port_coverage']); times.append(meta['wall_s'])
  with Image.open(p) as im:
   im.load()
   assert im.mode=='RGB' and im.size==(3840,1608)
   pl=np.array(im.resize((320,134),Image.Resampling.BOX),dtype='f')
  lum.append(float(pl.mean()))
  if prev is not None:diff.append((i,round(float(abs(pl-prev).mean()),5)))
  prev=pl
 assert len(set(hashes.values()))==238 and len(shaders)==1 and max(lum)<220 and min(lum)>6
 assert coverage[-1]>.99 and coverage[0]<.01
 predicted=lens.load(HERE/'predicted-bore.json')
 residuals={k:round(abs(coverage[int(k)]-v['coverage']),7) for k,v in predicted.items()}
 assert max(residuals.values())<.012,residuals
 assert max(abs(np.diff(lum)))<15.0
 delta=sorted(diff,key=lambda k:-k[1])
 images=[np.asarray(Image.open(path)) for path in [dst/'0237.png',FIRST]]
 seam=float(np.abs(images[0].astype('i2')-images[1]).mean())
 bodies=[lens.glow_measure(a,roles['emulsion1205']['moon_xy_top'],552) for a in images]
 moon_diff=float(np.linalg.norm(np.subtract(bodies[0]['center_px_top'],bodies[1]['center_px_top'])))
 rad_diff=abs(bodies[0]['radius_px']-bodies[1]['radius_px'])
 assert seam<1.5 and moon_diff<.5 and rad_diff<.5,(seam,bodies)
 proof=dict(frames=238,fps=24,dimensions=[3840,1608],sha256_geometry=srcgeom,triangles=486632,measured_luma_range=[min(lum),max(lum)],max_luma_jump=float(max(abs(np.diff(lum)))),largest_changes=delta[:12],positions=positions(),port_coverage=[coverage[i] for i in (0,59,119,178,237)],seam_MAE_to_strip=seam,moon_offset_px=moon_diff,radius_difference_px=rad_diff,measurements=bodies,render_sum_seconds=round(sum(times),2),inputs=inputs)
 (HERE/'SHA256.txt').write_text(''.join(f'{v}  final4k/{k}\n' for k,v in hashes.items()))
 proof['pinhole_vs_gpu_visible_fraction_error']=residuals
 sheet(dst,[0,9,21,34,44,56,64,77,83,94,104,114,125,134,142,152,160,178,188,198,208,216,228,237])
 (HERE/'QC.json').write_text(json.dumps(proof,indent=2))
 print(json.dumps(proof,indent=2))
if __name__=='__main__':
 if '--camera' in sys.argv:print(positions())
 else: verify(HERE/'final4k')
