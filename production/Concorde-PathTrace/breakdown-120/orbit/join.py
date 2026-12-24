"""Inspect the native blue-to-orbit handoff. Inputs are only read from sender's folder."""
from pathlib import Path
import numpy as np
from PIL import Image
import json,hashlib
D=Path(__file__).resolve().parent
def sha(raw):return hashlib.sha256(raw).hexdigest()
def main():
 rows=[];rgb=[]
 board=Image.new('RGB',(960*2+4,402*3+8),'#121a2b')
 for j,i in enumerate(range(-3,3)):
  base=(D.parent/'blueprint' if i<0 else D)/'final4k'
  n=119+i if i<0 else i
  img=base/f'{n:04}.png'
  rec=json.loads((base/'receipts'/f'{n:04}.json').read_text(encoding='utf8'))
  with Image.open(img) as p:
   assert p.size==(3840,1608) and p.mode=='RGB' and sha(p.tobytes())==rec['rgb']
   small=p.resize((960,402),Image.Resampling.LANCZOS)
   board.paste(small,((j%2)*964,(j//2)*406))
   a=np.asarray(small,dtype=np.float32)
  row={'source':str(img.relative_to(D.parent)),'rgb':rec['rgb'],'mean':float(a.mean())}
  if rgb:row['delta_rgb']=float(abs(a-rgb[-1]).mean())
  rgb.append(a);rows.append(row)
 d=[r['delta_rgb'] for r in rows[1:]]
 ratio=d[2]/(.5*(d[1]+d[3]))
 result={'frames':rows,'boundary_ratio_to_adjacent_RGB_delta':round(ratio,4)}
 print(result)
 (D/'join.json').write_text(json.dumps(result,indent=1),encoding='utf8')
 board.save(D/'join.jpg',quality=96,subsampling=0)
 assert .40<ratio<2.5
if __name__=='__main__':main()

