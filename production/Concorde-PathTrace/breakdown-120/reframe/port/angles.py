"""Fresh CloudA / F1000-axis stills. Run through ../gpu.py, no source images."""
import sys,importlib.util, argparse, time
from PIL import Image,ImageDraw,ImageFont
from stations import *
def flight():
 # Read the original camera/atmosphere library only. Skip its process-wide BLAS policy.
 s=V04/'flight/flight04.py'
 sys.path.insert(0,str(s.parent))
 spec=importlib.util.spec_from_file_location('flight04',s)
 f=importlib.util.module_from_spec(spec)
 sys.modules['flight04']=f
 exec(compile(s.read_text('utf8').replace("os.environ['OPENBLAS_NUM_THREADS']='1'",''),str(s),'exec'),f.__dict__)
 import render_phase1 as rp
 return rp
def capture(hw,dev,camera,spp,stops,tick=SOURCE):
 # Own camera dispatch. At macro distances every ray can hit the skin.
 w,h=dev.w,dev.h; ctx=dev.ctx
 start=time.monotonic()
 hw.uniform(dev.cs,spp=spp,bounces=6,frameSeed=tick,**camera)
 for j in range(spp):
  hw.uniform(dev.cs,j=j,jitter=(hw.vdc(j+1,2)-.5,hw.vdc(j+1,3)-.5))
  dev.cs.run((w+7)//8,(h+7)//8,1)
  ctx.memory_barrier()
  if j%8==7:ctx.finish()
 ctx.finish()
 raw=lambda q:np.frombuffer(q.read(),np.float32).reshape(h,w,4)
 k=raw(dev.hdr);count=raw(dev.proof);dirt=raw(dev.dem)
 assert all(np.all(np.isfinite(a)) for a in [k,count,dirt])
 hits=count.sum((0,1),dtype=np.float64); miss=dirt.sum((0,1),dtype=np.float64)
 assert 0<hits[0]<=spp*w*h and 0<=miss[0]<=spp*w*h-hits[0]
 assert miss[3]==0
 # Develop a fresh exposure in scene linear. No image-space reframing.
 dev.hdr.build_mipmaps();dev.hdr.use(0)
 dev.fbo.use();hw.uniform(dev.dev,**camera,tick=tick,stockGain=2.**stops)
 dev.quad.render(vertices=3);ctx.finish()
 im=Image.frombytes('RGB',(w,h),dev.fbo.read(components=3,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
 luma=np.asarray(im.convert('L'))
 air=count[::-1,:,0]
 pct=lambda x:np.percentile(x,[2,10,50,90,98]).round(1).tolist() if len(x) else []
 mask=air>.5*spp
 x,y=np.where(np.any(mask,axis=0))[0],np.where(np.any(mask,axis=1))[0]
 meta=dict(spp=spp,secondary=6,resolution=im.size,triangles=486632,
  paths=spp*w*h,hits=hits,dirt=miss,camera=camera,
  raw_hashes=dev.hashes,aircraft_luma=pct(luma[air>=.9*spp]),bg_luma=pct(luma[air<=.05*spp]),
  aircraft_extent_px=[x[0],y[0],x[-1],y[-1]],gain_stops=stops,
  elapsed=round(time.monotonic()-start,3))
 return im,meta
def run(out,views,dims,spp,ev,lens=None):
 out.mkdir(exist_ok=True)
 dst=out/'shaders';dst.mkdir(exist_ok=True)
 rp=flight();hw=rp.hw
 rp.PREVIEW=dims
 ref=load(FR/f'F{SOURCE:04}.json')
 code=rp.earth04();stock=rp.develop04()
 assert hw.sha(code.encode())==ref['shader_sha256'] and hw.sha(stock.encode())==ref['develop_sha256']
 grade=stock.replace('uniform float exposure,secs;','uniform float exposure,secs,stockGain;').replace(' vec2 q=(U',' z*=stockGain;\n vec2 q=(U')
 assert 'z*=stockGain;' in grade
 if lens:code,grade=lens(code,grade)
 read=hw.read
 hw.program=lambda:code
 hw.read=lambda p:grade if p.name=='develop.glsl' else read(p)
 with hw.Device(*dims,dst,time.monotonic()+500) as dev:
  assert dev.hashes['geometry_sha256']==ref['geometry_sha256']
  bg=rp.Atmosphere(dev,dst)
  for label,v in views.items():
   c=v['camera'];rp.pose=lambda f:c
   bg.integrate(SOURCE)
   im,m=capture(hw,dev,c,spp,ev)
   p=out/f'{label}.png';im.save(p,compress_level=2)
   m.update(png_sha256=dig(p),source_frame=SOURCE,reference_develop_sha256=ref['develop_sha256'],depth_m=v['depth_m'])
   save(p.with_suffix('.json'),m)
   print(label, m['elapsed'], m['aircraft_luma'], m['bg_luma'], m['aircraft_extent_px'],flush=True)
def sheet(out,views):
 w=984; h=412
 s=Image.new('RGB',(2*w+24,((len(views)+1)//2)*(h+32)+4),(15,19,24));d=ImageDraw.Draw(s)
 font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',18)
 for i,(label,v) in enumerate(views.items()):
  px=8+(i%2)*(w+8);py=8+(i//2)*(h+32)
  im=Image.open(out/f'{label}.png').resize((w,h),Image.Resampling.LANCZOS)
  s.paste(im,(px,py));d.text((px+4,py+h+4),f"{label.replace('_',' / ')}   {v['depth_m']:.2f} m   V04 F1000",fill=(230,226,217),font=font)
 s.save(out/'choices.jpg',quality=95,subsampling=0)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('--out',default='scout')
 p.add_argument('--spp',type=int,default=96)
 p.add_argument('--ev',type=float,default=1.8)
 p.add_argument('--width',type=int,default=1920)
 a=p.parse_args()
 assert a.width in [1280,1920,2560,3840]
 out=HOME/a.out;assert out.resolve().is_relative_to(HOME)
 o=positions()['options']
 run(out,o,(a.width,a.width*67//160),a.spp,a.ev)
 sheet(out,o)
