"""Atelier 001 | The Weight of Light. Editorial D10 | 24fps | 246 frames.
Technical intent: silhouette, propulsion/panels, smaller components, a separate return choreography, a runway-to-night ignition match.
"""
from stella import *
import stella
from dataclasses import dataclass
def timeline8(f):
 q=step(12,102,f);hold=step(76,163,f)
 pull=step(25,81,f)
 re=step(156,207,f);sw=step(192,230,f);raise_=step(215,235,f)
 az=34+3.3*q-6.6*hold-23*re-83*sw
 el=24+8.2*q-3.75*hold-6*re-39*step(198,221,f)+19.5*raise_
 roll=20+1.95*q-4.5*hold-9*re-14*sw+1.75*raise_
 z=step(201,229,f)
 width=58+28.7*pull-1.45*hold-21.*re
 at=V(2,0,.2)+V(3.2,0,-.15)*pull-V(.73,0,.38)*hold-V(4.6,0,.28)*re
 dist=120+52*pull-36*re
 goal=ignition()
 if f>198:
  # Log-lens move through the final row of airfoils, carrying forward motion across the cut.
  u=np.clip((f-198)/36,0,1)
  swing=step(198,231,f)
  expo=(.745*u*u*(3-2*u)+.255*u*u*u*u)
  width=width**(1-expo)*goal[3]**expo
  dist=dist**(1-expo)*goal[5]**expo
  at=at*(1-swing)+goal[4]*swing
  a=step(223,234,f)
  az=az*(1-a)+goal[0]*a;el=el*(1-a)+goal[1]*a;roll=roll*(1-a)+goal[2]*a
  if f>=234:
   # The extra handle continues a short distance down the optical axis.
   d=1-.115*step(234,246,f);dist*=d;width*=d
 return az,el,roll,width,at,dist

class Animated10(Animated6):
 def __init__(self,folder):
  super().__init__(folder)
  r,u,d=basis(*WIDE[:3])
  crown=[]
  for i,n in enumerate(self.names):
   if n.startswith('Olympus/Port/0/'):self.share[i]+=r*2.48+u*.24
   if n.startswith('Olympus/Port/1/'):self.share[i]+=r*.52+u*.15
   if n.startswith('Wing/Port/droop'):self.moves[i,2]+=r*(-.66)+u*.12
   if n.startswith('Gear/01/'):self.moves[i,0]+=r*.53-u*.136
   if n.startswith('Gear/02/'):self.moves[i,0]+=r*.15-u*.18
   if self.det[i]:crown.append(self.names.index('Body/03/crown' if '/station0/' in n else 'Body/04/crown'))
   if '/ventral' in n:
    port='/Port/' in n
    self.spins[i,0]=-23 if port else -17.
    self.moves[i,2]+=u*(1.21 if port else -.709)+r*(.52 if port else .413)
   if n.startswith('Olympus/Port/0/'):self.share[i]+=u*.196
   if n.startswith('Olympus/Port/1/'):self.share[i]+=u*.292
   if '/fairing' in n:self.moves[i,2]*=.694
   if n.startswith('Wing/Starboard/droop'):self.moves[i,2]+=r*.38-u*.232
  self.crown=np.asarray(crown)
 def calc(self,f):
  m=super().calc(f+3.32*step(176.,197.,f))
  # The instrument window is assembled onto its own crown panel while it is still aloft.
  # Only the final short seating movement remains after the main shell closes.
  if f>154:
   seat=m[self.crown].copy()
   seat[:,2,3]+=.138*(1.-step(197.25,202,f))
   t=float(step(154,184,f));m[self.det]=m[self.det]*(1-t)+seat*t
  return m
def film8():
 stella.FIN=stella.FIN.replace('float t=smoothstep(63.,191.,clock_);','float t=smoothstep(63.,191.,clock_);').replace('vec3(.0136,.024,.037)*light','vec3(.0126,.023,.039)*light').replace('vec3(.017,.012,.007)','vec3(.014,.010,.006)').replace('b*=1.101-.63*dot(q,q);','b*=1.081-.60*dot(q,q);')
