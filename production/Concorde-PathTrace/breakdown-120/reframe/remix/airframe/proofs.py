"""Brief shot-specific review material. RGB frames are presented without optical retouching."""
from release import *
def sheets():
    fn=ImageFont.truetype('C:/Windows/Fonts/consolab.ttf',18)
    rows=[238,253,268,270,271,272,278,282,285,288,291,294,296,297,298,299,300,312]
    w,h=600,251
    sheet=Image.new('RGB',((w+1)*3,(h+25)*6),'#07101c')
    text=ImageDraw.Draw(sheet)
    for j,k in enumerate(rows):
        x=j%3*(w+1);y=j//3*(h+25)
        with Image.open(DEST/f'{k:04}.png') as im:
            sheet.paste(im.resize((w,h),Image.Resampling.LANCZOS),(x,y))
        text.text((x+10,y+h+2),f'F{k}   /   {k/24:.3f} s',font=fn,fill='#e3ecf5')
    save_new(BASE/'contact.jpg',sheet,quality=96,subsampling=0)
    w=828;h=226
    details=Image.new('RGB',((w+1)*2,(h+26)*6),'#09111f')
    text=ImageDraw.Draw(details)
    for j,k in enumerate((283,286,290,293,296,298)):
        for i,folder in enumerate((OLD/'final4k',DEST)):
            x=i*(w+1);y=j*(h+26)
            with Image.open(folder/f'{k:04}.png') as im:
                assert im.mode=='RGB' and im.size==(3840,1608)
                details.paste(im.crop((1188,532,1188+w,532+h)),(x,y))
            text.text((x+10,y+h+2),f'F{k}     '+('PREVIOUS' if i==0 else 'NEW')+'   /   1:1',font=fn,fill='#e3ecf5')
    save_new(BASE/'wing-native.png',details,compress_level=3)
if __name__=='__main__':sheets()
