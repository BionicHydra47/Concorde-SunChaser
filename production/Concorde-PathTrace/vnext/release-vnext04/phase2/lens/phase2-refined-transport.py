"""V04 P1.6c refinement: original B trajectory and two-interface optics."""
from pathlib import Path
import ast,sys,argparse,math,json,numpy as np,shutil,hashlib
from PIL import Image
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parent;R=H.parents[1]
assert H==(Path(__file__).resolve().parents[5] / 'Concorde-PathTrace/vnext/release-vnext04/phase2/lens')
sys.path.insert(0,str(R/'phase1p5/lens'))
import optic as previous
rt,prep,norm=previous.rt,previous.prep,previous.norm
C,N,X,Y=previous.C,previous.N,previous.X,previous.Y
gl=previous.moderngl
B=R/'phase1p6-optics-abc/B-portal'
F1440=Path(INPUTS['B2Head']['path'])
WIDE=Path(INPUTS['B2Wide']['path'])
CELL=Path(INPUTS['emulsion1205']['path'])
SHAH=INPUTS['B2Head']['sha256']; SHAW=INPUTS['B2Wide']['sha256']; CELL_SHA=INPUTS['emulsion1205']['sha256']
SZ=(2560,1072)
def glxy(role):
 r=INPUTS[role];x,y=r['moon_xy_top'];return [x,r['dimensions'][1]-y]
M=glxy('B2Head')
ENABLE_DOF=True
e=previous.ease
def view(f):
 # P1.5 aircraft route, but no invisible syringe-like speed jump at F1201.
 # First match F1107 precisely. Past 1193 the camera itself dollies, never scales a mask.
 a=previous.view(min(f,1195.))
 if f>1193:
  start=previous.view(1193.);n=norm(a['cam']-C)
  att=e(1193.,1196.8,f)
  n=norm((1.-att)*n+att*N)
  
  t=max(0.,f-1193.)
  r0=previous.coords(start)[2]
  # a continuous physical push accelerating into the near pupil.
  r=r0+5.1*t+0.755*t**3
  a['cam']=C+n*(640*.0592/(start['scale']*r))
  fw=norm(C-a['cam']);a['fw']=fw;ey=norm((1.-att)*a['up']+att*Y);a['right']=norm(np.cross(fw,ey));a['up']=norm(np.cross(a['right'],fw))
  a['scale']=start['scale']
  a['secs']=(f-1100.)/24.
  a['time0']=a['secs']
 lx,ly,r=previous.coords(a)
 if f<=1193:
  lunarR=.555*r
 else:
  t=(f-1193.)/11.
  low=.555*previous.coords(previous.view(1193.))[2];hi=184.45
  lunarR=(1.-(t*t*(3.-2.*t)))*low+(t*t*(3.-2.*t))*hi+4.*t*(1.-t)*e(1196.,1200.,f)
 g=e(1184.,1204.,f)
 drift=r*np.array([.104,-.042])*e(1168.,1184.,f)*(1.-e(1197.,1202.,f))
 centre=(1.-g)*np.array([lx,ly])+g*np.array([641.47,270.72])+drift
 # Approved camera is computed in world metres using its original
 # 1280 reporting convention; only the sensor-space registration is 2x.
 emu=INPUTS['emulsion1205'];z=e(1198.,1204.,f)
 delta=np.array(emu['moon_xy_top'])-np.array([1282.94,541.44])
 xy=2.*centre+delta*z
 r2=2.*lunarR+(emu['reference_radius_px']-368.90)*z
 a['portField']=[float(xy[0]),float(SZ[1]-xy[1]),float(r2),float(f)]
 # 36 mm equivalent; radius = f/(2 N). Focus plane intersects the
 # optical axis at the crown glass surface, a common conjugate for the
 # phased optical image. Each ray, not the finished pixels, uses it.
 act=e(1174.,1185.,f)*(1.-e(1201.5,1204.,f))
 focal=.018/a['scale']; fstop=.94
 focus=float((C-.00165*N-a['cam'])@a['fw'])
 a['thinLens']=[float(act*focal/(2.*fstop)) if ENABLE_DOF else 0.,focus]
 return a
def image_tex(ctx,p,slot):
 im=Image.open(p).convert('RGB').transpose(Image.Transpose.FLIP_TOP_BOTTOM)
 tex=ctx.texture(im.size,3,im.tobytes(),alignment=1)
 tex.repeat_x=False;tex.repeat_y=False;tex.build_mipmaps();tex.filter=(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR)
 tex.use(slot);return tex
