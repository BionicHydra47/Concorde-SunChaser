"""Check both native passes. Promote after explicit image review; keep original files and hashes."""
from edgepass2 import *
from pathlib import Path
import shutil,os
def original(k,meta=False):
 dest=f'{k:04d}.'+('json' if meta else 'png')
 archive=A/dest
 if archive.is_file():return archive
 return (RECEIPTS if meta else TARGET)/dest
def candidate(k,meta=False):
 return B/(f'{k:04d}.'+('json' if meta else 'png'))
def stats(im):
 a=np.asarray(im.crop((1140,1360,2700,1608))).astype('i2')
 r,g,b=a.transpose(2,0,1)
 orange=(r>=70)&(r-g>23)&(g-b>=16)&(g>=60)
 # A bright 17-pixel patch catches a flashed horizontal rib as well as large deck faces.
 n=17
 integral=np.pad(np.cumsum(np.cumsum(orange.astype('i4'),0),1),((1,0),(1,0)))
 count=integral[n:,n:]-integral[n:,:-n]-integral[:-n,n:]+integral[:-n,:-n]
 return dict(orange=int(orange.sum()),mean=round(float(a.mean()),4),patches=int((count>n*n*.92).sum()))
def analyze():
 info=json.loads((E/'pass.json').read_bytes())
 assert info['files']==corrected_signature() and info['frames']==covered_frames()
 assert info['base']==json.loads((ROOT/'render-inputs.json').read_bytes())['digest']
 assert info['effective_source']==fingerprint(dict(base=info['base'],delta=info['files']))
 results={}
 board=Image.new('RGB',(2*750,6*150))
 for k in range(34,40):
  p=original(k)
  is_new=k in info['frames']
  q=candidate(k) if is_new else p
  if is_new:
   new=json.loads(candidate(k,True).read_bytes());old=json.loads(original(k,True).read_bytes())
   assert new['effective_source']==info['effective_source'] and new['source']==old['source']==info['base']
   assert new['supersedes_sha256']==old['sha256']==digest(p)
   assert new['sha256']==digest(q)
   for key in ['pose','frame','reveal','global_frame','width','height','section','samples','gpu']:
    assert new[key]==old[key]
  with Image.open(p) as before,Image.open(q) as after:
   assert before.size==after.size==(3840,1608) and before.mode==after.mode=='RGB'
   d=np.max(abs(np.asarray(before).astype('i2')-np.asarray(after).astype('i2')),axis=2)
   oldstats,newstats=stats(before),stats(after)
   m=dict(before=oldstats,after=newstats,changed=int(np.count_nonzero(d)),upper_diff_max=int(d[:1310].max()),
          upper_mean_abs=round(float(d[:1310].mean()),5),upper_more_2=int((d[:1310]>2).sum()))
   print(k,m,flush=True)
   results[k]=m
   for col,im in enumerate([before,after]):
    board.paste(im.crop((1170,1308,2670,1608)).resize((750,150),Image.Resampling.LANCZOS),(750*col,150*(k-34)))
 board.save(E/'comparison.jpg',quality=97,subsampling=0)
 (E/'comparison.json').write_text(json.dumps(results,indent=1))
 for k,r in results.items():
  assert r['after']['orange']<18000 and r['after']['patches']==0,(k,r)
  assert r['upper_diff_max']==0,(k,r)
  if r['before']['orange']>40000:assert r['after']['orange']<r['before']['orange']*.25
 return results
def promote():
 results=analyze()
 A.mkdir(exist_ok=True)
 changed=[]
 for k in covered_frames():
  for dest,meta in ((TARGET,False),(RECEIPTS,True)):
   c=candidate(k,meta)
   p=dest/c.name
   assert p.resolve().parent==dest.resolve() and dest.resolve().is_relative_to(ROOT.resolve())
   assert c.resolve().parent==B.resolve() and B.resolve().is_relative_to(ROOT.resolve())
   old=A/c.name
   if not old.exists():
    shutil.copyfile(p,old)
    assert digest(old)==digest(p)
   if digest(p)==digest(c):continue
   assert digest(p)==digest(old)
   swap=E/(c.name+'.verified')
   shutil.copyfile(c,swap)
   assert digest(swap)==digest(c)
   os.replace(swap,p)
   assert digest(p)==digest(c)
   changed.append(p.name)
 print('Archived and installed',changed)
 return verify_installed()
def verify_installed():
 for k in covered_frames():
  for dest,meta in ((TARGET,False),(RECEIPTS,True)):
   c=candidate(k,meta)
   assert digest(dest/c.name)==digest(c)
   assert (A/c.name).is_file()
 return json.loads((E/'pass.json').read_bytes())
if __name__=='__main__':
 if '--promote' in sys.argv:promote()
 else:analyze()
