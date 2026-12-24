"""Compare the trial and final native 4K samples. No scaling, no grading."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,numpy as np
B=Path(__file__).resolve().parent
tests=[('bank',0,527,(2450,745)),('bank',51,578,(1320,862)),('flyby',33,671,(1050,455)),('crescent',49,764,(1790,806))]
w,h=892,358
sheet=Image.new('RGB',(2*w+4,4*(h+34)),'#0b0f15'); d=ImageDraw.Draw(sheet)
F=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',19)
out=[]
for i,(name,j,f,(cx,cy)) in enumerate(tests):
 box=(cx-w//2,cy-h//2,cx+w//2,cy+h//2)
 for k,mode in enumerate(['test4k/'+name, name+'4k']):
  p=B/mode/f'{j:04d}.png'
  meta=json.loads(p.with_suffix('.json').read_text('utf8'))
  with Image.open(p) as im:
   crop=im.crop(box)
   y=np.asarray(crop,dtype='f')@np.array([.2126,.7152,.0722],'f')
   vals=np.lib.stride_tricks.sliding_window_view(y,(3,3)).reshape(h-2,w-2,9)
   excess=vals[:,:,4]-np.maximum(vals[:,:,:4].max(-1),vals[:,:,5:].max(-1))
   isolated=int((excess>=8).sum())
   out.append(dict(frame=f,file=p.relative_to(B).as_posix(),box=box,spp=meta['spp'],pixels=excess.size,isolated=isolated,peak_excess=round(float(excess.max()),3)))
   xx=k*(w+4);yy=i*(h+34)
   sheet.paste(crop,(xx,yy+34)); d.text((xx+10,yy+6),f"F{f:04d}     {'PILOT' if not k else 'FINAL'}     {meta['spp']:4} SPP     ISOLATED PEAKS > = 8   {isolated:5}     1:1",font=F,fill='#fb9b54' if not k else '#c8ebfb')
 assert out[-1]['isolated']<out[-2]['isolated'],(f,out[-2:])
sheet.save(B/'details.png')
(B/'details.json').write_text(json.dumps(dict(metric='Each highlighted count is an interior pixel at least 8 luma codes brighter than all eight neighbours; these can include true highlights as well as noise. Threshold is held constant; both images are at 1:1 display pixels.',examples=out),indent=2),encoding='utf8')
print([(r['frame'],r['spp'],r['isolated']) for r in out])
