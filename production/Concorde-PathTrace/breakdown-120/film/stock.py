"""Generate new 4k negative labels, paper properties and walnut from analytic inputs."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import sys, math
import numpy as np
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME.parents[1]/'vnext/release-vnext04/film/src'))
import shaders as sh
F=Path('C:/Windows/Fonts')
S=2
def text(dst,s,bounds,font='STKAITI.TTF',col=224,w=2):
    # Glyph rasterization above the old 260 px cap: no enlarged old bitmap.
    f=ImageFont.truetype(str(F/font),640)
    if font=='NotoSerifSC-VF.ttf':f.set_variation_by_axes([790])
    g=Image.new('L',(int(f.getlength(s))+300,1140))
    ImageDraw.Draw(g).text((95,870),s,font=f,fill=255,stroke_width=round(w*640/260),anchor='ls')
    g=g.crop(g.getbbox())
    x,y,z,t=bounds
    g=g.resize((z-x,t-y),Image.Resampling.LANCZOS)
    dst.paste(col,bounds,g)
def font_source():
    # Use existing text and typesetting logic from the two original SunChaser
    # programs without executing their renderer or loading any legacy texture.
    assets=sh.extract()
    assets['letter']=text
    return assets
def film_objects():
    a=font_source()
    return {'stick':a['place'](),'grain':a['noise'](),'stamp':a['mark']()}
def press():
    """A new exposure ledger beneath the photograph, including the visible left margin."""
    w,h=3600,2530
    im=Image.new('L',(w,h),246); draw=ImageDraw.Draw(im)
    body=ImageFont.truetype(str(F/'simsun.ttc'),31)
    mono=ImageFont.truetype(str(F/'courbd.ttf'),33)
    for pos in (91,104,2416,2431):
        draw.line((85,pos,3515,pos),fill=42,width=3)
    text(im,'协 和 001   /   观 测 记 录',(104,138,1294,240),'simsun.ttc',37,5)
    text(im,'1973  /  06  /  30',(2720,141,3482,223),'courbd.ttf',44,0)
    for iy in range(295,2415,88):
        draw.line((86,iy,3514,iy),fill=78 if iy in (295,383) else 145,width=3)
    for x in (87,454,780,1095,1511,1928,2675,3512):
        draw.line((x,295,x,2405),fill=108,width=3)
    for j,tx in enumerate(('底片编号','观测平台','机位','日期','食相','片名','记录')):
        draw.text(((101,476,804,1117,1534,1952,2703)[j],339),tx,fill=39,font=body,anchor='lm')
    for j in range(23):
        y=429+88*j
        draw.text((112,y),'F-WTSS / %02d'%(j+1),font=mono,fill=66,anchor='lm')
        for x,tx in zip((476,804,1117,1534,1952,2703),('协和 001','观测窗','1973.06.30','日全食','协和逐日','航迹复原')):
            draw.text((x,y),tx,font=body,fill=93,anchor='lm')
    return im
def wood():
    """Analytic fine-grained lacquered walnut; coordinates grain-locked, not screen-locked."""
    w,h=4320,2180
    arr=np.empty((h,w,3),'uint8')
    rng=np.random.default_rng(731)
    def streak(y,n):
        return np.asarray(Image.fromarray(rng.normal(0.,1.,(n,1)).astype('f4')).resize((1,y),Image.Resampling.BICUBIC))[:,0]
    a,b,c,d=(streak(h,n) for n in (h//2,298,35,9))
    x=np.linspace(0,1,w,dtype='f4')[None,:]
    for o in range(0,h,96):
        sl=slice(o,min(o+96,h))
        y=np.arange(h,dtype='f4')[sl,None]/h
        r=(y+.012*np.sin(7*x+6*y)+.006*np.sin(26*x+7*y)+.0017*np.sin(68*y+42*x)
           +.036*np.exp(-((x-.674)**2*83+(y-.925)**2*57))*np.sin(18*y+5*x))
        r=np.clip((r*(h-1)).round().astype(int),0,h-1)
        grain=a[r]*4.2+b[r]*6.8+c[r]*6.4+d[r]*6.1+rng.normal(0.,2.35,r.shape)
        grain+=5.3*np.sin(85*y+4*x)+7*np.sin(5*x+4*y)+3.8*np.sin(165*y+8*x)
        arr[sl]=np.clip(np.array((69,48,38))+grain[...,None]*np.array([1,.82,.64]),0,255)
    return Image.fromarray(arr)
def print_objects():
    a=font_source()
    return {'wood':wood(),'paper':press(),'slip':a['result'](),'grain':a['noise'](),'tag':a['foot']()}
if __name__=='__main__':
    for src in (film_objects,print_objects):
        for k,m in src().items():
            print(k,m.mode,m.size)
            if k in ('slip','stick','wood','paper'):
                m.thumbnail((800,600));m.save(HOME/(k+'.jpg'),quality=95)
