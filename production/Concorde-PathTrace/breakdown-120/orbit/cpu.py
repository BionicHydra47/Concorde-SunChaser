"""Optional CPU storyboards, no OpenGL context. Output only under orbit/."""
from path import *
from PIL import Image
import subprocess,ctypes as ct
from render import TAKES,contact
def build():
 msvc=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.39.33519')
 sdk=Path(r'C:\Program Files (x86)\Windows Kits\10')
 bin=msvc/'bin/Hostx64/x64'
 inc=[msvc/'include',*[sdk/'Include/10.0.22621.0'/k for k in ('ucrt','shared','um')]]
 lib=[msvc/'lib/x64',*[sdk/'Lib/10.0.22621.0'/k/'x64' for k in ('ucrt','um')]]
 subprocess.run([str(bin/'cl.exe'),'/nologo','/O2','/EHsc','/MD','/std:c++17','/LD',*['/I'+str(p) for p in inc],'layout.cpp','/link',*['/libpath:'+str(p) for p in lib]],cwd=ROOT,check=True)
def cpu(name,frames,width=696):
 if not (ROOT/'layout.dll').exists() or (ROOT/'layout.dll').stat().st_mtime<(ROOT/'layout.cpp').stat().st_mtime:build()
 raster=ct.CDLL(str(ROOT/'layout.dll')).layout
 raster.argtypes=[ct.c_int]*3+[ct.c_void_p]*6
 raster.restype=None
 # Rig.calc uses only the animated part data, never its triangle-expanded VBO.
 import json
 def init(self,folder):
  self.parts=json.loads((folder/'rig.json').read_text(encoding='utf8'))['parts']
  self.mesh=np.load(folder/'mesh.npy',mmap_mode='r')
  self.moves,self.spins,self.pivots,self.wave=[np.array([p[k] for p in self.parts],'f') for k in ['move','spin','pivot','wave']]
 cine.Rig.__init__=init
 rig=cine.Animated10(SRC/'D10-rig')
 ids=np.array([[p['start'],p['n']] for p in rig.parts],dtype='i4')
 w=width;h=round(w*1072/2560)
 target=ROOT/name;assert target.resolve().parent==ROOT
 target.mkdir(exist_ok=True)
 for k in frames:
  vp,eye,rot,foc=camera(k,w/h)
  tr=transforms(rig,k)
  mat=np.ascontiguousarray(vp@tr,'f');tr=np.ascontiguousarray(tr,'f')
  z=np.zeros((h,w),'f');buf=np.empty((h,w,3),'u1');buf[:]=[8,15,25]
  raster(w,h,len(ids),*[x.ctypes.data for x in (rig.mesh,ids,mat,z,buf,tr)])
  Image.fromarray(buf).save(target/f'{k:04}.png',compress_level=1)
  print(k,round((z>0).mean(),3),round(1./max(.001,z.max()),2),flush=True)
 contact(target,frames,ROOT/f'{name}.jpg')
if __name__=='__main__':
 cpu(sys.argv[1],list(map(int,sys.argv[2:])) or TAKES)

