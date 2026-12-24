"""Zero-copy input checks and full decode of D10 reveal. No GL context used."""
from render import ROOT,digest,version,contact,TAKES
from move import camera,transforms,match,taps,cine,SRC
from PIL import Image, ImageDraw
import json,hashlib,numpy as np,argparse
def native_contact(d,pairs,stem):
 w,h=840,392
 sheet=Image.new('RGB',(w*2+3,(h+19)*((len(pairs)+1)//2)),(9,14,20))
 marker=ImageDraw.Draw(sheet)
 for j,(f,x,y) in enumerate(pairs):
  pt=(j%2*(w+3),j//2*(h+19))
  with Image.open(d/f'{f:04}.png') as im:
   assert im.mode=='RGB' and im.size==(3840,1608)
   assert x>=0 and y>=0 and x+w<=im.width and y+h<=im.height
   sheet.paste(im.crop((x,y,x+w,y+h)),pt)
  marker.text((pt[0]+7,pt[1]+h+3),f'F{f:03} / ( {x:d}, {y:d} )     1:1  /  {w} x {h}',fill=(218,224,227))
 sheet.save(ROOT/f'{stem}.png',compress_level=3)
def cards(d):
 stem=d.name+'-'
 native_contact(d,[(0,1020,625),(8,2490,566),(27,1640,565),(48,2080,110),(66,1915,1070),(84,1183,675),(105,2190,120),(118,1942,674)],stem+'body')
 native_contact(d,[(119,931,581),(133,1690,475),(145,760,587),(145,1810,650),(152,2210,458),(152,1570,600),(168,807,432),(177,1590,576)],stem+'tube')
def report(d,complete):
 v=json.loads((d/'version.json').read_text())
 assert v['versions']==version()
 assert v['width']==3840 and v['trace'] and v['samples'] is None
 indices=sorted(int(p.stem) for p in d.glob('*.png'))
 if complete:assert indices==list(range(178))
 assert indices
 digests=set();rows=[];prev=None
 for index in indices:
  p=d/f'{index:04}.png'
  met=json.loads((d/'receipts'/f'{index:04}.json').read_text())
  assert met['k']==index and met['spp']==taps(index) and met['png']==digest(p),index
  with Image.open(p) as im:
   assert im.mode=='RGB' and im.size==(3840,1608)
   raw=hashlib.sha256(im.tobytes()).hexdigest()
   assert met['rgb']==raw and raw not in digests
   digests.add(raw)
   full=np.asarray(im.convert('L'))
   low=np.asarray(im.resize((480,201),Image.Resampling.BOX),dtype=np.int16)
  hp=full[:,1:].astype('i2')-full[:,:-1]
  edge=np.bincount(np.abs(hp.ravel()),minlength=256).cumsum()
  sharp=int(np.searchsorted(edge,.995*edge[-1]))
  diff=0. if prev is None else float(abs(low-prev).mean())
  luma=float(full.mean())
  hot=float((full>=254).mean())
  assert 7<luma<216 and hot<.10,(index,luma,hot)
  if complete and index>0:
   assert diff>.001,(index,diff)
   assert diff<105 or index==119,(index,diff)
  rows.append(dict(frame=index,meanY=round(luma,3),clipY=round(hot,7),edge_percentile_995=sharp,
                 difference_480=round(diff,4),png=met['png'],rgb=raw,seconds=met['seconds'],spp=met['spp'],bytes=p.stat().st_size))
  prev=low
 results=dict(count=len(rows),unique=len(digests),size=[3840,1608],rgb8=True,source_mesh='D10',
              complete=complete,duration=len(rows)/24,fps=24,source_triangles=1126392,moving_parts=805,
              elapsed_gpu_render_seconds=round(sum(q['seconds'] for q in rows),3),
              bytes=sum(q['bytes'] for q in rows),largest_changes=[(r['frame'],r['difference_480']) for r in sorted(rows,key=lambda x:-x['difference_480'])[:10]],
              luma=[min(r['meanY'] for r in rows),max(r['meanY'] for r in rows)],versions=v['versions'],frames=rows)
 if complete:
  motion=json.loads((ROOT/'path-qc.json').read_text())
  assert motion['upper_envelope']<.965 and motion['nearest']['clearance_capped_2m']>.17
  results['lens_model']=dict(aperture_scale=.045,max_shutter_smear99_px=max(r['smear_p99'] for r in motion['sampling']),
       tunnel_max_shutter_smear99_central_px=max(r['smear_centre_p99'] for r in motion['sampling'][119:]),
       camera_clearance_model_units=motion['nearest']['clearance_capped_2m'])
  assert np.array_equal(camera(118)[0],match.camera(-1)[0])
  results['orbit_minus_one_match']=True
  contact(d,TAKES,ROOT/'contact.jpg',cols=5,pw=556)
  (ROOT/'frames.sha256').write_text(''.join(f"{r['png']}  final4k/{r['frame']:04}.png\n" for r in rows))
  for i in [0,58,85,118,135,151,173]:
   print(i,rows[i]['meanY'],rows[i]['edge_percentile_995'])
 name='QC.json' if complete else d.name+'-test.json'
 (ROOT/name).write_text(json.dumps(results,indent=1))
 print({k:x for k,x in results.items() if k not in ('frames','versions')})
 return results
if __name__=='__main__':
 ap=argparse.ArgumentParser()
 ap.add_argument('--folder',default='final4k')
 ap.add_argument('--partial',action='store_true');ap.add_argument('--cards',action='store_true')
 cfg=ap.parse_args();d=ROOT/cfg.folder
 status=report(d,not cfg.partial)
 if cfg.cards or not cfg.partial:cards(d)
