"""Native 2560 Step 2 / B-Refined. Render only after Step 1 and film anchor."""
from pathlib import Path
import argparse,hashlib,json,sys,math,re,time,os
import numpy as np
from PIL import Image
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parent; P2=H.parent; R=P2.parent
assert H==(Path(__file__).resolve().parents[5] / 'Concorde-PathTrace/vnext/release-vnext04/phase2/lens')
B=R/'phase1p6-optics-abc/B-portal'
REF=R/'phase1p6-optics-abc/B-refined'
SZ=(2560,1072); W,Hpx=SZ
SOURCES={
 'early':(B/'portal.py','d24bd36601d6c9cdda4e4484ca4f5547440e7fdd36527e1b76ded75937913039',B/'port.glsl','7590b54d8d2cc1ece81de647e301b1576ade3116c11365ba508ea3e6160e80b4'),
 'refined':(REF/'refined.py','da7aff7745b2560649eb029b7ce932e5c2f3cb653699427e68a3abc648499552',REF/'port.glsl','b807269cf14453a2e2caa09ac5c2ed774250b3fed9f256b9f81704e5286381d5')}
LOCKED_REF_SHA='429032f2593beb600d81c1db5f4aa4c0d23ff1081668fcaa240624eb872bfd11'
OLD_INPUTS={'B2Head':'47c3282c7ff2006f9ce4c569de8f49e51bb9faa50cc4d4f210104af599f11e0b',
            'B2Wide':'9ba9757f5619a7022c52832e18254aefd74f7e587b5f4cc1b525fdafdc9d12e2',
            'emulsion1205':'64b3663107ad8df0859b0c086f7cd26637b6217248453790717a1b4f00f9f06e'}
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):
 with p.open('rb') as fd:return hashlib.file_digest(fd,'sha256').hexdigest()
