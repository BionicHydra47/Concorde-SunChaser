"""Per-shot image QC. This utility only reads the new independently rendered frames."""
from native4k import *
from ignition import board
from PIL import ImageDraw
def panel(folder,idx,title,width=480,c=3):
 rows=(len(idx)+c-1)//c
 h=round(width*67/160)
 im=Image.new('RGB',(width*c,(h+24)*rows),(9,16,22))
 d=ImageDraw.Draw(im)
 for j,n in enumerate(idx):
  file=folder/f'{n:04}.png'
  if not file.is_file():continue
  x=j%c*width;y=j//c*(h+24)
  with Image.open(file) as src:im.paste(src.resize((width,h),Image.Resampling.LANCZOS),(x,y))
  d.text((x+7,y+h+4),f'{n:03}     {n/24:06.3f} s',fill=(222,226,232))
 im.save(D/f'{title}.jpg',quality=96,subsampling=0)
def pilots(folder):
 indices=[0,29,53,59,95,116,124,151,177]
 panel(folder,indices,'proof4k',610)
 frames=[]
 for f,x,y in [(29,920,835),(53,1300,694),(59,1086,376),(95,973,523),(116,1570,676),(124,2480,366),(151,1404,765),(177,1333,730)]:
  p=folder/f'{f:04}.png'
  if not p.is_file():continue
  w,h=674,290
  crops=[]
  for file in [p.parent/'raw'/p.name,p]:
   with Image.open(file) as src:crops.append(src.crop((x,y,x+w,y+h)))
  frames.append(crops)
 if frames:
  out=Image.new('RGB',(w*2,h*len(frames)))
  for j,ims in enumerate(frames):
   for k,im in enumerate(ims):out.paste(im,(w*k,h*j))
  out.save(D/'proof4k-detail.jpg',quality=98,subsampling=0)
 stats=[]
 for i in indices:
  p=folder/f'{i:04}.png'
  if p.exists():
   info=json.loads(p.with_suffix('.json').read_text())
   print(i,info['frame_time'],p.stat().st_size)
   stats.append([info['frame_time'],p.stat().st_size])
 if stats:print('avg',np.mean(stats,axis=0))
