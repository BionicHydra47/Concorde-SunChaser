"""1:1 source-pixel crops. Never scales, sharpens or regrades."""
import sys
from pathlib import Path
from PIL import Image,ImageDraw
D=Path(__file__).resolve().parent
R=[(0,1200,962),(75,2050,554),(143,1810,581),(163,1770,565),(188,1570,552),(239,890,704),(296,1918,548),(239,2290,603)]
def contact(name):
    out=D/name; w,h=820,370
    im=Image.new("RGB",(2*w,4*(h+20)),(13,18,25))
    for i,(f,x,y) in enumerate(R):
        src=Image.open(out/f'{f:04d}.png');assert src.size==(3840,1608)
        xx=i%2*w;yy=i//2*(h+20)
        im.paste(src.crop((x,y,x+w,y+h)),(xx,yy))
        ImageDraw.Draw(im).text((xx+4,yy+h+2),f'{name}     F{f:03}    1:1    x={x} y={y}',fill='#F3D9B5')
    im.save(D/(name+'-detail.png'))
if __name__=='__main__':contact(sys.argv[1])