def sha_text(s):return hashlib.sha256(s.encode('utf8')).hexdigest()
def write(p,ob):
 tmp=p.with_suffix('.part')
 tmp.write_text(json.dumps(ob,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8');tmp.replace(p)
def patch(src,x,y):
 assert src.count(x)==1,(src.count(x),x)
 return src.replace(x,y)
def stopped():return any((d/'STOP').is_file() for d in (H,P2))
def rgb(p,expected):
 assert p.is_file() and p.resolve()==p and p.suffix.lower()=='.png'
 with Image.open(p) as im:
  assert im.size==expected and im.mode=='RGB',(p,im.size,im.mode)
  return np.asarray(im).copy()
def glow_measure(rgb0,center,r):
 # Robust crescent fit; choose the interior component and measure its area.
 # The window positions are on top-left pixel centres, positive y down.
 cx,cy=map(float,center)
 left=max(0,int(cx-r*1.13));top=max(0,int(cy-r*1.13))
 right=min(rgb0.shape[1],math.ceil(cx+r*1.13));bot=min(rgb0.shape[0],math.ceil(cy+r*1.13))
 light=np.asarray([.2126,.7152,.0722])
 y=rgb0[top:bot,left:right,:].astype('f4')@light
 xg,yg=np.meshgrid(np.arange(left,right)+.5,np.arange(top,bot)+.5)
 window=np.hypot(xg-cx,yg-cy)<r*1.065
 yy,xx=np.nonzero(window & (y<43.0))
 gx,gy=(float(xx.mean()+left+.5),float(yy.mean()+top+.5))
 ar=float(np.sqrt(len(xx)/np.pi))
 assert abs(ar/r-1.)<.065 and float(np.hypot(gx-cx,gy-cy))<9.,(center,r,ar,gx,gy)
 dd=np.hypot(xg-gx,yg-gy)
 ann=y[(dd>=ar*1.017)&(dd<=ar*1.035)]
 return dict(center_px_top=[gx,gy],radius_px=ar,inner_corona_luma=float(ann.mean()))
def checked_images(records):
 paths=(P2/'vfx-final/frames/F1440.png',P2/'vfx-final/reference/F1440-clean-wide.png',P2/'film/frames/F1205.png')
 dims=(SZ,(W,W),SZ)
 records={k:records[k] for k in OLD_INPUTS}
 pixels={}
 for (role,p),di in zip(zip(OLD_INPUTS,paths),dims):
  q=records[role]
  assert Path(q['path'])==p and q['dimensions']==list(di)
  d=sha(p);assert d==q['sha256'] and d!=OLD_INPUTS[role],(role,d)
  pixels[role]=rgb(p,di)
  assert hashlib.sha256(pixels[role].tobytes()).hexdigest()==q['raw_rgb24_sha256']
 return pixels
def register(cx,cy,rad,expected_vfx_sha,expected_film_sha):
 assert not stopped()
 rdy=P2/'vfx-final/READY.json'; ar=P2/'film/ANCHOR-F1205.json'
 assert sha(rdy)==expected_vfx_sha and sha(ar)==expected_film_sha,('gate signatures changed',rdy,ar)
 vf=load(rdy);fa=load(ar)
 assert vf['status']=='verified' and vf['branch']=='B2'
 assert {int(f) for f in vf['frames']}==set(range(1440,1662))
 assert not (H/'READY.json').exists() and not (H/'input-lock.json').exists()
 head=Path(P2/'vfx-final/frames/F1440.png')
 wide=Path(P2/'vfx-final/reference/F1440-clean-wide.png')
 plate=Path(P2/'film/frames/F1205.png')
 hh0=load(head.with_suffix('.json'));ww0=load(wide.with_suffix('.json'));ff0=load(plate.with_suffix('.json'))
 a,b=vf['frames']['1440'],vf['wide']
 assert a['png_sha256']==hh0['png_sha256']==sha(head)
 assert b['png_sha256']==ww0['png_sha256']==sha(wide)
 assert all(j['phase2'] and not j['phase1'] and j['branch']=='B2-nearside' for j in (a,b))
 assert all(j['aircraft_spp']>=512 and j['solar_shutter_strata']>=16 and j['solar_integral_samples']>=320 for j in (a,b)),('unexpected Step1 proof sampling',a['aircraft_spp'],a['solar_shutter_strata'],a['solar_integral_samples'])
 assert a['render_dimensions']==[5120,2144] and b['render_dimensions']==[5120,5120]
 assert a['dimensions']==[2560,1072] and b['dimensions']==[2560,2560]
 for f in ('1440','1661'):
  j=vf['frames'][f];q=Path(j['master'])
  assert q==P2/'vfx-final/masters5k'/f'F{f}.png' and q.resolve()==q
  assert sha(q)==j['master_sha256']
  with q.open('rb') as fd:ihdr=fd.read(33)
  assert ihdr[:8]==b'\x89PNG\r\n\x1a\n' and ihdr[12:16]==b'IHDR'
  assert [int.from_bytes(ihdr[x:x+4],'big') for x in (16,20)]==[5120,2144]
  assert ihdr[24:26]==bytes([16,2]),('master not RGB48',q)
 assert fa['frame']==1205 and ff0['frame']==1205,(fa.keys(),ff0.keys())
 filmsha=ff0.get('png_sha256',ff0.get('sha256'))
 assert filmsha==sha(plate) and filmsha!=OLD_INPUTS['emulsion1205']
 # The authorizing anchor document must bind the exact final PNG, not
 # simply mention a frame number and a loosely related timeline.
 assert re.search(r'(?<![a-f0-9])'+filmsha+r'(?![a-f0-9])',json.dumps(fa).lower())
 sources=fa['inputs']
 for k,pth,ref in (('incoming',head,a),('wide',wide,b),('hero',P2/'vfx-final/frames/F1661.png',vf['frames']['1661'])):
  row=sources[k]
  assert Path(row['path'])==pth and row['sha256']==ref['png_sha256']
  assert sha(pth)==row['sha256']
 for j in (ff0,fa):
  assert j['b2_head_sha256']==a['png_sha256'] and j['b2_wide_sha256']==b['png_sha256']
 registration=ff0['registration']
 assert np.linalg.norm(np.subtract(registration['moonXY'],[cx,cy]))<.03
 assert abs(registration['designed_radius']-rad)<1.e-6
 hc=np.asarray(a['camera']['moonXY'],dtype=float)
 assert np.allclose(hc,b['camera']['moonXY'],atol=.01,rtol=0.)
 assert abs(a['camera']['radius']-b['camera']['radius'])<.01
 dy=-float(b['wide_y_origin_2560']);assert dy==(W-Hpx)/2
 wc=hc+np.array([0.,dy])
 assert np.isclose(rad,368.,atol=.95) and np.linalg.norm(np.array([cx,cy])-[1282.94,541.44])<2.0
 def reg(path,size,centre,rr):
  raw=rgb(path,size);rsha=hashlib.sha256(raw.tobytes()).hexdigest()
  return dict(path=str(path),sha256=sha(path),raw_rgb24_sha256=rsha,dimensions=list(size),
              moon_xy_top=list(map(float,centre)),reference_radius_px=float(rr),
              measured=glow_measure(raw,centre,rr),**({'payload_rgb24_bytes':len(raw.tobytes())}))
 roles=dict(B2Head=reg(head,SZ,hc,a['camera']['radius']),
            B2Wide=reg(wide,(W,W),wc,b['camera']['radius']),
            emulsion1205=reg(plate,SZ,[cx,cy],rad))
 assert a['raw_sha256']==roles['B2Head']['raw_rgb24_sha256'] and b['raw_sha256']==roles['B2Wide']['raw_rgb24_sha256']
 for k in ('raw_rgb24','raw_rgb24_sha256','rgb24_sha256','raw_sha256'):
  if k in ff0:assert ff0[k]==roles['emulsion1205']['raw_rgb24_sha256'],(k,ff0[k])
 pix=checked_images(roles)
 # B2 uses the same scale and angular center; wide differs only across
 # overscan/film-grain. Test cropped pixel alignment rather than trusting a name.
 delta=np.abs(pix['B2Head'].astype('i2')-pix['B2Wide'][int(dy):int(dy)+Hpx].astype('i2'))
 profile=float(delta.mean())
 assert profile<3.0,('B2 full-size wide crop mismatch / pixels', profile)
 v=dict(phase=2,orientation='pixel centers, top-left origin',input_roles=roles,
        step1_gate=dict(path=str(rdy),sha256=sha(rdy)),film_anchor=dict(path=str(ar),sha256=sha(ar)),
        head_wide_crop_mae_rgb=profile)
 write(H/'input-lock.json',v)
 print('formal assets verified',profile)
 print(json.dumps(roles,indent=2))
 return v
def formal_port(src):
 s=src
 start=s.index('uniform vec2 srcMoon;');stop=s.index('vec3 clearRoofSky(',start)
 s=s[:start]+'''uniform vec2 srcMoon,wideMoon,emulsionMoon; // GL pixel centres, Y up
uniform float sourceRadius,overscanRadius,emulsionRadius;
vec3 portalSky(vec2 angle,float mip){
 vec2 headSize=vec2(textureSize(B2Head,0));
 vec2 wideSize=vec2(textureSize(B2Wide,0));
 vec2 pixel=srcMoon+sourceRadius*angle;
 vec2 skyPixel=wideMoon+overscanRadius*angle;
 vec2 fence=clamp(skyPixel,vec2(2.),wideSize-2.);
 float over=length(skyPixel-fence)/(wideSize.x*300./1280.);
 vec3 wide=textureLod(B2Wide,fence/wideSize,mip).rgb*exp(-.45*over);
 vec2 border=min(pixel,headSize-pixel);
 float main=smoothstep(-headSize.x*6./1280.,0.,min(border.x,border.y));
 return mix(wide,textureLod(B2Head,pixel/headSize,mip).rgb,main);
}
'''+s[stop:]
 s=patch(s,' vec2 dims0=vec2(1280.,536.);', ' vec2 dims0=vec2(textureSize(emulsion1205,0));')
 s=patch(s,'float main=smoothstep(-12.,4.,min(z.x,z.y));','float main=smoothstep(-12.*dims0.x/1280.,4.*dims0.x/1280.,min(z.x,z.y));')
 s=patch(s,'.83*exp2(lod)/149.', '.83*exp2(lod)/sourceRadius')
 s=patch(s,' vec2 neg=vec2(641.47,536.-270.72)+ang*refR;',' vec2 neg=emulsionMoon+ang*emulsionRadius;')
 s=patch(s,' float lod=max(0.,log2(refR/max(1.2,portField.z)));',
  ' float lod=max(0.,log2(emulsionRadius/max(2.4,portField.z)));')
 assert '149.' not in s and '641.47' not in s and 'refR' not in s
 assert 'upperSky' not in s and 'ESO' not in s
 return s
def make(mode):
 path,pyhash,sp,ghash=SOURCES[mode]
 assert sha(path)==pyhash and sha(sp)==ghash and sha(REF/'READY.json')==LOCKED_REF_SHA
 shader=sp.read_text('utf-8-sig');s=path.read_text('utf-8-sig')
 bad_folder='B-refined' if mode=='refined' else 'B-portal'
 s=patch(s,"phase1p6-optics-abc\\"+bad_folder+"')","phase2\\lens')")
 i=s.index("MD=R/"); j=s.index('e=previous.ease',i)
 s=s[:i]+'''B=R/'phase1p6-optics-abc/B-portal'
F1440=Path(INPUTS['B2Head']['path'])
WIDE=Path(INPUTS['B2Wide']['path'])
CELL=Path(INPUTS['emulsion1205']['path'])
SHAH=INPUTS['B2Head']['sha256']; SHAW=INPUTS['B2Wide']['sha256']; CELL_SHA=INPUTS['emulsion1205']['sha256']
SZ=(2560,1072)
def glxy(role):
 r=INPUTS[role];x,y=r['moon_xy_top'];return [x,r['dimensions'][1]-y]
M=glxy('B2Head')
ENABLE_DOF=True
'''+s[j:]
 s=patch(s, " a['portField']=[float(centre[0]),float(SZ[1]-centre[1]),float(lunarR),float(f)]",
 ''' # Approved camera is computed in world metres using its original
 # 1280 reporting convention; only the sensor-space registration is 2x.
 emu=INPUTS['emulsion1205'];z=e(1198.,1204.,f)
 delta=np.array(emu['moon_xy_top'])-np.array([1282.94,541.44])
 xy=2.*centre+delta*z
 r2=2.*lunarR+(emu['reference_radius_px']-368.90)*z
 a['portField']=[float(xy[0]),float(SZ[1]-xy[1]),float(r2),float(f)]''')
 s=patch(s,"comp=comp[:i]+rt.text(H/'port.glsl')+'\\n'+comp[k:]",
         "comp=comp[:i]+PORT_SHADER+'\\n'+comp[k:]")
 s=patch(s,"uniform(r.cs,B2Head=8,B2Wide=9,emulsion1205=10,srcMoon=M,locX=X,locY=Y)",
 "uniform(r.cs,B2Head=8,B2Wide=9,emulsion1205=10,srcMoon=M,wideMoon=glxy('B2Wide'),emulsionMoon=glxy('emulsion1205'),sourceRadius=INPUTS['B2Head']['reference_radius_px'],overscanRadius=INPUTS['B2Wide']['reference_radius_px'],emulsionRadius=INPUTS['emulsion1205']['reference_radius_px'],locX=X,locY=Y)")
 s=patch(s,"(meta/'portal-integrated.comp').write_text(r.shader,encoding='utf8')",
             "(meta/('portal-integrated-'+MODE+'.comp')).write_text(r.shader,encoding='utf8')")
 s=patch(s,"(meta/'portal-grade.glsl').write_text(grade,encoding='utf8')",
             "(meta/('portal-grade-'+MODE+'.glsl')).write_text(grade,encoding='utf8')")
 s=patch(s, "(meta/'portal-geometry.json').write_text", "(meta/('portal-geometry-'+MODE+'.json')).write_text")
 s=patch(s, "m.update(sha256=prep.sha(target),b2_head=SHAH,b2_wide=SHAW,first_negative_sha256=CELL_SHA,",
 '''m.update(phase=2,production_quality=True,source_mode=MODE,lensXYR_2560=[2.*v for v in previous.coords(view(f))],
      sha256=prep.sha(target),b2_head=SHAH,b2_wide=SHAW,first_negative_sha256=CELL_SHA,''')
 # The Phase 1 audit equality also includes its reporting portField.
 # Required physical equalities remain, and the raster register is checked
 # independently as a scaled output. No deleted geometry or lens changes.
 if mode=='refined':
  s=patch(s,"assert all(m['camera'][k]==v for k,v in base_cam.items())",
          "assert all(m['camera'][k]==v for k,v in base_cam.items() if k!='portField')")
 return s,formal_port(shader)
def wet(lock,mode):
 s,t=make(mode)
 gg={'__name__':'phase2_lens_engine','__file__':str(H/'production_lens.py'),'INPUTS':lock['input_roles'],'PORT_SHADER':t,'MODE':mode}
 exec(compile(s,'authorized original lens transport: '+mode,'exec'),gg)
 return gg
def source_preflight(write_out=True):
 entries={}
 for k in SOURCES:
  code,optics=make(k);compile(code,'preflight '+k,'exec')
  assert "plateThrough,U" in code
  entries[k]=dict(original_source=str(SOURCES[k][0]),original_source_sha256=SOURCES[k][1],
                  original_shaders_sha256=SOURCES[k][3],phase2_transport_sha256=sha_text(code),phase2_port_sha256=sha_text(optics))
  if write_out:
   (H/f'phase2-{k}-transport.py').write_text(code,encoding='utf8',newline='\n')
   (H/f'phase2-{k}-port.glsl').write_text(optics,encoding='utf8',newline='\n')
 if write_out:
  cproof=raster_constant_preflight()
  write(H/'source-preflight.json',dict(size=list(SZ),world_units='exactly meters as approved; sensor coordinates 2x',assets='Gate: 222 verified B2 production frames in vfx-final with 512 spp/16 temporal strata/320 solar samples and native Phase 2 F1205',entries=entries,coordinate_audit=cproof))
 print('CPU source preflight passed; no rendering device touched',flush=True)
 return entries
def raster_constant_preflight():
 # Only dummy numbers and approved camera records. Never open an image,
 # resolve a production manifest, or create any graphics context here.
 def descriptor(size,centre,radius,role):
  return dict(path=str(H/('coordinate-only-'+role)),dimensions=size,moon_xy_top=centre,reference_radius_px=radius,sha256='not-an-image')
 roles=dict(B2Head=descriptor([W,Hpx],[1698.,388.381384835],298.,'head'),
            B2Wide=descriptor([W,W],[1698.,1132.381384835],298.,'overscan'),
            emulsion1205=descriptor([W,Hpx],[1282.94,541.44],368.,'film-cell'))
 records=[]
 for mode,branch,frames in (('early',B,range(1108,1147)),('refined',REF,range(1147,1205))):
  g=wet({'input_roles':roles},mode)
  for f in frames:
   rec=load(branch/'frames/meta'/f'F{f:04}.json')
   cam=rec['camera'];native=g['view'](f)
   assert all(np.array_equal(np.asarray(native[k]),np.asarray(val)) for k,val in cam.items() if k!='portField')
   assert np.allclose(np.array(native['portField'][:3]),2.*np.array(cam['portField'][:3]),atol=.901,rtol=0.)
   if f in (1108,1146,1147,1175,1185,1192,1196,1200,1202,1203,1204):
    records.append(dict(frame=f,mode=mode,pixel_register_2560=native['portField'],dof_radius_and_focus_m=native.get('thinLens')))
 assert np.allclose(records[-1]['pixel_register_2560'],[1282.94,530.56,368.,1204.],rtol=0.,atol=1.e-7)
 return dict(physical_camera_values_verified_frames=97,pixel_sampling='GL pixel centers; producer frame calibration changes last nominal radius by at most 0.90 pixel; expected frame1204 sampling approaches the native frame1205 texel grid',sampled=records)
def gate():
 lock=load(H/'input-lock.json')
 for k in ('step1_gate','film_anchor'):assert sha(Path(lock[k]['path']))==lock[k]['sha256']
 checked_images(lock['input_roles'])
 return lock
def verify(lock):
 d=H/'frames'; ids=sorted(int(p.stem[1:]) for p in d.glob('F*.png'))
 assert ids==list(range(1108,1205))
 proof={}
 g=R0=load(REF/'READY.json')
 for f in ids:
  fn=f'F{f:04}';m=load(d/'meta'/f'{fn}.json')
  assert m['dims']==[W,Hpx] and m['spp']==256 and m['nonfinite']==0 and m['frame']==f and 'RTX 5080' in m['gpu']
  assert m['source_mode']==('early' if f<1147 else 'refined')
  assert m['b2_head']==lock['input_roles']['B2Head']['sha256'] and m['b2_wide']==lock['input_roles']['B2Wide']['sha256']
  assert m['first_negative_sha256']==lock['input_roles']['emulsion1205']['sha256']
  q=(REF if f>=1147 else B)/'frames/meta'/f'{fn}.json'
  original=load(q)
  assert all(m['camera'][k]==v for k,v in original['camera'].items() if k!='portField')
  assert m['geometry_sha256']==original['geometry_sha256'] and m['lensXYR']==original['lensXYR']
  p=d/f'{fn}.png'; assert sha(p)==m['sha256']
  raw=rgb(p,SZ)
  proof[str(f)]=dict(sha256=m['sha256'],rgb24_sha256=hashlib.sha256(raw.tobytes()).hexdigest(),source_mode=m['source_mode'])
 mp=lock['input_roles']['emulsion1205'];jp=Path(mp['path'])
 a=rgb(d/'F1204.png',SZ); b=rgb(jp,SZ)
 pa=glow_measure(a,mp['moon_xy_top'],mp['reference_radius_px'])
 pb=glow_measure(b,mp['moon_xy_top'],mp['reference_radius_px'])
 delta=np.abs(a.astype('f4')-b.astype('f4'))
 ma=float(delta.mean());p99=float(np.percentile(delta,99))
 centre=float(np.linalg.norm(np.subtract(pa['center_px_top'],pb['center_px_top'])))
 radius=abs(pa['radius_px']-pb['radius_px'])
 avg=[float(a.mean()),float(b.mean())]
 seal=dict(phase=2,path=str(d),count=97,frame_ids=[1108,1204],dimensions=[W,Hpx],spp=256,frames=proof,
    input_lock_sha256=sha(H/'input-lock.json'),step1_ready_sha256=lock['step1_gate']['sha256'],native_film_anchor_sha256=lock['film_anchor']['sha256'],
    seam=dict(name='F1204 -> F1205',mean_abs_rgb_delta=ma,p99_abs_rgb_delta=p99,centroid_delta_px=centre,radius_delta_px=radius,
              average_code_values=avg,first=pa,second=pb))
 write(H/'seam-F1204-F1205.json',seal['seam'])
 print('Phase2 seam verification:',json.dumps(seal['seam']),flush=True)
 assert ma<2.10 and centre<.5 and radius<.5 and abs(avg[0]-avg[1])<.6,(ma,centre,radius,avg)
 assert not (H/'READY.json').exists()
 write(H/'READY.json',seal)
 print('Lens Step 2 verified, 97 full-sample 2560 frames READY',flush=True)
def main():
 a=argparse.ArgumentParser()
 a.add_argument('action',choices=('preflight','register','render','verify'))
 a.add_argument('--x',type=float);a.add_argument('--y',type=float);a.add_argument('--radius',type=float)
 a.add_argument('--step1-sha');a.add_argument('--film-anchor-sha')
 args=a.parse_args()
 if args.action=='preflight':return source_preflight()
 if args.action=='register':
  assert all(v is not None for v in (args.x,args.y,args.radius,args.step1_sha,args.film_anchor_sha))
  source_preflight(False);return register(args.x,args.y,args.radius,args.step1_sha,args.film_anchor_sha)
 assert not stopped() and not (H/'READY.json').exists()
 lk=gate();source_preflight(False)
 if args.action=='render':
  d=H/'frames';print('GPU start only after SHA-validated Step1 and formal Step2/F1205',flush=True)
  for k,fs in [('early',range(1108,1147)),('refined',range(1147,1205))]:
   if stopped():return
   now=time.perf_counter()
   g=wet(lk,k)
   g['render'](d,list(fs),256)
   print(k,len(fs),'wall',round(time.perf_counter()-now,3),flush=True)
 if not stopped():verify(lk)
if __name__=='__main__':main()
