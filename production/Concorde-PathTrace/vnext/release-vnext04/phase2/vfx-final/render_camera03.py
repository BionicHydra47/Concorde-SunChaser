import sys, os, json, time, subprocess, hashlib, argparse
from pathlib import Path
sys.dont_write_bytecode=True
base=(Path(__file__).resolve().parents[5] / 'Concorde-PathTrace/vnext/release-vnext04')
src=base/'vfx'/'src'
out=base/'phase2'/'vfx-final'
sys.path.insert(0,str(src))
import film
original=(src/'film.py').read_text('utf8')
assert original.count('assert width in (960,1280)')==1
exec(compile(original.replace('assert width in (960,1280)','assert width in (5120,)'),str(src/'film.py'),'exec'),film.__dict__)
from film import Film, np, texarray, sha, Image
shade=base/'vfx'/'phase1'/'optics-hemisphere'/'optics-bead-nearside.comp'
assert sha(shade)==json.loads((shade.parent/'QC.json').read_text('utf8'))['shader_sha256']
pars=argparse.ArgumentParser()
pars.add_argument('--pilot',action='store_true')
args=pars.parse_args()
if not args.pilot:
    start_wait=time.monotonic(); pilot=base/'phase2'/'vfx'/'READY.json'
    while not pilot.is_file():
        if time.monotonic()-start_wait>900: raise RuntimeError('Preflight render did not finish; inspect phase2/vfx/render.err')
        time.sleep(5)
    assert json.loads(pilot.read_text('utf8'))['status']=='verified'
N=512; strata=16; integral=320
for name in ('frames','reference','masters5k'):
    (out/name).mkdir(parents=True,exist_ok=True)
def atomic(p,t):
    q=p.with_suffix('.partial.json');q.write_text(json.dumps(t,indent=2,allow_nan=False),encoding='utf8');q.replace(p)
def runff(arguments,raw):
    p=subprocess.run(['ffmpeg','-hide_banner','-nostdin','-loglevel','error','-y',*arguments],input=raw,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=False)
    if p.returncode:raise RuntimeError(p.stderr.decode(errors='replace'))
    return p.stdout
def native_img(r,f,wide):
    name='F1440-clean-wide' if wide else f'F{f:04d}'
    dst=out/('reference' if wide else 'frames')/(name+'.png')
    m=out/'masters5k'/(name+'.png') if f in (1440,1661) else None
    api_sha=sha(Path(__file__))
    if dst.is_file() and dst.with_suffix('.json').is_file():
        j=json.loads(dst.with_suffix('.json').read_text('utf8'))
        assert j['png_sha256']==sha(dst) and j['phase2_script_sha256']==api_sha
        if m:assert j['master_sha256']==sha(m)
        return j
    start=time.perf_counter()
    _,rep=r.frame(f,N,strata,depth=3)
    raw=texarray(r.out)
    raw16=(np.clip(raw[:,:,:3],0.,1.)*65535.+.5).astype('<u2')
    w,h=r.dims; output=(w//2,h//2)
    rawbytes=raw16.tobytes()
    fi=['-f','rawvideo','-pixel_format','rgb48le','-video_size',f'{w}x{h}','-i','pipe:0','-frames:v','1','-filter_threads','2']
    if m:
        tmp=m.with_suffix('.partial.png')
        runff(fi+['-threads','2','-c:v','png','-pix_fmt','rgb48be',str(tmp)],rawbytes)
        check=runff(['-i',str(tmp),'-frames:v','1','-threads','2','-pix_fmt','rgb48le','-f','rawvideo','pipe:1'],None)
        assert hashlib.sha256(check).digest()==hashlib.sha256(rawbytes).digest(),m
        tmp.replace(m)
    data=runff(fi+['-vf',f'scale={output[0]}:{output[1]}:flags=lanczos+accurate_rnd:param0=3','-threads','2','-pix_fmt','rgb48le','-f','rawvideo','pipe:1'],rawbytes)
    assert len(data)==output[0]*output[1]*6
    d=np.frombuffer(data,dtype='<u2').reshape(output[1],output[0],3)
    im=((d.astype('u4')+128)//257).astype('u1')
    rep.update(phase1=False,phase2=True,branch='B2-nearside',render_dimensions=[w,h],dimensions=list(output),downsample='Lanczos3 2:1, RGB48 before RGB24',phase2_script_sha256=api_sha,master_sha256=sha(m) if m else None,master=str(m) if m else None)
    film.store_frame(dst,im,rep)
    print(f'{name} GPU {rep["wall_s"]:.2f}s total {time.perf_counter()-start:.2f}s',flush=True)
    return json.loads(dst.with_suffix('.json').read_text('utf8'))
def get(wide):
    r=Film(5120,integral,wide)
    r.opt=r.compute('optics-bead-nearside.comp',shade.read_text('utf8'))
    return r
frames=[1440,1441,1661,1565,1600,1621]
if not args.pilot:
    r=get(True)
    wide=native_img(r,1440,True)
    r.release(); del r
else: wide=None
r=get(False)
manifest={}
for f in frames:
    j=native_img(r,f,False)
    manifest[str(f)]=j
if not args.pilot:
    for f in range(1440,1662):
        if str(f) not in manifest: manifest[str(f)]=native_img(r,f,False)
r.release()
if not args.pilot:
    assert len(manifest)==222
    atomic(out/'READY.json',dict(status='verified',branch='B2',frames=manifest,wide=wide,shader_sha256=sha(shade)))
