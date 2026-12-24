"""Low-cost model proofs. Enter through reframe/gpu.py. All writes stay in this directory."""
from blocking import *
import time,argparse
PRIOR=ROOT.parents[1]/'blueprint'
sys.path.insert(0,str(PRIOR))
from render import View,gl,stella,perframe,pattern
TAKES=[0,7,11,15,30,45,60,75,82,95,107,119,133,148]
def ids_for(r):
    by_group={}
    for i in range(4):
        p='Science/station%d/'%i
        names=[(j,n[len(p):]) for j,n in enumerate(r.names) if n.startswith(p)]
        by_group[f's{i}']=[j for j,n in names if not n.startswith('roof')]
        by_group[f'w{i}']=[j for j,n in names if n.startswith('roof')]
        by_group[f'glass{i}']=[j for j,n in names if n=='roof1']
    by_group.update(barrel=[350],camera=[351],magazine=[352,353])
    assert r.names[350].endswith('photographic_barrel')
    assert by_group['glass1']==[345] and by_group['s3'][-1]==373
    return by_group
class Gate(View):
    def __init__(self,width):
        super().__init__(width)
        c=self.c
        self.mover=Track(self.scene)
        self.sets=ids_for(self.scene)
        self.cameras={key:Lens(key) for key in 'ABCWT'}
        base=(PROD/'trace10.glsl').read_text(encoding='utf-8-sig').split('void main()')[0]
        code=(PRIOR/'studio.glsl').read_text().replace('void main()','void lit()')
        edges=(PRIOR/'blue.glsl').read_text().split('// Material-space tooling')[0]
        fs=base+code+'\n'+edges+'\n'+(ROOT/'station.glsl').read_text()
        self.rt=c.program(vertex_shader=cine.QUAD,fragment_shader=fs)
        self.rt['inside']=5
        for j,key in enumerate(('positionId','refNormal','paintMat','features')):
            if key in self.rt:self.rt[key]=j
        self.raster=c.vertex_array(self.rt,[])
        self.visible=c.program(vertex_shader=stella.VRT,fragment_shader="""#version 430
flat in int oid;
layout(location=0) out float id;
void main(){gl_FragDepth=(1./gl_FragCoord.w-.035)/(328.-.035);id=float(oid+1);}
""")
        self.fullids=c.vertex_array(self.visible,[(self.buff,'3f 40x 1f','P','obj')])
    def move(self,mats):
        if self.rig0 is None or not np.array_equal(self.rig0,mats):
            self.tr.write(np.ascontiguousarray(mats.transpose(0,2,1),'f'))
            top=perframe(self.bounds,mats)
            self.top.write(top.tobytes())
            if 'count' in self.rt:self.rt['count']=len(top)
            self.rig0=mats
    def render_ids(self,lens):
        self.insbuf.use()
        self.insbuf.clear(0,0,0,0,depth=1.)
        self.c.enable_only(gl.DEPTH_TEST)
        cine.matrix(self.visible,'VP',lens.project(self.size)[0])
        self.fullids.render()
        return np.frombuffer(self.insids.read(),dtype='f2').reshape(self.size[::-1])[::-1].astype('i2')-1
    def prepass(self,f,j,n,vp):pass
    def draw_pose(self,f,key,n=12,q=None,exposure=0.):
        c=self.c;lens=self.cameras[key]
        self.move(self.mover.pose(key,command(f) if q is None else q))
        self.accum.use();self.accum.clear(0,0,0,0)
        for j,(dt,dx,dy,ox,oy) in enumerate(pattern(n)):
            t=float(f)+dt*exposure
            if exposure and q is None and (f<=75 or 238<=f<=300):
                self.move(self.mover.pose(key,command(t)))
            vp,eye,M,focal=lens.project(self.size,(dx,dy),(ox,oy))
            self.prepass(t,j,n,vp)
            if f<13:
                self.insbuf.use();self.insbuf.clear(0,0,0,0,depth=1.)
                c.enable_only(gl.DEPTH_TEST);cine.matrix(self.ins,'VP',vp)
                self.inner.render()
            self.gbuf.use();self.gbuf.clear(0,0,0,0,depth=1)
            c.enable_only(gl.DEPTH_TEST);cine.matrix(self.geom,'VP',vp)
            self.vao.render()
            self.accum.use()
            for i,tex in enumerate(self.g):tex.use(i)
            self.insids.use(5)
            for k,v in dict(eye=tuple(eye),seed=j,samples=n,transport=1,clock_=-1.,frameNo=t,viewport=self.size,
                       sun=tuple(cine.unit(cine.V(-.31,.33,.84))),focal=focal,X=tuple(M[0]),Y=tuple(M[1]),Z=tuple(M[2])).items():
                if k in self.rt:self.rt[k]=v
            c.enable_only(gl.BLEND);c.blend_func=gl.ONE,gl.ONE
            self.raster.render(vertices=3)
        c.enable_only(0)
        for pd,blit,fb,source in self.bleed:
            fb.use()
            if 'k' in pd:pd['k']=1./n
            for j,tex in enumerate(source):tex.use(j)
            blit.render(vertices=3)
        self.out.use();self.acc.use(6);self.halo.use(7)
        for k,v in dict(scale=1./n,res=self.size,frame=float(f)).items():
            if k in self.post:self.post[k]=v
        self.quad.render(vertices=3)
        return Image.frombytes('RGB',self.size,self.out.read(components=3,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
def compare(path,keys,frames,label,width=640):
    h=round(width*67/160)
    out=Image.new('RGB',((width+2)*len(keys),(h+24)*len(frames)),'#070c14')
    dr=ImageDraw.Draw(out)
    for j,k in enumerate(keys):
        for i,f in enumerate(frames):
            x=j*(width+2);y=i*(h+24)
            with Image.open(path/k/f'{f:04}.png') as im:
                out.paste(im.resize((width,h),Image.Resampling.LANCZOS),(x,y))
            note={'A':'V04 F0323  /  original release','B':'V04 F0323  /  staged release','C':'V04 F0222  /  staged release'}
            dr.text((x+6,y+h+5),f'{k}    F{f:03}     {note[k]}',fill='#d9dfe7')
    plate(path/(label+'.jpg'),out)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--folder',default='candidates')
    p.add_argument('--width',type=int,default=1600)
    p.add_argument('--spp',type=int,default=12)
    p.add_argument('--keys',default='ABC')
    p.add_argument('--frames',nargs='+',type=int,default=TAKES)
    a=p.parse_args()
    dest=(ROOT/a.folder).resolve()
    assert dest.parent==ROOT and a.width<3840
    dest.mkdir(exist_ok=False)
    scene=Gate(a.width)
    for k in a.keys:
        folder=dest/k;folder.mkdir()
        counts=[]
        for f in a.frames:
            im=scene.draw_pose(f,k,a.spp)
            im.save(folder/f'{f:04}.png',compress_level=2)
            ids=scene.render_ids(scene.cameras[k])
            hist=np.bincount(ids.ravel()+1,minlength=806)[1:]
            counts.append(dict(f=f,visible={name:int(hist[parts].sum()) for name,parts in scene.sets.items()}))
        print(k,counts[-1],flush=True)
        write(folder/'preview.json',dict(camera=scene.cameras[k].data,size=scene.size,counts=counts))
    if a.frames==TAKES:
        compare(dest,a.keys,[0,11,15,30,45,60,75],'mechanics')
        compare(dest,a.keys,[75,82,95,107,119,133,148],'light')
