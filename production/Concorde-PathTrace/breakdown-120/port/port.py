"""Independent tracking pass over the Concorde 001 roof assembly.

Only files under this script's own directory are written.
"""
from pathlib import Path
import argparse,sys,math,json,hashlib,time,os
sys.dont_write_bytecode=True
import numpy as np
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent
PLATE=HERE.parents[1]/'vnext/release-vnext04/phase2/lens'
sys.path.insert(0,str(PLATE))
import production_lens as lens
SKY=HERE.parent/'sun'/'clean'
FIRST=HERE.parent/'film'/'strip4k'/'0000.png'
def record(p,size,xy,r):
 return dict(path=str(p),dimensions=size,moon_xy_top=list(xy),reference_radius_px=r,sha256='unloaded')
roles={'B2Head':record(SKY/'F1440-wide.png',[7680,3216],[5094.,1165.14415451],894.),
       'B2Wide':record(SKY/'F1440-clean-wide.png',[3840,3840],[2547.,1698.57207726],447.),
       'emulsion1205':record(FIRST,[3840,1608],[1924.17119865837,812.880652950465],552.)}
code,shader=lens.make('refined')
assert code==(PLATE/'phase2-refined-transport.py').read_text(encoding='utf8')
assert shader==(PLATE/'phase2-refined-port.glsl').read_text(encoding='utf8')
shader=shader.replace('uniform vec2 thinLens;', 'uniform vec2 thinLens;uniform float phase;')
shader=lens.patch(shader,' vec3 observed=energy*trans+mirrored*(1.-smoothstep(1197.8,1204.,f));',(HERE/'light.glsl').read_text(encoding='utf8'))
code=lens.patch(code,'vec3 plane=normalize(fw+activity*(.044*right-.031*up));','''float hinge=.89*smoothstep(30.,64.,phase)*(1.-smoothstep(130.,169.,phase));
   vec3 plane=normalize(mix(fw+activity*(.014*right-.012*up),-normalize(axisN),hinge));''')
# Add a soft photographic lamp, reflected by the flange. It fades as the objective
# comes on axis. Stay on the existing roof facets (including screw heads).
code=lens.patch(code," assert 'focalPlane' not in comp",''' comp=comp.replace('vec3 here=C*m.props.z+liner(p);',"""vec3 here=C*m.props.z+liner(p);
  float activeLamp=smoothstep(13.,63.,phase)*(1.-smoothstep(158.,208.,phase));
  vec3 specDir=reflect(d,n);
  vec3 lamp=normalize(.21*locX+.29*locY+.91*axisN);
  float dx=dot(specDir-lamp,locX);
  float dy=dot(specDir-lamp,locY);
  float keyGlow=exp(-dx*dx/.11-dy*dy/.28);
  float rib=exp(-dx*dx/.0035-dy*dy/.38);
  float satin=exp(-pow(abs((dx+.774+.23*dy)/.13),2.))*exp(-dy*dy/.32);
  float vs=length(local_f.xy);
  float flange=1.-smoothstep(.118,.124,vs);
  float localLight=1.-smoothstep(.5,1.8,rr);
  here+=localLight*activeLamp*(C*max(.0,dot(lamp,n))*.051*vec3(.53,.72,1.)
       +vec3(.051,.07,.107)*keyGlow*(.5+metal)
       +vec3(.055,.087,.151)*rib*(.4+metal)
       +vec3(.139,.122,.084)*satin*(.085+.53*flange+metal));""")
 grade=grade.replace('z+g*.010','z+g*.004')
 assert 'focalPlane' not in comp''')
g={'__name__':'vfx_port','__file__':str(PLATE/'production_lens.py'),'INPUTS':roles,'PORT_SHADER':shader,'MODE':'refined'}
exec(compile(code,'isolated optical functions','exec'),g)
load8=g['image_tex']
def load_texture(ctx,p,slot):
 if slot!=8:return load8(ctx,p,slot)
 import subprocess as sp
 # Stream 16-bit RGB tiles into half-float texture storage in GL coordinates.
 W,H=roles['B2Head']['dimensions']
 assert W==7680 and H==3216 and lens.load(p.with_suffix('.json'))['bits']==16
 tex=ctx.texture((W,H),3,dtype='f2')
 with sp.Popen(['ffmpeg','-nostdin','-v','error','-threads','2','-i',str(p),'-frames:v','1','-filter_threads','2','-pix_fmt','rgb48le','-f','rawvideo','pipe:1'],stdout=sp.PIPE) as pipe:
  for y in range(0,H,64):
   rows=min(H-y,64)
   v=np.frombuffer(pipe.stdout.read(W*rows*6),'<u2').reshape(rows,W,3)
   buf=(v[::-1].astype('f')/65535.).astype('f2')
   tex.write(buf,viewport=(0,H-y-rows,W,rows),alignment=1)
  assert pipe.wait()==0
 tex.repeat_x=False;tex.repeat_y=False;tex.build_mipmaps()
 tex.filter=(g['gl'].LINEAR_MIPMAP_LINEAR,g['gl'].LINEAR)
 tex.use(slot);return tex
