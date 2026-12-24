"""Bank across the triangular wing. Run with python -B ../gpu.py python -B render4k.py ..."""
from camera import *
import argparse,time
W,H=3840,1608
import render as hw
if Path(hw.__file__).resolve()!=ROOT/'vnext/pursuit/render.py':raise RuntimeError('Dependency resolution error')
gl=hw.gl
def code():
    old=(SRC/'shaders/pursuit.comp').read_text(encoding='utf-8-sig')
    assert hashlib.sha256(old.encode()).hexdigest()==data(775)['shader_sha256']
    s=old
    def between(a,b,sub):
        nonlocal s
        assert s.count(a)==s.count(b)==1,(a,b,s.count(a),s.count(b))
        i=s.index(a); j=s.index(b,i);s=s[:i]+sub+'\n'+s[j:]
    def change(a,b):
        nonlocal s
        assert s.count(a)==1,(a,s.count(a))
        s=s.replace(a,b)
    between('vec3 evening(', 'vec4 cloudDensity(', (D/'limb.glsl').read_text('utf8'))
    change('float screenEnergy(){return 1.-ss(.28,.612,eyeDepth());}', 'float screenEnergy(){return 1.-.977*ss(-.61,.29,eyeDepth());}')
    change('float exposureAir(){return ss(.442,.932,eyeDepth());}', 'float exposureAir(){return .095+.91*ss(-2.44,.024,eyeDepth());}')
    change('return mix(bg,col,ss(.082,.150,down));','''col=mix(bg,col,ss(.074,.172,down));
    return primary ? iceVeil(col,d,c,alt) : col;''')
    between(' // Fresh HDR angular fields,', 'void main(){', '')
    between('   if(hazeIn>0.){','   if(haveDEM) {','''   if(depth>0) {
      float pdf=rimPdf(d);
      val+=hazeIn*rimRadiance(d,pdf)*prevPdf/max(1.e-20,prevPdf+pdf);
   }''')
    change('vec3(.092,.029,.010)*v','vec3(.91,.225,.045)*v')
    change('const vec3 rimE=vec3(.056,.068,.092);','const vec3 rimE=vec3(.228,.272,.342);')
    change('vec3 key=vec3(.99,.945,.819)*daylight0;','vec3 key=vec3(1.23,1.062,.856)*daylight0;')
    change('const vec3 rimD=vec3(.600,.770,.165);','const vec3 rimD=vec3(-.728,.571,.374);')
    change('const float rimK=22.;','const float rimK=35.;')


    return s
