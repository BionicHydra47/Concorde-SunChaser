"""Common local-only production conform definitions."""
from __future__ import annotations
import os,sys
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
sys.dont_write_bytecode=True
import csv,json,io,math,hashlib,re,struct,shutil,datetime,time,subprocess as sp
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
C=Path(__file__).resolve().parent
assert C==(Path(__file__).resolve().parents[5] / 'Concorde-PathTrace/vnext/release-vnext04/phase2/conform'),C
P=C.parent;R=P.parent; V=R.parent; ROOT=V.parent; DELIVERY=R/'delivery'
REVIEW=R/'review'
sys.path.insert(0,str(REVIEW))
from baseline import audio_check, remap
V01=V/'edit'/'screening-vnext01'
A=V/'edit'/'screening-vnext02'/'Concorde-VNext02.mp4'
FFV=V01/'Concorde-VNext01-Lossless-Technical-Candidate.mkv'
B=V/'release-vnext03'/'delivery'/'Concorde-VNext03.mp4'
CANON='Concorde-VNext04-Lossless-RGB.mp4'
COMPAT='Concorde-VNext04.mp4'
OWNER=P/'USER-RELEASE-BRIEF-ORIGINAL.md'
OWN_SHA='db4b0acf0c1a0e24bee7adc7962e98f2267eca03f0929af92a9474ca11c5592e'
W,H,FPS,N=2560,1072,24,1772
RGB_BYTES=W*H*3
YUV_BYTES=W*H*3//2
ENTRIES=(
 (0,638,'V01-FFV1',FFV),
 (638,711,'Flight-Twilight',P/'flight'/'frames'),
 (711,775,'Filament-P15',P/'flight'/'frames'),
 (775,1108,'Pursuit-Unified',P/'flight'/'frames'),
 (1108,1205,'Lens-B-Refined',P/'lens'/'frames'),
 (1205,1440,'Film-Native-Strip',P/'film'/'frames'),
 (1440,1662,'Camera03-B2-Nearside',P/'vfx-final'/'frames'),
 (1662,1772,'Film-Native-Print',P/'film'/'frames'),
)
SEAMS=(775,1108,1205,1440,1662)
ANCHORS=(446,671,1108,1203,1204,1205,1440,1662,1771)
assert [f for a,b,_,_ in ENTRIES for f in range(a,b)]==list(range(N))
TO709='scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p,setsar=1'
TORGB='scale=in_range=tv:out_range=pc:in_color_matrix=bt709:flags=lanczos+accurate_rnd+full_chroma_int,format=rgb24'
FF=['ffmpeg','-hide_banner','-nostdin','-loglevel','error','-xerror','-filter_threads','2']
RAW=['-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate',str(FPS),'-i','pipe:0']
# Exact VNext03 colour path and grade. Optional lower-CRF fallback only after a failed integration/QC.
def compat_args(profile):
 assert profile in ('v03','v03-plus')
 args=['-c:v','libx264','-crf','10' if profile=='v03' else '9','-preset','medium','-threads:v','6',
     '-g','48','-bf','3','-pix_fmt','yuv420p','-level:v','5.1','-maxrate','175M','-bufsize','175M','-colorspace','bt709',
     '-color_primaries','bt709','-color_trc','bt709','-color_range','tv']
 return args+['-x264-params','zones=1424,1661,b=1.58' if profile=='v03' else 'aq-mode=3:aq-strength=0.9:zones=1424,1661,b=1.62']
def canonical_args():return ['-c:v','libx264rgb','-qp','0','-preset','fast','-threads:v','4','-g','48','-pix_fmt','rgb24','-color_range','pc','-color_primaries','bt709','-color_trc','bt709']
def must(test,msg):
 if not test:raise RuntimeError(str(msg))
def scope(path,base=C):
 path=Path(path);must(path.resolve().is_relative_to(base.resolve()),'Unexpected path: '+str(path))
 return path
def diffwhere(a,b,label='records'):
 must(a==b,label+' mismatch')
def read(p):return remap(json.loads(Path(p).read_text('utf-8-sig')))
def dump(dest,data):
 dest=scope(dest)
 with dest.open('x',encoding='utf8',newline='\n') as f:
  json.dump(data,f,ensure_ascii=False,allow_nan=False,indent=2);f.write('\n')
def sha(path):
 with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def h(data):return hashlib.sha256(data).hexdigest()
def file(p):
 p=Path(p);return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p))
def gb():return shutil.disk_usage(P).free/2**30
def ff(*a,input=None,loglevel='error'):
 flags=FF.copy();flags[4]=loglevel
 return sp.check_output([*flags,*map(str,a)],input=input)
def stop():
 for p in (C/'STOP',P/'STOP',R/'STOP'):
  must(not p.exists(),'Stopped via '+str(p))
def tc(f):return f'{f//86400:02d}:{(f//1440)%60:02d}:{(f//24)%60:02d}:{f%24:02d}'
def rgbpng(p,size=(W,H),depth=8,raw=True):
 b=Path(p).read_bytes()
 must(b[:8]==b'\x89PNG\r\n\x1a\n' and b[12:16]==b'IHDR',f'{p}: not PNG')
 must(struct.unpack('>IIBB',b[16:26])==(*size,depth,2),f'{p}: not native RGB{depth*3} {size}')
 if not raw:return dict(png_sha256=h(b),size=list(size),depth=depth,bytes=len(b))
 must(depth==8,f'Use native RGB48 decoder for {p}')
 with Image.open(io.BytesIO(b)) as im:
  must(im.mode=='RGB' and im.size==size,p);raw=im.tobytes()
 return h(b),raw
def rows(p):
 return [r.strip() for r in Path(p).read_text('utf-8-sig').splitlines() if r.strip() and not r.startswith('#')]
def still(*inputs):return ['-map','0:v:0','-an','-sn','-dn','-fps_mode','passthrough',*inputs]
def argv(x):return [str(i) for i in x]
def toolprint(s):print(s,flush=True)
