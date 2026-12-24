"""Verifies the rendered image payload, shot continuity and the tracked 4K source IDs."""
from closeup import fingerprint,angle
from anchors import *
from motion import movement
from markers import sample
from concurrent.futures import ThreadPoolExecutor
from statistics import median
FINAL=HERE/'final4k'
def inspect(i):
 path=FINAL/f'{i:04}.png'
 log=read(path.with_suffix('.json'))
 assert log['k']==i and log['timeline']==416+i
 assert log['spp']==(80 if i<39 else 64) and log['quality']==3
 m,e=matrix(i)
 assert np.array_equal(m,np.asarray(log['vp'])) and np.allclose(e,log['eye'])
 assert log['exposure']==angle(i)
 assert log['cfg']==fingerprint()
 assert log['sha256']==pathsha(path)
 with Image.open(path) as im:
  assert im.mode=='RGB' and im.size==(3840,1608)
  raw=np.asarray(im)
  assert raw.shape==(1608,3840,3) and raw.dtype=='uint8'
  rgb=hashlib.sha256(raw.tobytes()).hexdigest()
  small=im.resize((640,268),Image.Resampling.LANCZOS)
  gray=np.asarray(im.convert('L'))
  hist=np.bincount(gray.ravel(),minlength=256)
  assert hist[0]/gray.size<.10 and hist[255]/gray.size<.002
  assert gray.std()>22.
  step=np.abs(np.diff(gray[::6].astype('i2'),axis=1))
  p=np.percentile(step,[90,99,99.9])
  sha=log['sha256']
  row=dict(frame=i,timeline=i+416,spp=log['spp'],shutter=log['exposure'],mean=float(gray.mean()),std=float(gray.std()),edge_percentiles=p.tolist(),pure_white_px=int(hist[255]),pure_black_px=int(hist[0]),sha256=sha,rgb_sha256=rgb,render_sec=log['shot'])
 return row,small
def timings():
 with (HERE/'tracking.csv').open(encoding='utf8') as f:rows=list(csv.DictReader(f))
 assert len(rows)==59
 for name,first,last in [('nozzle',0,28),('skin',0,18),('rivet',21,58)]:
  assert [int(rec['frame']) for rec in rows if rec[name+'_visible']=='1']==list(range(first,last+1))
  if name=='skin':continue
  keys=[('nozzle' if name=='nozzle' else 'cap')+'_'+t for t in ('left','top','right','bottom')]
  a=np.array([[float(rec[q]) for q in keys] for rec in rows[first:last+1]])
  assert (np.diff(a[:,[0,2]],axis=1)>0).all() and (np.diff(a[:,[1,3]],axis=1)>0).all()
  assert np.max(np.abs(np.diff(a,axis=0,n=2)))<8
 for key,record in read(HERE/'sight.json').items():assert not record['bad_frames']
 sharp={}
 for key,t0,t1 in [('inner_exit',0,28),('outer_exit',0,28),('rivet',21,58)]:
  samples=[]
  for i in range(t0,t1+1):
   xy=[project(matrix(i+u*angle(i))[0],targets()[key]) for u in [-.5,.5]]
   samples.append(float(np.linalg.norm(xy[1]-xy[0])))
  sharp[key]=dict(median=median(samples),maximum=max(samples),first=t0,last=t1)
 return sharp
def verify():
 movement();summary=timings()
 assert sorted(p.name for p in FINAL.glob('*.png'))==[f'{i:04}.png' for i in range(59)]
 fingerprint()
 with ThreadPoolExecutor(max_workers=3) as pool:check=list(pool.map(inspect,range(59)))
 frames=[v[0] for v in check]
 assert len(set(r['rgb_sha256'] for r in frames))==59
 contact=Image.new('RGB',(1920,280*5),'#0a1117')
 draw=ImageDraw.Draw(contact)
 for j,i in enumerate([0,5,10,13,17,19,21,24,28,32,37,42,47,53,58]):
  x=640*(j%3);y=280*(j//3)
  contact.paste(check[i][1],(x,y));draw.text((x+6,y+267),f'F{416+i}  /  {i:04}',fill='#d4e4ed')
 contact.save(HERE/'keyframes.jpg',quality=97,subsampling=0)
 delta=[]
 luma=[]
 for i,(r,pic) in enumerate(check):
  b=np.asarray(pic,dtype='i2')
  if i:
   diff=float(np.abs(b-previous).mean())
   delta.append(diff)
   assert diff>.38
  previous=b
  luma.append(r['mean'])
 nxt=np.asarray(Image.open(WING/'final4k/0000.png').resize((640,268),Image.Resampling.LANCZOS),'i2')
 seam=float(np.abs(nxt-previous).mean())
 verify_scores=read(HERE/'motion-qa.json')
 output=dict(complete=True,rgb=(3840,1608),span=(416,474),frames=len(frames),unique_RGB_frames=59,duration_seconds=59/24,
  luma=[min(luma),max(luma)],spatial_exposure_motion_px=summary,neighbor_RGB_MAE_640px=[min(delta),max(delta)],
  transition_RGB_MAE_640px=seam,projection=verify_scores,records=frames)
 sample()
 (HERE/'ready.json').write_text(json.dumps(output,indent=1),'utf8')
 print({q:v for q,v in output.items() if q not in ['projection','records']})
if __name__=='__main__':verify()
