"""New output only. Rebuild F271–300 from D10 with per-family curves."""
from plates import *
from concurrent.futures import ThreadPoolExecutor
SELECT='B'
DEST=BASE/'final4k'
PARTS=BASE/'receipts'
def verify(f):
    image=DEST/f'{f:04}.png'
    note=PARTS/f'{f:04}.json'
    if not image.exists() and not note.exists():return False
    entry=json.loads(note.read_text())
    assert entry['frame']==f and sha(image)==entry['png']
    assert entry['action']==('render' if f in CHANGED else 'exact')
    return True
def preserve(f):
    assert f not in CHANGED
    name=f'{f:04}.png'
    src=OLD/'final4k'/name
    proof=json.loads((OLD/'final4k/receipts'/f'{f:04}.json').read_text())
    assert proof['frame']==f and proof['camera']=='B'
    assert sha(src)==proof['png']
    with Image.open(src) as im:
        assert im.size==(3840,1608) and im.mode=='RGB'
        assert hashlib.sha256(im.tobytes()).hexdigest()==proof['rgb']
    dst=DEST/name
    with dst.open('xb') as fp:fp.write(src.read_bytes())
    assert sha(dst)==proof['png']
    note=dict(action='exact',frame=f,png=proof['png'],rgb=proof['rgb'],camera='B',samples=proof['samples'],seconds=0.,
              exposure=proof['exposure'],original=str(src),original_receipt=proof)
    json_out(PARTS/f'{f:04}.json',note)
def deliver(im,f,n,dt,seconds):
    name=f'{f:04}.png'
    assert f in CHANGED and im.size==(3840,1608) and im.mode=='RGB'
    path=DEST/name
    save_new(path,im,compress_level=2)
    json_out(PARTS/f'{f:04}.json',dict(action='render',frame=f,camera='B',samples=n,exposure=dt,
              seconds=round(seconds,4),png=sha(path),rgb=hashlib.sha256(im.tobytes()).hexdigest(),
              controls={k:float(v) for k,v in zip(NAMES,controls(f,SELECT))}))
def sources():
    return dict(base=stable_sources(),retime={k:sha(BASE/k) for k in ['release.py','plates.py','motion.py']},
                preset=SELECT,rebuild=CHANGED,camera=Lens('B').data,size=[3840,1608],fps=24)
def produce(full):
    metadata=sources()
    DEST.mkdir(exist_ok=True);PARTS.mkdir(exist_ok=True)
    json_out('versions.json',metadata)
    if not full:
        for f in FRAMES:
            if f in CHANGED:continue
            if not verify(f):preserve(f)
        print('exact copies verified',len(FRAMES)-len(CHANGED))
        return
    missing=[f for f in CHANGED if not verify(f)]
    if not missing:return
    scene=Camera(3840);scene.mover.motion.check(SELECT)
    print('GPU',scene.c.info['GL_RENDERER'],scene.size,flush=True)
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs=[]
        for f in missing:
            stop()
            n=sample_count(f);dt=shutter(f,SELECT)
            start=time.perf_counter()
            im=scene.frame(f,SELECT,n,dt)
            sec=time.perf_counter()-start
            print(f,n,round(sec,2),flush=True)
            jobs.append(pool.submit(deliver,im,f,n,dt,sec))
            if len(jobs)>3:jobs.pop(0).result()
        for job in jobs:job.result()
    scene.c.release()
    assert sources()==metadata
    assert all(verify(f) for f in CHANGED)
if __name__=='__main__':produce('--render' in sys.argv)
