"""Timing alternatives. 1600-pixel previews sampled directly from the rig."""
from board import *
def montage(rows,folder,title,cols=2,width=760):
    h=round(width*67/160)
    out=Image.new('RGB',(cols*(width+1),(h+24)*math.ceil(len(rows)/cols)),'#070e18')
    dr=ImageDraw.Draw(out)
    for i,(name,key,f,q) in enumerate(rows):
        x=i%cols*(width+1);y=i//cols*(h+24)
        with Image.open(folder/(name+'.png')) as im:
            out.paste(im.resize((width,h),Image.Resampling.LANCZOS),(x,y))
        dr.text((x+5,y+h+5),f"{key}   F{f:03}   /    {name}    /    travel {q:.3f}",fill='#bddcff')
    plate(folder/(title+'.jpg'),out)
if __name__=='__main__':
    folder=ROOT/'cuts'
    folder.mkdir(exist_ok=False)
    scene=Gate(1600)
    close=[(f'close-{f}','B',f,command(f)) for f in [238,244,250,253,260,268,274,282,297,298,299,312]]
    holds=[(f'hold-{j}','B',282,j) for j in [.12,.158,.18,.21]]
    glass=[(f'{key}-{f}',key,f,1.) for f in [104,119,148] for key in 'BWT']
    for name,key,f,q in close+holds+glass:
        frame=scene.draw_pose(f,key,16,q)
        frame.save(folder/(name+'.png'),compress_level=2)
    montage(close,folder,'close',3,632)
    montage(holds,folder,'holds',2,810)
    montage(glass,folder,'magnification',3,640)