def engine():
 g,base,uniform,bvh,QUAD,sky,grade,EDL=rt.read_engine()
 mesh,bvh=previous.flight_geometry()
 # Normalize the original fastener plates shading, not their measured topology.
 xyz=(mesh[:,:,:3].mean(axis=1)-C)@np.stack((X,Y,N)).T
 rho=np.linalg.norm(xyz[:,:2],axis=1)
 mount=(rho>.059)&(rho<.1165)&(xyz[:,2]>-.004)&(xyz[:,2]<.013)&(mesh[:,0,12]<1.)
 assert 4490<mount.sum()<7400
 mesh[mount,:,12]=21.
 g.update(QUAD=QUAD,uniform=uniform,sha=rt.digest,base=base,build_bvh=bvh,EDL=EDL,gl=gl)
 s=rt.text(rt.O/'flight_backend.py')
 src=[ast.get_source_segment(s,x) for x in ast.parse(s).body if isinstance(x,(ast.FunctionDef,ast.ClassDef)) and x.name in ('env_shader','sobol','vdc','Render')]
 exec(compile('\n\n'.join(src),'P1.6 B: primary and indirect transport','exec'),g)
 sys.path.insert(0,str(rt.O));from net import pathnets
 # Input only validated shader from P1.5 (not its images). Remove all its optical internals.
 comp=rt.text(R/'phase1p5/lens/frames/meta/roof-integrated.comp')
 assert 'precisionLens' in comp and 'roofPhoto' not in comp
 import re
 comp=re.sub(r'^#define LEAF \d+\n#define PROOF 1\n\n','',comp,flags=re.M)
 i=comp.index('// A distant luminous sphere');k=comp.index('// The input mesh is',i)
 # Environment and exterior model are the same relative photometry, without any non-B2 eclipse.
 comp=comp[:i]+comp[k:]
 i=comp.index('vec3 eclipseBackdrop(');k=comp.index('vec3 liner(',i)
 comp=comp[:i]+PORT_SHADER+'\n'+comp[k:]
 comp=comp.replace(' vec3 beta=vec3(1.),L=vec3(0.);',''' vec3 dPin=d;
 if (thinLens.x>0.) {
   vec2 s=pair2(24u);
   vec2 ap=thinLens.x*sqrt(s.x)*vec2(cos(TAU*s.y),sin(TAU*s.y));
   // Small physical focus-plane tilt of the virtual close-up camera.
   // The plane still intersects the crown; projected roof edges go soft.
   float activity=smoothstep(1174.,1186.,portField.w)*(1.-smoothstep(1200.8,1204.,portField.w));
   vec3 plane=normalize(fw+activity*(.044*right-.031*up));
   vec3 focusAnchor=apertureCentre-.00165*normalize(axisN);
   vec3 focus=cam+dPin*dot(focusAnchor-cam,plane)/max(.045,dot(dPin,plane));
   o=cam+ap.x*right+ap.y*up;
   d=normalize(focus-o);
 }
 vec3 beta=vec3(1.),L=vec3(0.);''')
 comp=comp.replace('bool stem=true','vec4 through=vec4(0.);bool stem=true')
 comp=comp.replace('bool moonIntercept=false,limbPassed=false,frontMoon=false,frontLimb=false;','').replace('moonIntercept=false;limbPassed=false;','')
 comp=comp.replace('eclipseBackdrop(o,d,cone,delta)','clearRoofSky(o,d,cone,delta)')
 comp=comp.replace('if(moonIntercept)silhouette.y=1.;','').replace('if(limbPassed)silhouette.z=1.;','')
 comp=comp.replace('if(kind>=11){','if(kind==11){')
 comp=comp.replace('vec3 outGlass=precisionLens(p,d);','''vec4 samplePort;
    vec3 outGlass=traversePortal(p,d,uv*dim,depth==0,samplePort);
    if(depth==0)through=samplePort;''')
 i=comp.index('   vec3 l;vec3 key=sampleCorona(');k=comp.index('   vec3 mdir=sampleRim(',i)
 comp=comp[:i]+'   int sh; float st; vec2 sb;\n'+comp[k:]
 comp=comp.replace('   float alpha=rough*rough,a2=alpha*alpha;', '''   vec3 local_f=transpose(mat3(locX,locY,normalize(axisN)))*(p-apertureCentre);
   float rr=length(local_f.xy);
   float reach=(1.-smoothstep(.159,.283,rr))*(1.-smoothstep(.024,.043,abs(local_f.z)))*
               smoothstep(1154.,1176.,portField.w);
   if (kind==21 || reach>.00001) {
     float pxmm=2000.*scale*length(cam-apertureCentre)/dim.x;
     vec3 q=local_f*1000.;
     // Spatially stable fine enamel, muted when below this ray's footprint.
     float fine=(sin(q.x*3.17+sin(q.y*.96)*2.2)*sin(q.y*3.73+sin(q.x*1.44)))*
         (1.-smoothstep(.22,.60,pxmm));
     float orange=sin(.92*q.x+.91*q.y)*sin(.77*q.y-.84*q.x);
     float flow=.63*fine+.37*orange;
     vec3 coat=C;
     float filmAO=1.;
     if (kind==21) {
       float mach=smoothstep(.28,.75,metal);
       float slot=1.-smoothstep(.01,.105,dot(C,vec3(.24,.67,.09)));
       float edge=1.-max(.0,dot(n,normalize(axisN)));
       // Machined original fasteners preserve their recesses and topology.
       // Outer flange is satin painted alloy, not bare nickel and not blue rubber.
       vec3 enamel=mix(C,vec3(.665,.705,.750),.67*(1.-mach));
       vec3 steel=mix(C,vec3(.272,.321,.384),.13);
       coat=mix(enamel,steel,mach);
       filmAO=(1.-.13*slot)*(1.-.075*edge);
       float useMetal=mix(.115,.86,mach);
       metal=mix(metal,useMetal,reach*.81);
       float granular=mix(.340,.207,mach)+mix(.054,.017,mach)*flow;
       rough=mix(rough,granular,reach*.89);
     } else {
       rough=mix(rough,.307+.062*flow,reach*.74);
       float seam=exp(-pow((rr-.1137)/.0019,2.));
       filmAO=1.-.072*seam*max(.0,dot(n,normalize(axisN)));
       coat*=1.+.013*flow;
     }
     C=mix(C,coat*filmAO,reach);
   }
   float alpha=rough*rough,a2=alpha*alpha;''')
 # Keep opaque and transmitted radiance separate until the display/light sensor response.
 comp=comp.replace(' vec4 add=vec4(L,z)/float(spp);',''' vec4 oldPort=j==0?vec4(0.):imageLoad(portSamples,px);
 imageStore(portSamples,px,oldPort+through/float(spp));
 vec4 add=vec4(L,z)/float(spp);''')
 assert 'focalPlane' not in comp and 'curtain' not in grade and 'precisionLens' not in comp and 'upperSky(' not in comp and 'moonIntercept' not in comp
 grade=grade.replace('uniform float power,focus;','uniform float power,focus;uniform sampler2D plateThrough;')
 grade=grade.replace(' color=vec4(z+g*.014,1.);',''' vec4 port=texture(plateThrough,U);
 vec3 scene=pow(max(z+g*.010,vec3(0.)),vec3(2.2));
 vec3 exposed=pow(max(scene*(1.-port.a)+port.rgb,vec3(0.)),vec3(1./2.2));
 color=vec4(exposed,1.);''')
 assert 'plateThrough,U' in grade
 r=g['Render'](SZ,True,2048,mesh=mesh,shader=comp)
 r.net=r.ctx.buffer(pathnets(4096));r.net.bind_to_storage_buffer(3)
 r.aovs=[r.ctx.texture(SZ,4,dtype='f4') for _ in range(4)]
 for k,t in enumerate(r.aovs,2):t.bind_to_image(k,read=True,write=True)
 r.aovs[-1].use(11)
 r.skyTex=[image_tex(r.ctx,p,8+i) for i,p in enumerate((F1440,WIDE,CELL))]
 uniform(r.cs,B2Head=8,B2Wide=9,emulsion1205=10,srcMoon=M,wideMoon=glxy('B2Wide'),emulsionMoon=glxy('emulsion1205'),sourceRadius=INPUTS['B2Head']['reference_radius_px'],overscanRadius=INPUTS['B2Wide']['reference_radius_px'],emulsionRadius=INPUTS['emulsion1205']['reference_radius_px'],locX=X,locY=Y)
 r.program(grade,plateThrough=11)
 return r,g,sky,grade,g['env_shader'](sky)
