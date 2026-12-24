"""Read-only reuse of the D10 cutaway shader, scene and fixed camera. No previous RGB inputs in rendering."""
from motion import *
from board import Gate
from take import setup
from PIL import Image,ImageDraw,ImageFont
import time,io,subprocess
def stop():
    if any((p/'STOP').exists() for p in [BASE,BASE.parent]):raise SystemExit(37)
def save_new(p,im,**options):
    assert p.resolve().is_relative_to(BASE)
    out=io.BytesIO();im.save(out,format='PNG' if p.suffix.lower()=='.png' else 'JPEG',**options)
    with p.open('xb') as fp:fp.write(out.getbuffer())
class Adapter:
    def __init__(self,rig):
        self.motion=Retimed(rig)
        self.key='A'
    def pose(self,lens_name,f):
        assert lens_name=='B'
        self.f=float(f)
        return self.motion.transforms(f,self.key)
class Camera(Gate):
    def __init__(self,width):
        super().__init__(width)
        self.mover=Adapter(self.scene)
        assert self.size==(width,round(width*67/160))
    def prepass(self,t,j,n,vp):
        # Geometry, light transport, depth and antialiasing are all evaluated
        # at the shutter sub-sample. The optical view does not travel.
        if t!=self.mover.f:self.move(self.mover.pose('B',t))
    def frame(self,f,key,spp,shutter):
        self.mover.key=key
        # An explicit non-null parameter selects our time adapter in Gate.
        return self.draw_pose(f,'B',spp,q=float(f),exposure=float(shutter))
def sample_count(f):return 192 if 296<=f<=300 else 144
def shutter(f,key):
    v=np.max(np.abs(controls(f+.03,key)-controls(f-.03,key)))/.06
    return min(.066,.00018/max(v,.000001))
def stable_sources():
    recorded=json.loads((OLD/'final4k/wide.json').read_text())
    assert setup(False)==recorded
    assert all(sha(OLD/name)==h for name,h in recorded['production'].items())
    return recorded
def encode(path,frames,w,h,fps,crf):
    assert path.resolve().is_relative_to(BASE)
    cmd=['ffmpeg','-nostdin','-loglevel','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',str(fps),'-i','-','-an','-filter_threads','2',
         '-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-preset','fast','-crf',str(crf),'-threads','4',
         '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(path)]
    count=0
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
        for img in frames:
            assert img.size==(w,h) and img.mode=='RGB'
            p.stdin.write(img.tobytes());count+=1
        p.stdin.close()
        assert p.wait()==0
    return count