def verify(folder):
 cs,fs,fil,ref=sources()
 basis=PT/'vnext/finish/STUDY-222-581-sources.json'
 old={r['frame']:r for r in json.loads(basis.read_text('utf8'))}
 anchors={}
 for key in [443,446,*range(473,527)]:
  original=Path(old[key]['proof'])
  p=PT/original.relative_to(r'C:\Users\LOCAL_USER\Concorde-PathTrace') if not original.is_relative_to(PT) else original
  assert p.resolve().is_relative_to(PT) and p.suffix=='.json'
  previous=json.loads(p.read_text('utf8'))
  assert previous['frame']==key and previous['sha256']==old[key]['sha256']
  assert previous['geometry_sha256']==ref['geometry_sha256'] and previous['compute_sha256']==ref['compute_sha256']
  anchors[{443:53,446:59}.get(key,key-349)]=previous['camera']
 cs=cs.replace('#version 430','#version 430\n#define LEAF 10\n#define PROOF 1\n')
 expected=m.sha(cs.encode()),m.sha(fs.encode()),m.sha(fil.encode()),ref['sky_sha256']
 rev=revision()
 report=[];steps={};hashes=set();prior=None
 images=sorted(folder.glob('*.png'))
 assert [p.name for p in images]==[f'{n:04}.png' for n in range(178)]
 for i,p in enumerate(images):
  row=json.loads(p.with_suffix('.json').read_text())
  assert row['index']==i and row['revision']==rev
  assert row['file_sha256']==digest(p)
  assert row['geometry_sha256']==ref['geometry_sha256'] and row['triangles']==486632
  assert tuple(row[k] for k in ['compute_sha256','lens_sha256','resolve_sha256','sky_sha256'])==expected
  assert row['sample_table_sha256']==ref['net_sha256']
  assert row['dims']==[3840,1608] and row['spp']>=(64 if i<21 else 256)
  assert row['max_secondary']==(0 if i<21 else 6) and row['nonfinite']==0
  assert abs(row['shutter']-shutter(i))<1.e-8
  assert row['native_paths']==3840*1608*row['spp']
  assert row['environment']==(None if i<21 else [4096,2048])
  cp=sample_pose(i,0.)
  for k,val in cp.items():assert np.allclose(row['camera'][k],val,atol=1.e-8)
  if i in anchors:
   assert row['camera']==anchors[i],i
  for dt in [-.5*shutter(i),.5*shutter(i)]:
   a=sample_pose(i,dt)
   mat=np.stack([a['fw'],a['right'],a['up']])
   assert a['cam'][0]<-20.117954 and np.max(abs(mat@mat.T-np.eye(3)))<1.e-5
   assert abs(float(a['power']))<=1.01
  if i>=124:
   assert row['reference_time']==i+349
   cam=m.setup_pose(m.burnE.shot('ignition',i-94) if i<=134 else m.burnE.shot('strike',i-135))
   assert all(np.allclose(row['camera'][k],cam[k],atol=1.e-7) for k in cam)
  with Image.open(p) as a:
   assert a.mode=='RGB' and a.size==(3840,1608)
   h=m.sha(a.tobytes());assert h not in hashes;hashes.add(h)
   pix=np.asarray(a.resize((640,268),Image.Resampling.BOX)).astype('f')
  y=pix.mean(2)
  mean=float(y.mean());dev=float(y.std())
  red=float(np.mean((pix[:,:,0]-pix[:,:,2]>60)&(pix[:,:,0]>128)))
  clip=float(np.mean(y>246))
  assert 8<mean<205 and dev>3.5 and clip<.08,(i,mean,dev,clip)
  if prior is not None:steps[i]=float(np.abs(pix-prior).mean())
  prior=pix
  report.append(dict(frame=i,rgb_sha256=h,size_bytes=p.stat().st_size,mean=mean,std=dev,red_fraction=red,white_clipping=clip,spp=row['spp'],wall_s=row['frame_time']))
 assert report[59]['red_fraction']>report[53]['red_fraction']+.15
 assert report[69]['red_fraction']>report[59]['red_fraction']
 assert min(steps.values())>.05 and max(steps.values())<34,sorted(steps.items(),key=lambda v:-v[1])[:5]
 assert max(steps[i] for i in [123,124,125,133,134,135,136])<12
 summary=dict(count=178,fps=24,dimensions=[3840,1608],native_generated=178,unique_RGB=len(hashes),reference_camera_frames=[124,177],
     inputs=['CloudA airframe','cowl-r2 geometry','deck geometry','Adrar relief','Sahel cloud volume','production camera equations','native Sobol 32D table'],
     frame_time_s=sum(q['wall_s'] for q in report),bytes=sum(q['size_bytes'] for q in report),primary_paths=sum(q['spp'] for q in report)*3840*1608,triangles=486632,
     verified_geometry=ref['geometry_sha256'],verified_compute_lens_resolve_sky=expected,engine_revision=rev,old_camera_agreement_frames=sorted(anchors.keys()),old_metadata_table=digest(basis),
     luma_min_max=[min(x['mean'] for x in report),max(x['mean'] for x in report)],steps_large=sorted(steps.items(),key=lambda v:-v[1])[:10],
     steps_small=sorted(steps.items(),key=lambda v:v[1])[:6],ignition_f59=[report[i]['red_fraction'] for i in [53,59,69]],
     cut_steps={k:steps[k] for k in [21,51,53,59,60,74,98,119,123,124,134,135,136,177]})
 write(D/'frames4k.json',report)
 summary['frame_list_hash']=digest(D/'frames4k.json')
 write(D/'QC4k.json',summary)
 panel(folder,[0,10,19,28,36,46,53,56,59,62,69,78,85,91,97,104,108,114,120,124,134,145,155,177],'contact4k',485,4)
 panel(folder,[51,52,53,54,56,57,58,59,60,61,62,63,120,123,124,125,133,134,135,136],'motion4k',398,4)
 print(json.dumps(summary,indent=2))
if __name__=='__main__':
 if '--test' in sys.argv:pilots(D/'test4k')
 else:verify(D/'final4k')
