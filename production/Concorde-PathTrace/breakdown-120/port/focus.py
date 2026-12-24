"""At a fixed projection compare the amount of edge detail in the glass mount.
Do not use a global sharpening filter. Both cameras use the same physical geometry."""
from port import *
def plate(p):
 a=Image.open(p).convert('RGB')
 assert a.size==(3840,1608)
 return a
def brightness(y):
 a=np.asarray(y.convert('L')).astype('f')
 d0=np.abs(np.diff(a,axis=0));d1=np.abs(np.diff(a,axis=1))
 return np.maximum(d0[:,:-1],d1[:-1])
def compare():
 frames=[41,80,106];out=Image.new('RGB',(1728,len(frames)*373),(12,14,16));d=ImageDraw.Draw(out)
 result=[]
 for j,i in enumerate(frames):
  focal=lens.load(HERE/f'glaze4k/meta/{i:04}.json')['camera']
  refined=lens.load(HERE/f'releaseTest/meta/{i:04}.json')['camera']
  for k in ['cam','up','right','fw','scale','portXYR']:
   assert np.allclose(focal[k],refined[k])
  x,y,r=focal['portXYR']
  if i>50:x+=r*1.4
  w,h=864,344
  left=round(max(0,min(3840-w,x-w/2)))
  top=round(max(0,min(1608-h,y-h/2)))
  bound=left,top,left+w,top+h
  for k,key in enumerate(('glaze4k','releaseTest')):
   crop=plate(HERE/key/f'{i:04}.png').crop(bound)
   ed=brightness(crop)
   p=float(np.percentile(ed,99.8))
   result.append(dict(frame=i,source=key,region=bound,p998_grad=p,peak=float(ed.max())))
   out.paste(crop,(k*w,j*373))
   d.text((k*w+5,j*373+350),f'{i} / {key} / edge contrast p99.8 {p:.2f}')
 out.save(HERE/'focus.jpg',quality=98,subsampling=0)
 (HERE/'focus.json').write_text(json.dumps(result,indent=1))
 return result
if __name__=='__main__':print(compare())
