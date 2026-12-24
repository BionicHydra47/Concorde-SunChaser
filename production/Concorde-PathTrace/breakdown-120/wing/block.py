"""CPU plate check. Reads the sibling renderer's simple depth routine; builds a dedicated local DLL."""
from camera import *
import ctypes as ct,subprocess
from PIL import Image,ImageDraw
def build():
 msvc=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.39.33519')
 sdk=Path(r'C:\Program Files (x86)\Windows Kits\10')
 bin=msvc/'bin/Hostx64/x64'
 inc=[msvc/'include',*[sdk/'Include/10.0.22621.0'/k for k in ('ucrt','shared','um')]]
 lib=[msvc/'lib/x64',*[sdk/'Lib/10.0.22621.0'/k/'x64' for k in ('ucrt','um')]]
 subprocess.run([str(bin/'cl.exe'),'/nologo','/O2','/EHsc','/MD','/std:c++17','/LD',*['/I'+str(p) for p in inc],str(ROOT.parent/'orbit/layout.cpp'),'/link',*['/libpath:'+str(p) for p in lib]],cwd=ROOT,check=True)
def run(name,indices):
 if not (ROOT/'layout.dll').exists():build()
 raster=ct.CDLL(str(ROOT/'layout.dll')).layout
 raster.argtypes=[ct.c_int]*3+[ct.c_void_p]*6;raster.restype=None
 v=np.load(ROOT/'detail.npy');m=np.empty((len(v),25),'f')
 m[:,:18]=v[:,:,:6].reshape(-1,18);m[:,18:21]=BANDS[v[:,0,6].astype('i'),:3]
 w=1160;h=round(w*1072/2560)
 sheet=Image.new('RGB',(1740,((len(indices)+2)//3)*(h//2+20)))
 pen=ImageDraw.Draw(sheet)
 tr=np.eye(4,dtype='f')
 ids=np.array([0,len(v)],'i')
 for k,(label,fr,cp) in enumerate(indices):
  vp,_=view(fr,w,h,cam=cp)
  depth=np.zeros((h,w),'f');dst=np.zeros((h,w,3),'u1');dst[:]=[8,15,25]
  raster(w,h,1,*[x.ctypes.data for x in (m,ids,vp,depth,dst,tr)])
  x=k%3*580;y=k//3*(h//2+20)
  sheet.paste(Image.fromarray(dst).resize((580,h//2),Image.Resampling.LANCZOS),(x,y))
  pen.text((x,y+h//2+2),str(label)+' '+str(round((depth>0).mean(),3))+' '+str(round(1/depth.max(),3)),fill='white')
 sheet.save(ROOT/(name+'.jpg'),quality=96)
if __name__=='__main__':
 from render import cams
 run('blocking',[(k,0,cp) for k,cp in enumerate(cams)]+[(f't{k}',k,None) for k in (0,59,118)])