def resize(img,size):
 return img.resize(size,Image.Resampling.LANCZOS) if img.size!=size else img
def encode(dest,size,crf=13):
 return subprocess.Popen(['ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s','%dx%d'%size,'-r','24','-i','-','-an','-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-preset','fast','-threads','4','-crf',str(crf),'-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(dest/'motion.mp4')],stdin=subprocess.PIPE)
def profile(k,p):
 if p==0:return 2,2,.38
 if p==1:
  if k<30 or 87<=k<=141:return 2,3,.42
  if 40<=k<80 or 166<=k<204:return 1,6,.38
  if 204<=k<=212:return 1,19,.334
  if 213<=k<=228:return 1,24,.338
  if 229<=k<=234:return 1,21,.32
  return 2,3,.41
 if k<30 or 87<=k<=141:return 4,5,.43
 if 40<=k<80 or 166<=k<204:return 2,13,.39
 if 204<=k<=212:return 1,46,.335
 if 213<=k<=228:return 1,64,.341
 if 229<=k<=234:return 1,54,.319
 return 4,6,.4
def render8():
 ap=argparse.ArgumentParser()
 ap.add_argument('dest');ap.add_argument('--rig',default='D10-rig');ap.add_argument('--bvh',default='D10-acceleration')
 ap.add_argument('--frames',nargs='+',type=int,default=[13,48,73,95,114,130,150,176,190,197,200,202,211,221,229,233,234])
 ap.add_argument('--width',type=int,default=1280);ap.add_argument('--ss',type=float,default=1.5)
 ap.add_argument('--spp',type=int);ap.add_argument('--ts',type=int);ap.add_argument('--shutter',type=float)
 ap.add_argument('--tile',type=int,default=192);ap.add_argument('--alpha',action='store_true')
 ap.add_argument('--transport',type=int,default=1);ap.add_argument('--debug',action='store_true')
 ap.add_argument('--rt',default='trace10.glsl');ap.add_argument('--profile',type=int,default=1);ap.add_argument('--video',nargs=2,type=int)
 ap.add_argument('--png',action='store_true');ap.add_argument('--crf',type=int,default=13);ap.add_argument('--resume',action='store_true')
 a=ap.parse_args();dest=R/a.dest;dest.mkdir(exist_ok=True,parents=True)
 if a.png:(dest/'reel').mkdir(exist_ok=True)
 film8()
 size=(a.width,round(a.width*1072/2560));hsize=tuple(round(q*a.ss) for q in size)
 scene=Animated10(R/a.rig)
 st=Stella(scene,R/a.bvh,hsize,a.rt)
 video=encode(dest,size,a.crf) if a.video and not a.resume else None
 log=[];start=time.monotonic()
 for k in (range(*a.video) if a.video else a.frames):
  t=time.monotonic()
  path=dest/'reel'/('f%04d.png'%k)
  if a.resume and path.exists():
   with Image.open(path) as img:assert img.size==size;img.verify()
   continue
  spp,ts,shutter=profile(k,a.profile)
  if a.spp:spp=a.spp
  if a.ts:ts=a.ts
  if a.shutter is not None:shutter=a.shutter
  out=st.draw(k,spp,ts,shutter,a.transport,a.tile,a.alpha,camera=timeline8,debug=a.debug)
  img=resize(out,size)
  gpu=time.monotonic()-t
  if a.png:img.save(path,compress_level=2)
  if k in a.frames:img.save(dest/('%03d.png'%k),compress_level=3)
  if video:video.stdin.write(img.convert('RGB').tobytes())
  log.append((k,spp,ts,shutter,round(gpu,3),round(time.monotonic()-t,3)))
  if not a.video or k%8==0 or k==245:
   print(log[-1],round(time.monotonic()-start,2),flush=True)
   (dest/'render.json').write_text(json.dumps(dict(profile=a.profile,gpu=st.ctx.info['GL_RENDERER'],args=vars(a),time_s=round(time.monotonic()-start,3),frames=log),ensure_ascii=False,indent=1),encoding='utf8')
 if video:video.stdin.close();assert video.wait()==0
if __name__=='__main__':render8()

