"""GPU entry point. Use python -B ../gpu.py python -B render.py --preview"""
from power import *
from concurrent.futures import ThreadPoolExecutor

def shader():
    s=(A/'trace10.glsl').read_text(encoding='utf-8-sig')
    s=s[:s.index('// A travelling warm studio strip')]+(HERE/'power_tail.glsl').read_text(encoding='utf8')
    s=s.replace('vec3(1.0,.654,.368)*7.7','vec3(1.,.769,.527)*6.1')
    s=s.replace('vec3(.73,.845,1.)*3.9','vec3(.697,.84,1.)*4.1')
    s=s.replace('vec3(.96,.927,.835)*2.4','vec3(.96,.927,.835)*3.75')
    s=s.replace('vec3(3.49,2.4,1.286)','vec3(3.17,2.53,1.81)')
    s=s.replace('vec3(.48,.66,1.)*2.7','vec3(.42,.659,1.)*3.16')
    s=s.replace('vec3(.24,.19,.15)','vec3(.37,.358,.34)')
    (HERE/'studio.glsl').write_text(s,encoding='utf-8')
    # Live code changes are applied to the process-local imported shader only.
    stella.FIN=stella.FIN.replace('vec3(.017,.012,.007)','vec3(.014,.013,.012)').replace('vec3(.0136,.024,.037)','vec3(.012,.026,.050)').replace('vec3(.00176,.00326,.00592)','vec3(.0011,.0025,.0049)').replace('b*=1.101-.63*dot(q,q);','b*=1.053-.595*dot(q,q);')
    return HERE/'studio.glsl'

def mesh():
    rig=Machine()
    accel=HERE/'cache'
    geometry=hashlib.sha256(rig.mesh.tobytes()+rig.ids.tobytes()).hexdigest()
    if not (accel/'mesh.sha256').is_file() or (accel/'mesh.sha256').read_text()!=geometry:
        bvh.forest(rig,accel)
        (accel/'mesh.sha256').write_text(geometry)
    assert rig.names[17]=='compressor00' and rig.names[30]=='compressor13'
    return rig,accel

def capture(st,f,samples,rays):
    pose=shot(f)
    shutter=.395 if f<178 else .437
    optics=Lens(pose[6],samples,focus=pose[7])
    def adapted(*args):
        vp,eye=optics(*args)
        near=.012;far=74.
        vp[2]=vp[3]*((far+near)/(far-near));vp[2,3]-=2.*far*near/(far-near)
        return vp,eye
    old=stella.view;stella.view=adapted
    try:return st.draw(f,rays,samples,shutter,1,160,camera=lambda g:shot(g)[:6])
    finally:stella.view=old

def sheet(dest,keys=PROOF,width=420):
    cols=4;w=width;h=round(w*1072/2560)
    grid=Image.new('RGB',(cols*w,(h+20)*((len(keys)+cols-1)//cols)),(9,12,16))
    draw=ImageDraw.Draw(grid)
    for i,f in enumerate(keys):
        p=dest/f'{f:04d}.png'
        if not p.exists():continue
        x=i%cols*w;y=i//cols*(h+20)
        with Image.open(p) as img:grid.paste(img.resize((w,h),Image.Resampling.LANCZOS),(x,y))
        draw.text((x+5,y+h+2),f'{f:03d}',fill='#aedcf6')
    grid.save(HERE/(dest.name+'-grid.jpg'),quality=96)
def write(im,path,log,meta):
    im.save(path,compress_level=2)
    meta['sha256']=sha(path)
    with log.open('a',encoding='utf8') as h:h.write(json.dumps(meta,default=lambda x:x.tolist())+'\n')

def run():
    parser=argparse.ArgumentParser()
    parser.add_argument('--preview',action='store_true')
    parser.add_argument('--name',type=str)
    parser.add_argument('--width',type=int)
    parser.add_argument('--samples',type=int)
    parser.add_argument('--rays',type=int)
    parser.add_argument('--start',type=int,default=0)
    parser.add_argument('--end',type=int,default=238)
    parser.add_argument('--keys',type=int,nargs='+')
    o=parser.parse_args()
    folder=HERE/(o.name or ('preview' if o.preview else 'frames'))
    assert folder.resolve().parent==HERE
    folder.mkdir(exist_ok=True)
    rig,cache=mesh()
    rt=shader()
    width=o.width or (800 if o.preview else 2560)
    height=round(width*1072/2560)
    samples=o.samples or (6 if o.preview else 24)
    rays=o.rays or (1 if o.preview else 2)
    frames=o.keys or (PROOF if o.preview else range(o.start,o.end))
    log=folder/'measure.jsonl'
    prev={item['f']:item for item in ([json.loads(line) for line in log.read_text(encoding='utf-8').splitlines() if line.strip()] if log.exists() else [])}
    signature=hashlib.sha256((''.join(sha(p) for p in [HERE/'power.py', HERE/'render.py',rt,A/'stella.py',cache/'mesh.sha256'])+str([samples,rays,width])).encode()).hexdigest()
    st=stella.Stella(rig,cache,(width,height),str(rt))
    then=time.monotonic()
    with ThreadPoolExecutor(max_workers=1) as writer:
        pending=None
        for f in frames:
            if (HERE.parent/'STOP').exists():raise SystemExit(37)
            dst=folder/f'{f:04d}.png'
            if f in prev and prev[f].get('signature')==signature and dst.exists() and prev[f]['sha256']==sha(dst):continue
            start=time.monotonic();im=capture(st,f,samples,rays)
            since=round(time.monotonic()-start,4)
            assert im.mode=='RGB' and im.size==(width,height)
            if pending is not None:pending.result()
            meta={'f':f,'camera':shot(f),'samples':samples,'rays':rays,'elapsed':since,'signature':signature}
            pending=writer.submit(write,im,dst,log,meta)
            print(f,since,round(time.monotonic()-then,3),flush=True)
        if pending is not None:pending.result()
    st.ctx.release()
    sheet(folder)
if __name__=='__main__':run()