def grade():return (D/'grade.glsl').read_text('utf8')
class Stage:
    def __init__(self,w,h):
        self.w=w;self.h=h
        self.ctx=ctx=gl.create_standalone_context(require=430)
        self.gpu=ctx.info['GL_RENDERER']
        print('GPU',self.gpu,flush=True)
        self.cs=ctx.compute_shader(code())
        self.pg=ctx.program(vertex_shader=hw.QUAD,fragment_shader=grade())
        self.quad=ctx.vertex_array(self.pg,[])
        self.bufs=[ctx.buffer(s) for s in (*hw.rig(1)[1],hw.pathnets(1024))]
        for i,b in enumerate(self.bufs):b.bind_to_storage_buffer(i)
        self.plates=[ctx.texture((w,h),4,dtype='f4') for k in range(3)]
        for i,t in enumerate(self.plates):
            t.repeat_x=t.repeat_y=False
            t.bind_to_image(i,read=True,write=True)
        self.terrain=[hw.load_atlas(ctx,i,k) for i,k in [(0,1),(1,2),(7,3)]]
        self.air,self.shade,lo,inv,slope,ht=hw.asset.atmosphere(ctx,1)
        self.air.repeat_x=self.air.repeat_y=self.air.repeat_z=False
        self.shade.repeat_x=self.shade.repeat_y=False
        self.air.use(4);self.shade.use(5)
        self.plates[0].use(0)
        hw.uniform(self.cs,nearTerrain=1,midTerrain=2,farTerrain=3,air=4,shadowAtlas=5,
                airLo=lo,invTex=inv,slope=slope,topH=ht,dim=(w,h))
        self.framebuffer=ctx.framebuffer([ctx.texture((w,h),4,dtype='f1')])
        hw.uniform(self.pg,total=0)
        ctx.disable(gl.DEPTH_TEST|gl.BLEND)
        print('Ready',flush=True)
    def draw(self,f,spp,bounces):
        ctx=self.ctx; w=self.w;h=self.h
        start=time.monotonic()
        hw.uniform(self.cs,spp=spp,bounces=bounces,frameSeed=f)
        shutter=132.-26.*ss(23.,58.,f)+18.*ss(215.,254.,f)-60.*ss(103.,142.,f)*(1.-ss(191.,221.,f))
        for j in range(spp):
            dt=((j+.5)/spp-.5)*(shutter/360.)
            p=pose(f+dt)
            hw.uniform(self.cs,**p,j=j,jitter=(hw.vdc(j+1,2)-.5,hw.vdc(j+1,3)-.5))
            self.cs.run((w+7)//8,(h+7)//8,1);ctx.memory_barrier()
            if j%8==7:ctx.finish()
        self.plates[0].build_mipmaps();self.plates[0].use(0)
        self.framebuffer.use()
        v=pose(f)
        ev=.95+.13*ss(-3.9,.12,-v['signed_km'])
        hw.uniform(self.pg,exposure=ev,secs=f/24.,tick=f)
        self.quad.render(vertices=3);ctx.finish()
        sample=Image.frombytes('RGB',(w,h),self.framebuffer.read(components=3,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        vals=np.asarray(sample.convert('L'))
        def pixels(k):
            return np.frombuffer(self.plates[k].read(),np.float32).reshape(h,w,4)[::-1,...]
        p=pixels(1)
        assert np.isfinite(p).all()
        on,off=p[:,:,0]>=.80*spp,p[:,:,0]<=.05*spp
        assert np.sum(on)>w*h*.01 and np.sum(off)>w*h*.02,(f,on.sum(),off.sum())
        stats=dict(frame=f,shutter_degrees=shutter,source_pose=source(f),signed_km=float(v['signed_km']),on=int(on.sum()),
                   off=int(off.sum()),aircraft_luma=np.percentile(vals[on],[5,50,95]).tolist(),
                   sky_luma=np.percentile(vals[off],[5,50,95]).tolist(),exposure=float(ev),
                   primary_hits=int(np.sum(p[:,:,0],dtype=np.float64)),
                   reflected_hits=int(np.sum(p[:,:,1],dtype=np.float64)),
                   bvh_hits_after2=int(np.sum(p[:,:,2],dtype=np.float64)),
                   nonfinite=0,camera={k:np.asarray(x).tolist() for k,x in v.items()})
        del p
        m=pixels(2)
        assert np.isfinite(m).all()
        stats['primary_terrain']=int(m[:,:,0].sum(dtype=np.float64))
        stats['primary_sunlit_sector']=int(m[:,:,3].sum(dtype=np.float64))
        del m
        assert np.isfinite(pixels(0)).all()
        stats['render_s']=round(time.monotonic()-start,3)
        return sample,stats
def contact(out,ids):
    w,h=562,235
    ncols=min(3,len(ids))
    im=Image.new('RGB',(ncols*w,(h+24)*math.ceil(len(ids)/ncols)),(10,15,20))
    draw=ImageDraw.Draw(im)
    for i,f in enumerate(ids):
        img=Image.open(out/f'{f:04d}.png')
        x,y=(i%ncols)*w,i//ncols*(h+24)
        im.paste(img.resize((w,h),Image.Resampling.LANCZOS),(x,y))
        draw.text((x+6,y+h+4),f'{f:03d}   {f/24:05.2f}s   {pose(f)["signed_km"]:+.3f} km',fill='#F5DEB3')
    im.save(D/(out.name+'.jpg' if out.name!='final4k' else 'contact4k.jpg'),quality=95)
def record(p,js):
    fh=p.with_suffix('.part')
    fh.write_text(json.dumps(js,indent=1,allow_nan=False),encoding='utf8');fh.replace(p)
def config(args,w,h):
    def sha(src):return hashlib.sha256(src.encode()).hexdigest()
    return dict(w=w,h=h,spp=args.spp,bounces=args.bounces,shader=sha(code()),develop=sha(grade()),
                original=data(775)['shader_sha256'],geometry=hw.PLANE_GEO,
                camera=digest(D/'camera.py'),driver=digest(Path(__file__)))
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--name',required=True)
    ap.add_argument('--width',type=int,default=800)
    ap.add_argument('--spp',type=int,default=16)
    ap.add_argument('--bounces',type=int,default=4)
    ap.add_argument('--keys',default='')
    ap.add_argument('--start',type=int,default=0)
    ap.add_argument('--end',type=int,default=N-1)
    ap.add_argument('--full',action='store_true')
    ap.add_argument('--sheet',action='store_true')
    args=ap.parse_args()
    ids=list(map(int,args.keys.split(','))) if args.keys else list(range(args.start,args.end+1)) if args.full else KEY
    assert min(ids)>=0 and max(ids)<N and len(set(ids))==len(ids)
    w=args.width; h=round(w*H/W)
    assert 512<=w<=3840 and 2<=args.spp<=1024 and 1<=args.bounces<=6
    out=(D/args.name).resolve()
    assert out.parent==D
    if args.name=='final4k':assert w==W and h==H and args.spp>=256 and args.bounces==6
    if args.sheet:return contact(out,ids)
    out.mkdir(exist_ok=True)
    settings=config(args,w,h)
    k=out/'config.json'
    if k.is_file():assert json.loads(k.read_text('utf8'))==settings,'Use a distinct output name for a new pass'
    else:record(k,settings)
    todo=[]
    for f in ids:
        p=out/f'{f:04d}.png';m=p.with_suffix('.json')
        if p.is_file() and m.is_file() and digest(p)==json.loads(m.read_text('utf8'))['sha256']:continue
        todo.append(f)
    print(len(todo),'frames queued',flush=True)
    if todo:
        stage=Stage(w,h)
        try:
            for f in todo:
                if (D/'STOP').exists() or (D.parent/'STOP').exists():raise SystemExit(37)
                png=out/f'{f:04d}.png'
                img,stats=stage.draw(f,args.spp,args.bounces)
                tmp=png.with_suffix('.image')
                img.save(tmp,'PNG',compress_level=2);tmp.replace(png)
                stats['sha256']=digest(png);stats['gpu']=stage.gpu
                record(png.with_suffix('.json'),stats)
                if not args.full or f%10==0 or f in (args.start,args.end):print(f,stats['render_s'],stats['aircraft_luma'],flush=True)
        finally:stage.ctx.release()
    if not args.full or len(ids)==N: contact(out,KEY if len(ids)==N else ids if len(ids)<=32 else ids[::max(1,len(ids)//20)])
if __name__=='__main__':main()