g['image_tex']=load_texture
C,N,X,Y,norm=[g[k] for k in ('C','N','X','Y','norm')]
Z=g['previous']
TEMPLATE=g['view'](1193.)
deg=math.pi/180
def clamp(x):return max(0.,min(1.,x))
def ease(a,b,t):x=clamp((t-a)/(b-a));return x*x*(3-2*x)
def smooth(values,x,log=False):
 # Interpolating PCHIP spline. Endpoint slopes are computed on the first span.
 x=min(max(x,values[0][0]),values[-1][0])
 vx=[j[0] for j in values]; vy=[math.log(j[1]) if log else j[1] for j in values]
 i=sum(x>=xx for xx in vx[1:-1])
 h=[b-a for a,b in zip(vx,vx[1:])]
 slopes=[(b-a)/d for a,b,d in zip(vy,vy[1:],h)]
 def grad(j):
  if j==0:return slopes[0]
  if j==len(vx)-1:return slopes[-1]
  a,b=slopes[j-1:j+1]
  return 0. if a*b<=0 else (3*(h[j-1]+h[j]))/((2*h[j]+h[j-1])/a+(h[j]+2*h[j-1])/b)
 t=(x-vx[i])/h[i]; v=vy[i]+(vy[i+1]-vy[i])*(3-2*t)*t*t+h[i]*(grad(i)*(1-t)-grad(i+1)*t)*t*(1-t)
 return math.exp(v) if log else v
def camera(frame):
 t=max(0.,min(237.,frame))
 inp=TEMPLATE.copy()
 # Radius corresponds to a 59.2 mm point on the telescope port.
 radius=smooth([(0,3.3),(20,7.3),(40,22),(60,104),(79,247),(104,438),(132,481),(164,527),(181,574),(202,710),(218,1180),(229,2000),(237,2543.466)],t,True)
 dist=smooth([(0,39.),(28,14.),(60,4.74),(89,2.75),(123,1.87),(171,1.35),(211,.892),(237,.5477778241325463)],t,True)
 polar=deg*smooth([(0,62),(26,56),(59,57),(83,48),(111,30),(146,18),(185,7),(221,0),(237,0)],t)
 az=deg*smooth([(0,-66),(38,-46),(68,-34),(103,5),(144,51),(182,110),(230,127),(237,127)],t)
 angle=deg*smooth([(0,-12),(37,7),(75,20),(129,0),(170,-12),(221,0),(237,0)],t)
 pos=math.cos(polar)*N+math.sin(polar)*(math.cos(az)*X+math.sin(az)*Y)
 cam=C+pos*dist
 look=-pos
 sky=math.cos(angle)*Y+math.sin(angle)*X
 right=norm(np.cross(look,sky));up=norm(np.cross(right,look))
 sc=1280*.0592/(dist*radius)
 dx=smooth([(0,-145),(18,-263),(58,405),(83,318),(127,-80),(156,-157),(190,-26),(219,0),(237,0)],t)
 dy=smooth([(0,-31),(29,73),(65,65),(120,-18),(148,-52),(197,0),(237,0)],t)
 fw=norm(look+(dx*right+dy*up)*sc/1280)
 right=norm(np.cross(fw,sky));up=norm(np.cross(right,fw))
 inp.update(cam=cam,fw=fw,up=up,right=right,scale=sc,secs=t/24,time0=t/24)
 lx,ly,r=Z.coords(inp);lx*=2;ly=1072-ly*2;r*=2
 moon=smooth([(0,1.6),(60,47),(93,161),(130,207),(170,242),(196,270),(213,309),(228,357),(237,368),(238,368)],t)
 drift=1.-ease(148.,223.,t)
 tx,ty=[v/1.5 for v in roles['emulsion1205']['moon_xy_top']]
 px=lx+(tx-1280)*(1-drift)+.124*r*drift
 py=ly+(536-ty)*(1-drift)+.081*r*drift
 spectral=smooth([(0,1147.),(60,1176.),(115,1182.),(162,1189.),(193,1195.),(217,1199.),(234,1203.5),(237,1204.),(238,1204.)],t)
 focal=dist if t<20 else float((C-.00165*N-cam)@fw)
 focus=float(.018/(2*sc*8.8))*ease(18,68,t)*(1.-ease(207,236,t))
 ratio=g['SZ'][0]/2560
 inp.update(portField=[float(px*ratio),float(py*ratio),float(moon*ratio),float(spectral)],phase=float(t),thinLens=[focus,focal])
 return inp
