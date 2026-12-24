from plates import *
TARGET=BASE/'options'
KEYS=range(266,306)
def plates():
    stable_sources()
    c=Camera(1600)
    print(c.c.info['GL_RENDERER'],c.size,flush=True)
    TARGET.mkdir(exist_ok=False)
    for name in 'AB':
        folder=TARGET/name;folder.mkdir()
        for f in KEYS:
            stop()
            im=c.frame(f,name,16,shutter(f,name))
            save_new(folder/f'{f:04}.png',im,compress_level=2)
        print('Completed pilot',name,flush=True)
    c.c.release()
def screen():
    w=1280;h=536
    font=ImageFont.truetype('C:/Windows/Fonts/consolab.ttf',20)
    def stack():
        for rate in (1,2):
            for f in KEYS:
                frame=Image.new('RGB',(w,2*h),'#0a0e18')
                dr=ImageDraw.Draw(frame)
                for j,k in enumerate('AB'):
                    with Image.open(TARGET/k/f'{f:04}.png') as im:
                        frame.paste(im.resize((w,h),Image.Resampling.LANCZOS),(0,j*h))
                    dr.text((14,j*h+10),f'{k}   F{f:03}   {24//rate} FPS',font=font,fill='#ccd8dd')
                for _ in range(rate):yield frame
    assert encode(BASE/'A-B.mp4',stack(),w,2*h,24,13)==len(KEYS)*3
    samples=[271,282,286,290,293,296,297,298,299]
    sheet=Image.new('RGB',(2*748,len(samples)*202),'#080e14')
    dr=ImageDraw.Draw(sheet)
    for j,f in enumerate(samples):
        for i,k in enumerate('AB'):
            with Image.open(TARGET/k/f'{f:04}.png') as im:
                img=im.crop((220,204,1412,492)).resize((746,180),Image.Resampling.LANCZOS)
            sheet.paste(img,(748*i,j*202))
            dr.text((748*i+6,j*202+184),f'{k}   /   {f:03}',fill='#d4e7f1')
    save_new(BASE/'A-B.jpg',sheet,quality=95,subsampling=0)
    for key in 'AB':
        diffs=[]
        prev=None
        for f in KEYS:
            with Image.open(TARGET/key/f'{f:04}.png') as im:
                im=np.asarray(im.resize((800,335),Image.Resampling.BOX),dtype='i2')
            if prev is not None:
                delta=abs(im-prev)
                diffs.append(dict(frame=f,delta=round(float(delta.mean()),5),
                                  active=int((delta.max(axis=2)>8).sum())))
            prev=im
        json_out(f'{key}-pilot.json',diffs)
        print(key,[(r['frame'],r['delta'],r['active'])for r in diffs if r['frame']>=282],flush=True)
if __name__=='__main__':
    if '--plates' in sys.argv:plates()
    else:screen()
