"""Offline shot acceptance: actual image files, original RGB match, physical camera and temporal checks."""
from ignition import *
from review import review,detail
import handoff
def main():
 src=D/'frames'
 expected=[f'{i:04}.png' for i in range(178)]
 assert sorted(f.name for f in src.glob('*.png'))==expected
 cs,fs,ref=shaders()
 handoff.src.source_time=handoff.clock
 camera_check()
 gate=handoff.final_grade()
 wantcs=cs.replace('#version 430','#version 430\n#define LEAF 10\n#define PROOF 1\n')
 expected_hash=m.sha(wantcs.encode())
 seen=set();photos=[]
 unique=set();prev=None;stepping=[];spp=[];switches=[]
 for i in range(178):
  name=src/f'{i:04}.png'
  r=json.loads(name.with_suffix('.json').read_text())
  assert r['index']==i and r['file_sha256']==digest(name)
  with Image.open(name) as img:
   assert img.mode=='RGB' and img.size==(2560,1072)
   image_digest=m.sha(img.tobytes())
   assert image_digest not in unique
   unique.add(image_digest)
   pix=np.asarray(img.resize((480,201),Image.Resampling.BOX)).astype('f')
  if i<124:
   assert r['geometry_sha256']==ref['geometry_sha256'] and r['triangles']==486632 and r['nonfinite']==0
   assert r['compute_sha256']==expected_hash and r['grade_sha256']==m.sha((gate if i>=95 else fs).encode())
   if i>=95: assert r['final_camera_revision']==handoff.revision()
   if i>=119: assert r['source_pose']==i+349
   assert r['sky_sha256']==ref['sky_sha256']
   assert r['max_secondary']==(6 if i>=21 else 0) and r['spp']>= (96 if i>=21 else 32)
   cp=pose(i)
   for k,val in cp.items():assert np.allclose(val,r['camera'][k],atol=1.e-8)
   assert r['camera']['cam'][0] < -20.117954 and r['shutter_frames']==.34
   seen.add(r['revision']);spp.append(r['spp'])
   if i>=119:switches.append(r['handoff_mean_abs'])
  else:
   assert image_digest==r['canonical']==REF[i+349]['canonical_rgb24_sha256'] and (i+349)==r['source_pose']
  bb=np.mean(pix,axis=2)
  assert 8.0<float(bb.mean())<205.0 and np.std(bb)>3.5,(i,float(bb.mean()),float(np.std(bb)))
  lum=[float(np.mean(b)) for b in np.moveaxis(pix,2,0)]
  red=float(np.mean((pix[:,:,0]-pix[:,:,2]>60)&(pix[:,:,0]>128)))
  br=float(np.mean((bb>246)))
  assert br<.08,(i,br)
  if prev is not None:stepping.append((i,float(np.mean(abs(pix-prev)))))
  prev=pix
  photos.append(dict(frame=i,rgb=image_digest,mean=lum,red_fraction=red,clip=br))
 assert len(seen)==1
 assert photos[59]['red_fraction']>photos[53]['red_fraction']+.15
 assert photos[69]['red_fraction']>photos[59]['red_fraction']
 assert max(switches)<5.0 and dict(stepping)[124]<12.
 assert max(v for i,v in stepping)<34,(sorted(stepping,key=lambda x:-x[1])[:6])
 assert min(v for i,v in stepping)>.05
 write(D/'frames-audit.json',photos)
 write(D/'QC.json',dict(frames=178,fps=24,dimensions=[2560,1072],unique_rgb=len(unique),exact_source_rgb_matches=54,
     first_native=473,last_native=526,frame_of_ignition=59,matched_camera=True,source_shaders=[ref['compute_sha256'],ref['grade_sha256']],
     shader_hashes=[expected_hash,m.sha(fs.encode()),m.sha(gate.encode())],triangles=486632,source_mesh=ref['geometry_sha256'],min_max_spp=[min(spp),max(spp)],max_secondary=6,
     final_seam_raw_mae=switches,final_seam_temporal={i:v for i,v in stepping if 118<=i<=125},peak_luma_step=sorted(stepping,key=lambda x:-x[1])[:12],min_luma_step=sorted(stepping,key=lambda x:x[1])[:5],
     mean_rgb_minmax=[min(np.mean(q['mean']) for q in photos),max(np.mean(q['mean']) for q in photos)],
     implementation_hash={p:digest(D/p) for p in ['ignition.py','surface.glsl','layers.glsl','handoff.py','check.py']},audit_hash=digest(D/'frames-audit.json')))
 board(src,[52,54,55,56,57,58,59,60,61,62,63,67,120,122,123,124],'join.jpg',384)
 board(src,[0,7,16,25,31,39,46,51,53,56,59,66,72,77,83,91,97,101,108,116,120,123,124,133,135,147,162,177],'contact.jpg',480)
 detail('frames',[22,44,59,79,89,99,113,123])
 print('Verified 178/178 frames and 54 source matches. Peak steps',sorted(stepping,key=lambda x:-x[1])[:5])
if __name__=='__main__':main()
