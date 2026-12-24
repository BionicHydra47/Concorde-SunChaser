"""Native-resolution shot runner, only through ../gpu.py in this directory."""
from board import *
from concurrent.futures import ThreadPoolExecutor
from render import version as prior_version
def setup(tele=False):
    names=['assets.py','blocking.py','board.py','station.glsl','take.py']
    if tele:names+=['tele.py']
    return dict(origin=prior_version(),production={x:sha(ROOT/x) for x in names},size=[3840,1608],tele=tele)
def exposure(k):
    if k in range(76,238) or k in range(283,296) or k>=301:return 0.
    dq=abs(command(k+.5)-command(k-.5))
    return min(.06,.00019/max(.00001,dq))
def spp(k):
    if 90<=k<=148:return 144
    if 297<=k<=300:return 160
    return 112
def output(im,k,cam,sec,folder):
    p=folder/f'{k:04}.png'
    q=folder/'receipts'/f'{k:04}.json'
    with p.open('xb') as fp:im.save(fp,format='PNG',compress_level=2)
    write(q,dict(frame=k,camera=cam,samples=spp(k),travel=command(k),exposure=exposure(k),seconds=round(sec,4),png=sha(p),rgb=hashlib.sha256(im.tobytes()).hexdigest()))
def done(folder,k):
    p=folder/f'{k:04}.png';s=folder/'receipts'/f'{k:04}.json'
    if not s.exists() and not p.exists():return False
    r=json.loads(s.read_text())
    assert r['frame']==k and r['samples']==spp(k) and r['png']==sha(p)
    return True
def run(keys):
    dest=ROOT/'final4k';dest.mkdir(exist_ok=True)
    (dest/'receipts').mkdir(exist_ok=True)
    tele=all(90<=k<=148 for k in keys)
    assert all(0<=k<=148 or 238<=k<=312 for k in keys)
    assert tele or not any(90<=k<=148 for k in keys)
    src=setup(tele)
    write(dest/('tele.json' if tele else 'wide.json'),src)
    if tele:
        from tele import Tele
        rig=Tele(3840)
        key='T'
    else:
        rig=Gate(3840)
        key='B'
    print(key,rig.size,rig.c.info['GL_RENDERER'],flush=True)
    with ThreadPoolExecutor(max_workers=3) as workers:
        pending=[]
        for k in keys:
            if (ROOT/'STOP').exists() or (ROOT.parent/'STOP').exists():sys.exit(37)
            if done(dest,k):continue
            t=time.perf_counter()
            frame=rig.draw_pose(k,key,spp(k),exposure=exposure(k))
            sec=time.perf_counter()-t
            pending.append(workers.submit(output,frame,k,key,sec,dest))
            if len(pending)>4:pending.pop(0).result()
            print(k,spp(k),round(sec,3),flush=True)
        for item in pending:item.result()
    assert src==setup(tele)
    assert all(done(dest,k) for k in keys)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--frames',nargs='+',type=int)
    ap.add_argument('--start',type=int);ap.add_argument('--stop',type=int)
    a=ap.parse_args()
    run(a.frames or list(range(a.start,a.stop)))
