"""Deliver small proof and verify frame and geometry correspondence."""
from deliver import *
import subprocess
def mp4():
 name=ROOT/'science-preview-960.mp4'
 assert sorted(int(x.stem) for x in (ROOT/'proof').glob('[0-9]*.png'))==list(range(89))
 cmd=['ffmpeg','-v','error','-n','-framerate','24','-i',str(ROOT/'proof/%02d.png'),'-an','-vf','scale=out_color_matrix=bt709:out_range=tv:in_range=full,format=yuv420p','-c:v','libx264','-preset','medium','-crf','13','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-movflags','+faststart',str(name)]
 if not name.exists():subprocess.run(cmd,check=True)
 n=len(subprocess.check_output(['ffmpeg','-v','error','-i',str(name),'-an','-f','rawvideo','-pix_fmt','rgb24','-']))
 assert n==960*402*3*89
 print('Decoded 89 frames',digest(name))
def checks(variant='detail'):
 from audit import mesh,parts
 data=np.load(ROOT/variant/'mesh.npy',mmap_mode='r')
 changed=[]
 for i,(a,b) in enumerate(zip(parts,json.loads((ROOT/variant/'rig.json').read_text())['parts'])):
  assert a['name']==b['name'] and np.array_equal(mesh[a['start']:a['start']+a['n']],data[b['start']:b['start']+a['n']])
  if b['n']!=a['n']:changed.append(i)
 assert changed==list(range(347,354))
 print('all 805 original chunks present',len(data)-len(mesh),'decorative triangles added')
def native(key='sensor'):
 out=Image.open(ROOT/key/'88.png')
 assert out.size==(3840,1608)
 out.crop((1200,81,2640,1575)).save(ROOT/f'{key}-native.png')
if __name__=='__main__':
 checks()
 native()
 mp4()

