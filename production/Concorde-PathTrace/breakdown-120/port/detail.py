"""Unscaled detail strips of fasteners, lens glare, and the solar limb."""
from port import *
def strips(dst,ns,filename):
 stamps=Image.new('RGB',(1920,252*len(ns)),(14,17,22))
 d=ImageDraw.Draw(stamps)
 for j,i in enumerate(ns):
  p=dst/f'{i:04}.png'
  rec=lens.load(p.with_suffix('.json') if p.with_suffix('.json').exists() else dst/'meta'/f'{i:04}.json')
  with Image.open(p) as im:
   W,H=im.size
   x,y,r=rec['camera']['portXYR']
   lx,ly,lr,lf=rec['camera']['portField']
   pts=[(x-min(r*1.545,.38*W),y),(min(W-350,x+r),y),(lx+lr,H-ly)]
   if i<45:pts=[(W*.35,H*.36),(x,y),(W*.65,H*.52)]
   if i>182:pts=[(lx-lr,H-ly),(lx,H-ly-lr),(lx+lr,H-ly)]
   for k,(cx,cy) in enumerate(pts):
    tx=min(W-640,max(0,round(cx-320)));ty=min(H-225,max(0,round(cy-112)))
    img=im.crop((tx,ty,tx+640,ty+225))
    stamps.paste(img,(640*k,j*252))
    d.text((640*k+8,j*252+230),f'F{i:03}  ({tx}, {ty})  1:1')
 stamps.save(HERE/filename,quality=98,subsampling=0)
if __name__=='__main__':
 strips(HERE/sys.argv[1],list(map(int,sys.argv[2].split(','))),sys.argv[3])