def sheet(dst,ids):
 count=4
 W,H=462,194
 out=Image.new('RGB',(W*count,(H+18)*math.ceil(len(ids)/count)),(10,13,18))
 d=ImageDraw.Draw(out)
 for j,f in enumerate(ids):
  x,y=j%count*W,j//count*(H+18)
  a=Image.open(dst/f'{f:04}.png')
  out.paste(a.resize((W,H),Image.Resampling.LANCZOS),(x,y));d.text((x+3,y+H),str(f))
 out.save(dst.with_suffix('.jpg'),quality=94)
def render(args):
 dst=HERE/args.folder
 assert dst.resolve().parent==HERE
 dst.mkdir(exist_ok=True)
 params=dst/'meta';params.mkdir(exist_ok=True)
 ids=[int(x) for x in args.keys.split(',')] if args.keys else list(range(args.start,args.stop))
 assert ids and all(0<=f<238 for f in ids)
 assert args.width%160==0
 if args.dark:
  assert args.folder!='final4k' and max(ids)<116
  def testchart(ctx,p,slot):
   tex=ctx.texture((8,8),3,bytes(8*8*3),alignment=1)
   tex.repeat_x=False;tex.repeat_y=False;tex.build_mipmaps();tex.use(slot);return tex
  g['image_tex']=testchart
 else:
  for a in roles.values():
   p=Path(a['path'])
   with Image.open(p) as im:assert im.size==tuple(a['dimensions']) and im.mode=='RGB',(p,im.mode,im.size)
   a['sha256']=lens.sha(p)
   if p.parent==SKY:
    q=lens.load(p.with_suffix('.json'))
    assert q['sha256']==a['sha256'] and np.allclose(q['moonXY'],a['moon_xy_top'],atol=1e-5,rtol=0)
    assert abs(q['radius']-a['reference_radius_px'])<.01
 if args.folder=='final4k':
  assert args.width==3840 and args.spp>=192 and not args.dark
  if (params/'inputs.json').is_file():assert json.loads((params/'inputs.json').read_text())==roles
  else:(params/'inputs.json').write_text(json.dumps(roles,indent=2))
 g['SZ']=(args.width,args.width*67//160)
 r,env,sky,grade,map0=g['engine']()
 assert r.ntri==486632
 (params/'setup.json').write_text(json.dumps(dict(source=str(PLATE),id=r.geometry,shader=lens.sha_text(r.shader),params=vars(args))),encoding='utf8')
 for i in ids:
  if (HERE/'STOP').exists() or (HERE.parent/'STOP').exists():return
  sh=.121+.077*ease(102,165,i)-.049*ease(196,229,i)
  pic,m=r.render(camera,i,args.spp,6,sh,sky,grade,envsrc=map0)
  arr=np.frombuffer(r.aovs[-1].read(),np.float32).reshape(g['SZ'][1],g['SZ'][0],4)
  assert np.isfinite(arr).all()
  mask=arr[:,:,3];cov=float(mask.mean())
  m['port_coverage']=cov;m['camera']['portXYR']=[float(args.width/1280*x)for x in Z.coords(camera(i))]
  path=dst/f'{i:04}.png'
  tmp=path.with_suffix('.part')
  pic.save(tmp,format='PNG',compress_level=2);tmp.replace(path)
  m.update(sha256=lens.sha(path),frame=i,script=lens.sha(HERE/'port.py'),optics=lens.sha(HERE/'light.glsl'))
  (params/f'{i:04}.json').write_text(json.dumps(m,indent=1),encoding='utf8')
  print('f',i,'coverage',round(cov,5),'time',m['wall_s'],flush=True)
 r.ctx.release()
 if args.keys:sheet(dst,ids)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('--folder',default='study')
 p.add_argument('--dark',action='store_true')
 p.add_argument('--keys',default=None)
 p.add_argument('--start',default=0,type=int);p.add_argument('--stop',default=238,type=int)
 p.add_argument('--width',default=960,type=int);p.add_argument('--spp',default=12,type=int)
 render(p.parse_args())
