from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import numpy as np
import json
D=Path(__file__).resolve().parent
OUT=D/'final4k'
FRAMES=[(75,1268,873),(239,365,645),(239,1376,468),(296,288,714)]
FONT=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',16)
def detail():
    w,h=1060,552
    proof=Image.new('RGB',(w*2,2*(h+32)),(12,18,25));draw=ImageDraw.Draw(proof)
    rows=[]
    for i,(key,x,y) in enumerate(FRAMES):
        img=Image.open(OUT/f'{key:04d}.png')
        assert img.size==(3840,1608)
        box=(x,y,x+w,y+h); tile=img.crop(box)
        anchor=(i%2*w,i//2*(h+32));proof.paste(tile,anchor)
        draw.text((anchor[0]+12,anchor[1]+h+8),f'F{key:03}   /   3840 x 1608   /   512 spp   /   1:1   /   {x}, {y}',font=FONT,fill='#F2DBB3')
        ref=D/'sample4kA'/f'{key:04}.png'
        ref1=np.asarray(Image.open(ref).crop(box),np.float32)
        newer=np.asarray(tile,np.float32)
        delta=np.abs(newer-ref1)
        rows.append({'key':key,'box':box,'mae_rgb_codes':float(delta.mean()),'p99_abs':float(np.percentile(delta,99)), 'p999_abs':float(np.percentile(delta,99.9))})
    proof.save(D/'wing4k-1to1.png')
    (D/'wing4k-delta.json').write_text(json.dumps(rows,indent=2),encoding='utf8')
    print(json.dumps(rows,indent=2))
if __name__=='__main__':detail()
