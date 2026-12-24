"""Unscaled 1:1 contact proofs; do not interpolate the native renders."""
from path import *
from PIL import Image
samples=[(0,2620,370),(92,808,465),(119,2870,716),(163,2410,678),(183,2075,446),(198,1480,826),(237,2462,776),(296,973,1174)]
def sheet(name):
 w,h=896,460
 img=Image.new('RGB',(2*w+3,4*h+9),'#112030')
 for i,(f,x,y) in enumerate(samples):
  with Image.open(ROOT/name/f'{f:04}.png') as src:
   assert src.size==(3840,1608)
   crop=src.crop((x-w//2,y-h//2,x+w//2,y+h//2))
   img.paste(crop,((w+3)*(i%2),(h+3)*(i//2)))
 img.save(ROOT/f'{name}-native.png',compress_level=2)
if __name__=='__main__':sheet(sys.argv[1])