def save_meta(p,f,m):
 tmp=p.with_suffix('.part');tmp.write_text(json.dumps(dict(frame=f,**m),indent=2),encoding='utf8');tmp.replace(p)
def render(dst,frames,spp):
 assert dst.parent==H and dst.resolve().parent==H and not (H/'READY.json').exists()
 assert all(1108<=f<=1219 for f in frames)
 assert not (H/'STOP').exists() and not (H.parent/'STOP').exists()
 dst.mkdir(exist_ok=True);meta=dst/'meta';meta.mkdir(exist_ok=True)
 head=[f for f in frames if f<1205]
 if head:
  r,g,sky,grade,env=engine()
  (meta/('portal-integrated-'+MODE+'.comp')).write_text(r.shader,encoding='utf8')
  (meta/('portal-grade-'+MODE+'.glsl')).write_text(grade,encoding='utf8')
  samples=[]
  for f in head:
   if (H/'STOP').exists() or (H.parent/'STOP').exists():return
   sh=.34*(1.-.57*e(1174.,1204.,f))
   im,m=r.render(view,f,spp,6,sh,sky,grade,envsrc=env)
   rgb=np.frombuffer(r.aovs[-1].read(),np.float32).reshape(SZ[1],SZ[0],4)
   assert np.isfinite(rgb).all(),(f,np.sum(~np.isfinite(rgb)),np.argwhere(~np.isfinite(rgb))[:9].tolist())
   plate=rgb[:,:,3];through=list(map(float,[plate.mean(),plate.min(),plate.max()]))
   target=dst/f'F{f:04}.png';temp=target.with_suffix('.part');im.save(temp,format='PNG',compress_level=2);temp.replace(target)
   a=view(f);base_cam=json.loads((B/'frames/meta'/f'F{f:04}.json').read_text('utf8'))['camera']
   assert all(m['camera'][k]==v for k,v in base_cam.items() if k!='portField')
   m.update(phase=2,production_quality=True,source_mode=MODE,lensXYR_2560=[2.*v for v in previous.coords(view(f))],
      sha256=prep.sha(target),b2_head=SHAH,b2_wide=SHAW,first_negative_sha256=CELL_SHA,
            ray_thin_lens_radius_m=a['thinLens'][0],ray_focus_distance_m=a['thinLens'][1],ray_focus_tilt_camera_basis=[.044,-.031],ray_focus_world_m=(C-.00165*N).tolist(),
            bore_coverage=through,lensXYR=previous.coords(view(f)),
            aperture_radius_mm=51.65,glass_curve_front_mm=281.,glass_curve_back_mm=274.)
   save_meta(meta/f'F{f:04}.json',f,m)
   samples.append(dict(frame=f,transport=through,projected_port=m['lensXYR'],view=view(f)['portField'],gpu_seconds=m['wall_s']))
   print(f,'transmission',round(through[0],6),'Rport',round(m['lensXYR'][2],2),'Rmoon',round(view(f)['portField'][2],2),flush=True)
  (meta/('portal-geometry-'+MODE+'.json')).write_text(json.dumps(samples,indent=2),encoding='utf8')
  r.ctx.release()
 for f in frames:
  if f<1205:continue
  if (H/'STOP').exists() or (H.parent/'STOP').exists():return
  name=f'F{f:04}.png'
  r=B/'landing';record=json.loads((r/'meta'/f'F{f:04}.json').read_text(encoding='utf8'));p=dst/name;tmp=p.with_suffix('.part')
  assert record['sha256']==prep.sha(r/name) and record['b2_head']==SHAH and record['b2_wide']==SHAW and record['shutter_overlay'] is False
  shutil.copyfile(r/name,tmp);tmp.replace(p)
  shutil.copyfile(r/'meta'/f'F{f:04}.json',meta/f'F{f:04}.json')
 assert prep.sha(F1440)==SHAH and prep.sha(WIDE)==SHAW
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('out');p.add_argument('frames');p.add_argument('spp',type=int);p.add_argument('--pinhole',action='store_true');a=p.parse_args();ENABLE_DOF=not a.pinhole
 frames=[]
 for token in a.frames.split(','):
  lim=token.split('-');frames+=list(range(int(lim[0]),int(lim[-1])+1))
 out=H/a.out
 if a.out=='frames':
  assert not a.pinhole and frames==list(range(1108,1220))
  render(out,[f for f in frames if 1147<=f<=1204],a.spp)
  if not (H/'STOP').exists() and not (H.parent/'STOP').exists():
   for f in frames:
    if 1147<=f<=1204:continue
    n=f'F{f:04}.png';b=B/'frames'/n
    assert prep.sha(b)==BASE['sha256'][n]
    tmp=(out/n).with_suffix('.part');shutil.copyfile(b,tmp);tmp.replace(out/n)
    shutil.copyfile((B/'frames/meta'/n).with_suffix('.json'),(out/'meta'/n).with_suffix('.json'))
 else:
  render(out,frames,a.spp)
