from wing_mesh import *
import ctypes as ct,subprocess
def build():
 msvc=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.39.33519')
 sdk=Path(r'C:\Program Files (x86)\Windows Kits\10')
 bin=msvc/'bin/Hostx64/x64'
 inc=[msvc/'include',*[sdk/'Include/10.0.22621.0'/k for k in ('ucrt','shared','um')]]
 lib=[msvc/'lib/x64',*[sdk/'Lib/10.0.22621.0'/k/'x64' for k in ('ucrt','um')]]
 subprocess.run([str(bin/'cl.exe'),'/nologo','/O2','/EHsc','/MD','/std:c++17','/LD',*['/I'+str(p) for p in inc],'density.cpp','/link',*['/libpath:'+str(p) for p in lib]],cwd=ROOT,check=True)
def create():
 if not (ROOT/'density.dll').exists() or (ROOT/'density.dll').stat().st_mtime<(ROOT/'density.cpp').stat().st_mtime:build()
 sz=832,560,128
 f=ct.CDLL(str(ROOT/'density.dll')).density
 f.argtypes=[ct.c_int]*4+[ct.c_void_p]*2;f.restype=None
 v=np.load(ROOT/'detail.npy',mmap_mode='r')
 grid=np.zeros(sz[::-1],dtype='u1')
 f(*sz,len(v),v.ctypes.data,grid.ctypes.data)
 print(sz,np.mean(grid>0))
 np.save(ROOT/'volume.npy',grid)
if __name__=='__main__':create()
