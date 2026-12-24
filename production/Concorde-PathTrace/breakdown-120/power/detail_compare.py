"""Same field of view and pixel pitch at 2560. For visual QC only."""
from delivery4k import *
rows=[(40,1610,432,'第一级叶片'),(74,1260,410,'机匣打开'),(127,562,355,'高压轴承'),(165,603,425,'高压叶片')]
w,h=700,272
canvas=Image.new('RGB',(2*w+42,80+(h+38)*len(rows)),(8,13,18))
d=ImageDraw.Draw(canvas)
fnt=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',20)
mono=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',17)
d.text((16,19),'原生 2560 × 1072 试样',font=fnt,fill='#bed2e1')
d.text((29+w,19),'3840 × 1608 重渲，缩小至相同视野和像素间距',font=fnt,fill='#e6d5bd')
for n,(i,x,y,label) in enumerate(rows):
    frame=f'{i:04d}.png'
    top=66+n*(h+38)
    box=(x-w//2,y-h//2,x+w//2,y+h//2)
    with Image.open(HERE/'frames'/frame) as low,Image.open(HERE/'final4k'/frame) as high:
        canvas.paste(low.crop(box),(14,top))
        canvas.paste(high.resize(low.size,Image.Resampling.LANCZOS).crop(box),(w+28,top))
    d.text((14,top+h+6),f'F{i:03d}    {label}',font=fnt,fill='#98acb9')
canvas.save(HERE/'equal-pitch.png')

