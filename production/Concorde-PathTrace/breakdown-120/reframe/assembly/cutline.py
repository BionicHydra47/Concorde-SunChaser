"""Test the visual hand-off into the window shot, with three locked telephoto framings."""
from board import *
from locator import Locator
if __name__=='__main__':
    directory=ROOT/'match'
    directory.mkdir(exist_ok=False)
    scene=Gate(1920)
    for name in 'IJK':
        scene.cameras[name]=Lens(name)
        for f in (96,107,119,148):
            im=scene.draw_pose(f,name,18)
            im.save(directory/f'{name}-{f}.png',compress_level=2)
    contact=Image.new('RGB',(3*664,4*305),'#09121c')
    draw=ImageDraw.Draw(contact)
    for i,frame in enumerate((96,119,148,149)):
        for j,name in enumerate('IKJ'):
            p=(directory/f'{name}-{frame}.png') if frame!=149 else ROOT.parent/'science/key/149.png'
            with Image.open(p) as im:
                contact.paste(im.resize((662,277),Image.Resampling.LANCZOS),(j*664,i*305))
            text=f'{name}    F{frame}   /   same eye, 2.60x'
            if frame==149:text='F149   /   adjacent shot proof'
            draw.text((j*664+6,i*305+281),text,fill='#c6d8ed')
    plate(directory/'compare.jpg',contact)
    scene.c.release()
    del scene
    import gc
    gc.collect()
    check=Gate(3840)
    scan=Locator(check)
    for name in 'IJK':
        fields=scan.measure(Lens(name),check.mover.open,directory/f'{name}-geometry.png')
        write(directory/f'{name}.json',fields)
        print(name,fields['barrel'],fields['s1'],flush=True)
