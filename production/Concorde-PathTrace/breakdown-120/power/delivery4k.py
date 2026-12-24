"""Pilot presentation and native render batches. GPU workers always use ../gpu.py."""
from native4k import *
from PIL import ImageFont
import subprocess
keys=PILOT
subjects=[(1190,501),(1580,442),(1820,394),(1305,446),(1490,510),(598,358),
          (1915,520),(630,390),(1685,557),(1356,543),(645,410),(1382,522)]
labels=['Intake / inlet split','Compressor face','Blade and spar','Stator / casing',
        'Spindle exposure','High-pressure bearing','Low-pressure shaft','Impeller',
        'Combustor / turbine','Secondary nozzle','Rim','Ignition handoff']
def crops(folder):
    frames=[json.loads(x) for x in (folder/'measure.jsonl').read_text().splitlines()]
    rows={r['f']:r for r in frames};stats=[]
    assert all(k in rows for k in keys)
    w,h=540,315
    montage=Image.new('RGB',(w*3,(h+30)*4),(10,15,21))
    pen=ImageDraw.Draw(montage);font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',17)
    for i,(k,(x,y)) in enumerate(zip(keys,subjects)):
        path=folder/f'{k:04d}.png'
        assert sha(path)==rows[k]['sha256']
        with Image.open(path) as im:
            assert im.size==RES and im.mode=='RGB'
            px=round(1.5*x);py=round(1.5*y)
            left=px-w//2;top=py-h//2
            crop=im.crop((left,top,left+w,top+h))
            dest=(w*(i%3),(h+30)*(i//3))
            montage.paste(crop,dest)
            pen.text((dest[0]+8,dest[1]+h+5),f'F{k:03d}   {labels[i]}   1:1',font=font,fill='#d6e9f8')
            stats.append(dict(frame=k,xywh=[left,top,w,h],sec=rows[k]['elapsed']))
    target=HERE/'crops-native-3840.png'
    montage.save(target)
    with Image.open(target) as ms:
        for i,item in enumerate(stats):
            p,q=w*(i%3),(h+30)*(i//3)
            left,top,_,_=item['xywh']
            with Image.open(folder/f"{item['frame']:04d}.png") as im:
                assert im.crop((left,top,left+w,top+h)).tobytes()==ms.crop((p,q,p+w,q+h)).tobytes()
    estimates=[]
    for start,end in [(0,59),(59,119),(119,178),(178,238)]:
        t=[v['frame'] for v in stats if start<=v['frame']<end]
        cost=[v['sec'] for v in stats if start<=v['frame']<end]
        estimates.append(float(np.interp(np.arange(start,end),t,cost).sum()))
    report=dict(source=folder.name,frames=stats,net_render_s_by_shot=estimates,projected_total_s=sum(estimates),crops_sha256=sha(target))
    (HERE/'crop_check.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps(report,indent=2))
def run(start,end,secs):
    # Empirical per-frame costs vary strongly by camera angle and visible area.
    profile=json.loads((HERE/'crop_check.json').read_text())['frames']
    costs=[p['sec'] for p in profile]; locations=[p['frame'] for p in profile]
    folder=HERE/'final4k';first=start
    while first<end:
        if (HERE.parent/'STOP').exists() or (HERE/'STOP-4K').exists():raise SystemExit(37)
        stop=first
        cost=0.
        while cost<secs and stop<end:
            cost+=float(np.interp(stop,locations,costs));stop+=1
        # Avoid reserving a GPU window solely for the last few frames.
        if stop<end and sum(np.interp(np.arange(stop,end),locations,costs))<34:stop=end
        pre=time.monotonic()
        cmd=['python','-B','../gpu.py','python','-B','native4k.py','--start',str(first),'--end',str(stop)]
        with (HERE/'output4k.log').open('a',encoding='utf8') as h:
            p=subprocess.run(cmd,cwd=HERE,stdout=h,stderr=subprocess.STDOUT)
        summary={'start':first,'end_exclusive':stop,'code':p.returncode,'queue_and_render_s':round(time.monotonic()-pre,3)}
        with (HERE/'batches4k.jsonl').open('a',encoding='utf8') as h:h.write(json.dumps(summary)+'\n')
        print(summary,flush=True)
        if p.returncode!=0:raise SystemExit(p.returncode)
        for k in range(first,stop):
            with Image.open(folder/f'{k:04d}.png') as picture:assert picture.size==RES
        first=stop
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--crops',action='store_true');ap.add_argument('--run',action='store_true')
    ap.add_argument('--start',type=int,default=0);ap.add_argument('--end',type=int,default=238)
    ap.add_argument('--batch-seconds',type=float,default=213.)
    opt=ap.parse_args()
    assert 0<=opt.start<opt.end<=238 and 100<=opt.batch_seconds<=280
    if opt.crops:crops(HERE/'final4k')
    if opt.run:run(opt.start,opt.end,opt.batch_seconds)
