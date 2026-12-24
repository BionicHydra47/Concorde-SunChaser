"""Report controls using fixed full-resolution image space and no resampling."""
from isolate import *
from PIL import ImageDraw
from sample_compare import contrast
def panel(root,names,output):
 w,h=896,460
 c=Image.new('RGB',(w*2+4,(h+20)*2),'#0c1521')
 pen=ImageDraw.Draw(c)
 for i,(name,item) in enumerate(names):
  x=i%2*(w+4);y=i//2*(h+20)
  with Image.open(root/name/item) as pic:
   assert pic.size==(896,460)
   c.paste(pic,(x,y+20))
  pen.text((x+8,y+3),name+' / '+item,fill='#e0e6ed')
 c.save(root/output,compress_level=2)
def main():
 allstats={}
 names=list(OPTIONS)
 for k,region in REGIONS.items():
  group=D/f'F{k:04}';stats={};arrays={};frames={};covers={}
  for name in names:
   p=group/name
   receipt=json.loads((p/'receipt.json').read_text())
   assert receipt['samples']==A.taps(k)
   assert receipt['linear_sha']==A.digest(p/'linear.npy')
   assert receipt['final_sha']==A.digest(p/'final.png')
   arr=arrays[name]=np.load(p/'linear.npy')
   alpha=covers[name]=np.load(p/'coverage.npy')
   assert arr.shape==(460,896,3) and np.isfinite(arr).all()
   assert np.all(alpha>=0) and np.all(alpha<=1)
   frames[name]=np.asarray(Image.open(p/'final.png')).astype('f')
   stats[name]=dict(fractional_coverage_pixels=int(np.sum((alpha>0)&(alpha<1))),linearly_mapped_rgb_p99=float(np.percentile(arr,99)),**contrast(frames[name]))
  assert np.array_equal(covers[names[3]],covers[names[4]]) and np.array_equal(covers[names[3]],covers[names[7]])
  assert np.array_equal(covers[names[6]],covers[names[5]]) and not stats[names[6]]['fractional_coverage_pixels']
  x,y,w,h=region
  with Image.open(ABASE/f'{k:04}.png') as im:assert np.array_equal(frames[names[0]],np.asarray(im.crop((x,y,x+w,y+h))))
  ref=np.load(group/names[6]/'gbuffer.npz')
  assert np.array_equal(ref['world_xyz_id'][:,:,3]>0,covers[names[6]]>0)
  pairs={}
  for i,j in [(0,1),(0,2),(1,3),(2,3),(3,4),(3,7),(4,5),(5,6)]:
   a,b=names[i],names[j]
   pairs[a[0]+b[0]]=dict(linear_mae=float(abs(arrays[a]-arrays[b]).mean()),rgb8_mae=float(abs(frames[a]-frames[b]).mean()),coverage_changed=int(np.sum(covers[a]!=covers[b])))
  allstats[str(k)]=dict(frame=k,region=region,samples=A.taps(k),variants=stats,changes=pairs)
  print(k,[(n,stats[n]['fractional_coverage_pixels'],stats[n]['p99']) for n in names],flush=True)
  print(pairs)
  for j,token in enumerate(['ABCD','EFGH']):
   for f,suffix in [('final.png','final'),('linear-display.png','linear')]:
    panel(group,[(name,f) for name in names[4*j:4*j+4]],f'{token}-{suffix}.png')
  panel(group,[(names[6],f) for f in ['depth.png','material.png','parts.png','normals.png']],'G-channels.png')
 (D/'metrics.json').write_text(json.dumps(allstats,indent=1),encoding='utf8')
if __name__=='__main__':main()
