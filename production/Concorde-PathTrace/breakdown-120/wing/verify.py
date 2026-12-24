"""End-to-end validation for the wing shot. Read rendered pixels, source geometry and metadata."""
from finish import *
from proof import flow,hist
from PIL import ImageFont

def check_geometry():
 recipe=json.loads((ROOT/'detail.json').read_text())
 for k,sha in recipe['sources'].items():assert pathsha(R/k)==sha
 assert recipe['output']==pathsha(ROOT/'detail.npy')
 geom=np.load(ROOT/'detail.npy',mmap_mode='r')
 assert len(geom)==recipe['rendered_triangles']
 assert np.isfinite(geom).all()
 assert np.min(np.linalg.norm(geom[:,:,3:6],axis=-1))>.80
 holes=json.loads((ROOT/'webs.json').read_text())
 lines=np.load(R/'mesh.npy',mmap_mode='r')
 labels=json.loads((R/'rig.json').read_text('utf8'))['parts']
 diagonal=[]
 for h in labels:
  if not h['name'].startswith('Wing/Starboard/lattice'): continue
  raw=lines[h['start']:h['start']+h['n'],:18].reshape(-1,6)
  diagonal.append(float(np.mean(raw[:,1],dtype='float64')))
 edges=np.asarray(holes['holes'])
 gap=np.abs(edges[:,1,None]-np.asarray(diagonal)).min(1)-edges[:,3]
 assert np.min(gap)>.063 and len(gap)==holes['n']
 for x,y,z,rad in edges:
  j=round((x+16.8)/1.49)
  label=next(s for s in labels if s['name']==f'Wing/Starboard/spar{j:02d}')
  poly=lines[label['start']:label['start']+label['n'],:18].reshape(-1,6)
  crossings=poly[::6,1]
  j=int(np.searchsorted(-crossings,-y))-1
  assert j>=0 and j%3!=0
 return dict(source_face_count=recipe['sourced_faces'],render_face_count=len(geom),bevelled=recipe['bevelled_profiles'],fastener_count=recipe['bolts'],revolved_members=holes['rolled'],hole_count=holes['n'],least_rib_axis_clearance_m=float(np.min(gap)))
def board():
 keys=[0,12,25,36,47,59,69,79,88,99,108,118]
 grid=Image.new('RGB',(3*590,4*270),'#07121b')
 d=ImageDraw.Draw(grid)
 for j,k in enumerate(keys):
  x=j%3*590;y=j//3*270
  with Image.open(ROOT/'final4k'/f'{k:04d}.png') as im:grid.paste(im.resize((586,245),Image.Resampling.LANCZOS),(x,y))
  d.text((x+6,y+248),f'F{k:03d}',fill='#c6d8ed')
 grid.save(ROOT/'contact.jpg',quality=97,subsampling=0)
def compare():
 old=ROOT.parents[1]/'breakdown/macro/frames/0090.png'
 frame=ROOT/'final4k/0059.png'
 with Image.open(old) as a,Image.open(frame) as b:
  # Identical output width but different lenses, designs and camera framing.
  c=b.resize(a.size,Image.Resampling.LANCZOS)
  slate=Image.new('RGB',(1576,1104),'#091321');d=ImageDraw.Draw(slate)
  f=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',22)
  boxes=[(0,0,2560,1072),(1010,220,1790,620)]
  for k,im in enumerate([a,c]):
   x=k*796
   d.text((x+8,10),['原 D11 微距 F090   /   2560 × 1072','全新翼内镜头 F059   /   3840 × 1608'][k],font=f,fill='#ecf1fc')
   slate.paste(im.resize((780,327),Image.Resampling.LANCZOS),(x,54))
   d.text((x+8,395),'统一为 2560 像素宽后截取中段细节',font=f,fill='#abc3cd')
   slate.paste(im.crop((1020,250,1800,880)),(x,447))
  slate.save(ROOT/'comparison.png',compress_level=3)
  crop=Image.new('RGB',(1602,2*556),'#0b1121')
  crop.paste(b.crop((1319,472,2921,1028)),(0,0))
  crop.paste(b.crop((960,1020,2562,1576)),(0,556))
  crop.save(ROOT/'full-detail.png',compress_level=3)
def run():
 info=check_geometry()
 checks=config()
 pressure=[];brightness=[];average_steps=[]
 for tag,ids,shape,taps0,shutter in [('final4k',range(119),(3840,1608),64,EXPOSURE),('prints',KEYS,(5120,2144),80,0)]:
  seen=set();sha=[];prev=None
  for i in ids:
   p=ROOT/tag/f'{i:04d}.png'
   proof=json.loads(p.with_suffix('.json').read_text())
   assert proof['configuration']==checks and proof['frame']==i
   assert proof['sha256']==pathsha(p) and proof['size']==list(shape)
   assert proof['taps']==taps0 and proof['shutter']==shutter
   vp,eye=view(i,*shape)
   assert np.allclose(vp,proof['transform'],rtol=0.,atol=2e-6)
   with Image.open(p) as im:
    im.load()
    assert im.size==shape and im.mode=='RGB'
    digest=hashlib.sha256(im.tobytes()).hexdigest()
    assert digest not in seen
    seen.add(digest)
    img=np.asarray(im.resize((640,268),Image.Resampling.BOX),'f')
    assert 23<img.mean()<172 and img.std()>21
    if tag=='final4k':
     brightness.append(float(img.mean()))
     if prev is not None:average_steps.append(float(abs(img-prev).mean()))
     prev=img
    sha.append(f"{proof['sha256']}  {p.name}")
    pressure.append(proof['render_s'])
  assert len(seen)==len(ids)
  (ROOT/tag/'SHA256.txt').write_text('\n'.join(sha)+'\n')
 assert min(average_steps)>.4 and max(average_steps)<42
 sf=flow()
 u=np.array(list(sf.values()))
 assert np.max(u[:,0])<1.65
 t=positions(64)
 rho=np.corrcoef(t.T)
 assert abs(rho[0,2])<.06 and abs(rho[1,2])<.06
 info.update(count=119,size=[3840,1608],fps=24,decoded=119,unique=119,still_frames=KEYS,still_size=[5120,2144],camera_center_region_max_median_shutter_px=float(np.max(u[:,0])),camera_center_region_max_shutter_px=float(np.max(u[:,2])),pixel_taps=64,still_taps=80,time_to_xy_correlation=rho[2,:2].tolist(),luminance_bounds=[min(brightness),max(brightness)],frame_difference_bounds=[min(average_steps),max(average_steps)],render_runtime_seconds=round(sum(pressure),3),configuration=checks)
 board();compare()
 (ROOT/'READY.json').write_text(json.dumps(info,indent=2))
 print(json.dumps(info,indent=2))
if __name__=='__main__':run()
