"""D10 cover plate. Launch from keyart via python -B ../../gpu.py python -B cover.py."""
from pose import *
from pattern import pattern
from render import digest
import argparse,time,json
import stella
from bvh import perframe
import package
gl=cine.gl
def versions():
    here=[ROOT/f for f in ['pose.py','cover.py','key.glsl','resolve.glsl','package.py']]
    shared=[ROOT.parent/x for x in ('studio.glsl','pattern.py','match.py','move.py')]
    source=[SRC/x for x in ('stella.py','cine10.py','trace10.glsl','bvh.py','D10-rig/mesh.npy','D10-rig/rig.json','D10-acceleration/bounds.npy','D10-acceleration/trees.npy','D10-acceleration/points.npy')]
    return {p.name:digest(p) for p in [*here,*shared,*source]}
def categories(names):
    values=[]
    for path in names:
        g=path.split('/')[0]
        t={'Olympus':1,'Science':5,'Wing':6,'Gear':8,'Fin':9}.get(g,0)
        if g=='Olympus':
            if any(s in path for s in ('compressor','combustion','turbine','carrier')):t=2
            if 'fastener_ring' in path:t=3
        if g=='Body' and '/frame' in path:t=4
        if g=='Wing' and any(s in path for s in ('spar','lattice','cap','jack')):t=7
        values.append(t)
    return np.asarray(values,'i4')
def draw(name,size,spp,rim,exposure):
    t=time.perf_counter()
    rig=cine.Animated10(SRC/'D10-rig')
    assert len(rig.parts)==805 and len(rig.mesh)==1126392
    lens=Pose(rig,name)
    assert lens.near>10 and lens.far<320
    mats=lens.tr
    c=gl.create_standalone_context(require=430)
    print(name,c.info['GL_RENDERER'],size,spp,flush=True)
    info=dict(device=c.info['GL_RENDERER'],size=size,samples=spp,exposure=exposure,
              aperture_m=.005,rim=rim,lens=lens.meta,trace=True,parts=len(rig.parts),triangles=len(rig.mesh))
    fsource=stella.G.replace('positionId=vec4(','gl_FragDepth=(1./gl_FragCoord.w-.035)/(328.-.035);positionId=vec4(')
    assert fsource!=stella.G
    mesh=c.program(vertex_shader=stella.VRT,fragment_shader=fsource)
    vbo=c.buffer(rig.vertex)
    vao=c.vertex_array(mesh,[(vbo,'3f 3f 3f 4f 1f','P','N','color','attr','obj')])
    base=SRC/'D10-acceleration'
    bounds=np.load(base/'bounds.npy');tlas=perframe(bounds,mats)
    storage=[stella.alloc(c,i,item) for i,item in enumerate([
        mats.transpose(0,2,1),np.load(base/'trees.npy',mmap_mode='r'),np.load(base/'points.npy',mmap_mode='r'),
        tlas,bounds
    ],1)]
    # stella.alloc is specialised to floats in some project revisions.
    groups=categories(rig.names)
    storage.append(c.buffer(groups))
    storage[-1].bind_to_storage_buffer(6)
    assert storage[-1].read()==groups.tobytes()
    g=[c.texture(size,4,dtype=d) for d in ('f4','f2','f2','f2')]
    depth=c.depth_renderbuffer(size)
    gs=c.framebuffer(g,depth)
    hdr=c.texture(size,4,dtype='f4')
    hdr.repeat_x=hdr.repeat_y=False
    film=c.framebuffer([hdr])
    base=(SRC/'trace10.glsl').read_text(encoding='utf-8-sig').split('void main()')[0]
    lighting=(ROOT.parent/'studio.glsl').read_text(encoding='utf8').replace('void main()','void lit()')
    program=c.program(vertex_shader=cine.QUAD,fragment_shader=base+lighting+'\n'+(ROOT/'key.glsl').read_text())
    for i,key in enumerate(('positionId','refNormal','paintMat','features')):
        program[key]=i
    if 'count' in program:program['count']=len(tlas)
    trace=c.vertex_array(program,[])
    enc=c.program(vertex_shader=cine.QUAD,fragment_shader=(ROOT/'resolve.glsl').read_text())
    enc['filmBuffer']=4;enc['exposure']=exposure
    resolve=c.vertex_array(enc,[])
    plate=c.texture(size,4,dtype='u2')
    out=c.framebuffer([plate])
    stopfiles=[ROOT/'STOP',ROOT.parent/'STOP',ROOT.parents[1]/'STOP']
    film.use();film.clear(0,0,0,0)
    for j,(_,dx,dy,px,py) in enumerate(pattern(spp)):
        if j%8==0 and any(p.exists() for p in stopfiles):sys.exit(37)
        vp,eye,M,focal=lens.camera(size,(dx,dy),(px,py))
        gs.use();gs.clear(0,0,0,0,depth=1)
        c.enable_only(gl.DEPTH_TEST)
        cine.matrix(mesh,'VP',vp)
        vao.render()
        film.use()
        for k,tex in enumerate(g):tex.use(k)
        for key,val in dict(eye=tuple(eye),seed=j,samples=spp,transport=1,clock_=-1.,viewport=size,
                             sun=tuple(cine.unit(V(-.31,.33,.84))),focal=focal,
                             X=tuple(M[0]),Y=tuple(M[1]),Z=tuple(M[2]),rimIntensity=rim).items():
            if key in program:program[key]=val
        c.enable_only(gl.BLEND);c.blend_func=gl.ONE,gl.ONE
        trace.render(vertices=3)
        if j%64==63:print('integrated',j+1,round(time.perf_counter()-t,2),flush=True)
    c.enable_only(0)
    out.use();hdr.use(4)
    resolve.render(vertices=3)
    data=out.read(components=4,alignment=1,dtype='u2')
    c.release()
    sensor=np.frombuffer(data,dtype=np.uint16).reshape(size[1],size[0],4)[::-1]
    info['render_s']=round(time.perf_counter()-t,3)
    assert sensor[:,:,3].max()==spp and sensor[:,:,3].min()==0
    return sensor,info
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--angle',choices=list(ANGLES),default='G')
    ap.add_argument('--job',default='trial')
    ap.add_argument('--width',type=int,default=1920)
    ap.add_argument('--samples',type=int,default=48)
    ap.add_argument('--rim',type=float,default=1.72)
    ap.add_argument('--exposure',type=float,default=1.)
    cfg=ap.parse_args()
    d=(ROOT/cfg.job).resolve()
    assert d.parent==ROOT and cfg.width%16==0 and 1<=cfg.samples<=510
    if cfg.job=='final':assert cfg.samples==510 and cfg.width==SHAPE[0]
    if (d/'receipt.json').exists():raise RuntimeError('Already delivered. Use another job folder.')
    d.mkdir(exist_ok=True)
    sensor,info=draw(cfg.angle,(cfg.width,cfg.width*9//16),cfg.samples,cfg.rim,cfg.exposure)
    info['source_sha256']=versions()
    print('GPU readback',info['render_s'],flush=True)
    package.save(d,sensor,info)
    print(d,flush=True)
