"""Measure the same native, moving regions across two exposure choices."""
from crops import *
import json
def contrast(arr):
 # Mean of stronger local gradients, measured in luminance per native pixel.
 y=np.asarray(arr).astype(np.float32)@np.array([.2126,.7152,.0722],dtype='f')
 grad=np.hypot(np.diff(y,axis=0)[:,:-1],np.diff(y,axis=1)[:-1])
 return {'p99':round(float(np.quantile(grad,.99)),3),'p95':round(float(np.quantile(grad,.95)),3),'rms':round(float(np.mean(grad**2)**.5),3)}
def compare(a,b,name_out=None):
 name_out=name_out or b+"-ab"
 w,h=826,296
 img=Image.new('RGB',(2*w+3,4*h+9),'#112030')
 info={}
 for i,j in enumerate([0,1,3,4]):
  f,x,y=samples[j]
  info[f]={}
  for col,name in enumerate([a,b]):
   with Image.open(ROOT/name/f'{f:04}.png') as src:
    assert src.size==(3840,1608)
    crop=src.crop((x-w//2,y-h//2,x+w//2,y+h//2))
    img.paste(crop,((w+3)*col,i*(h+3)))
    info[f][name]=contrast(crop)
 img.save(ROOT/f'{name_out}.png',compress_level=2)
 print(json.dumps(info,indent=1))
 (ROOT/f'{name_out}.json').write_text(json.dumps(info,indent=1),encoding='utf8')
if __name__=='__main__':compare(*sys.argv[1:])
