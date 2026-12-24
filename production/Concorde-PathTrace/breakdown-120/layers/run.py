import sys
from pathlib import Path
_OUTPUT=Path(__file__).resolve().parent
def protect_sources(ev,args):
    if ev!='open' or not isinstance(args[0],str):return
    p=Path(args[0])
    if p.suffix.lower() in ('.png','.jpg','.jpeg','.webp','.mp4','.exr','.tif','.mkv','.mov','.bmp','.avi','.gif'):
        assert p.resolve().is_relative_to(_OUTPUT),('Unexpected image/movie input',str(p))
sys.addaudithook(protect_sources)
from pipeline import *
from concurrent.futures import ThreadPoolExecutor
EYES=[0,5,10,15,20,24,28,31,34,39,45,55]
SHOTS=[0,11,19,24,30,35,42,46,50,55,61,67,72,77,82,87,91,95,99,104,109,114,118,124,129,135,139,146,151,157,167,177]
def sheet(folder,frames):
    board=Image.new('RGB',(3*580,math.ceil(len(frames)/3)*265),(9,16,24));d=ImageDraw.Draw(board)
    for j,f in enumerate(frames):
        p=folder/f'{f:04d}.png'
        if not p.exists():continue
        x,y=j%3*580,j//3*265
        with Image.open(p) as im:
            board.paste(im.resize((580,243),Image.Resampling.LANCZOS),(x,y))
        d.text((x+8,y+246),'F%03d  |  %05.2f s'%(f,f/24),fill='#ead5ae')
    board.save(D/(folder.name+'-contact.jpg'),quality=95)
def save(p,im,meta):
    assert im.mode=='RGB' and list(im.size)==meta['dimension']
    fp=p.with_suffix('.part')
    im.save(fp,format='PNG',compress_level=2)
    fp.replace(p)
    meta.update(sha256=sha(p),rgb_sha256=hashlib.sha256(im.tobytes()).hexdigest())
    js(p.with_suffix('.json'),meta)
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('mode',choices=('eye','layer'))
    ap.add_argument('--out',required=True)
    ap.add_argument('--width',type=int,default=3840)
    ap.add_argument('--start',type=int,default=0)
    ap.add_argument('--stop',type=int)
    ap.add_argument('--keys',default='')
    ap.add_argument('--spp',type=int,default=256)
    ap.add_argument('--technical',type=int,default=128)
    ap.add_argument('--sheet',action='store_true')
    a=ap.parse_args()
    dest=(D/a.out).resolve()
    assert dest.parent==D
    dest.mkdir(exist_ok=True)
    gallery=EYES if a.mode=='eye' else SHOTS
    count=56 if a.mode=='eye' else 178
    if a.sheet:return sheet(dest,gallery)
    if a.keys=='preview':ids=gallery
    elif a.keys: ids=list(map(int,a.keys.split(',')))
    else:ids=list(range(a.start,a.stop if a.stop is not None else count))
    assert len(set(ids))==len(ids) and 0<=min(ids)<=max(ids)<count
    w=a.width;h=round(w*1608/3840)
    assert 1<=a.spp<=1024 and 1<=a.technical<=1024
    assert not (a.spp&(a.spp-1)) and not (a.technical&(a.technical-1))
    if a.out in ('eye4k','final4k'):
        assert w==3840 and h==1608 and a.spp>=256 and a.technical>=64
    renderer=D/('pipeline.py' if a.mode=='eye' else 'pursuit.py')
    todo=[]
    for i in ids:
        p=dest/f'{i:04d}.png'
        if p.exists() and p.with_suffix('.json').exists():
            rec=json.loads(read(p.with_suffix('.json')))
            assert rec['frame']==i and rec['sha256']==sha(p) and rec['dimension']==[w,h] and rec['spp']==a.spp and rec['builder']==sha(renderer)
            assert a.mode=='eye' or rec['technical']==a.technical
        else:todo.append(i)
    if not todo:
        print('already complete',a.out,flush=True);return
    made=time.perf_counter()
    if a.mode=='eye':dev=Eye(w,h)
    else:
        from pursuit import Layers
        dev=Layers(w,h,a.technical)
    with ThreadPoolExecutor(max_workers=2) as pool:
        active=[]
        for i in todo:
            if (D/'STOP').exists() or (D.parent/'STOP').exists():break
            if len(active)>=3:active.pop(0).result()
            start=time.perf_counter()
            im,rec=dev.render(i,a.spp)
            rec.update(gpu_seconds=round(time.perf_counter()-start,4),builder=sha(renderer),host=sha(D/'run.py'),rejected_external_rgb_read=True)
            active.append(pool.submit(save,dest/f'{i:04d}.png',im,rec))
            print(a.out,i,round(time.perf_counter()-start,3),'total',round(time.perf_counter()-made,3),flush=True)
        for item in active:item.result()
    dev.ctx.release()
    if all((dest/f'{i:04d}.png').exists() for i in gallery):sheet(dest,gallery)
if __name__=='__main__':main()
