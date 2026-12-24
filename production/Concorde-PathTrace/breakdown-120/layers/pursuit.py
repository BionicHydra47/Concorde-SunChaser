"""Recompute the entire VNext04 775–970 camera field. No prior RGB frames."""
from pipeline import *
def atlas16(ctx,level,unit):
    """Upload survey RGB+height without the earlier 8-bit height quantization."""
    import struct
    file=hw.asset.A/'world/adrar.bin'
    with file.open('rb') as fp:
        fp.seek(16+24*level)
        w,h,x0,y0,pitch,offset=struct.unpack('<iifffi',fp.read(24))
    b=np.memmap(file,dtype='u1',mode='r',offset=304+6*offset,shape=(h,w,6))
    tex=ctx.texture((w,h),4,dtype='f2')
    for row in range(0,h,128):
        v=b[row:row+128]
        a=np.empty((len(v),w,4),np.float16)
        a[:,:,:3]=v[:,:,2:5].astype('f')/255.
        a[:,:,3]=np.clip((v[:,:,1].astype('f')*32.+v[:,:,0].astype('f')*.125-225.)/637.5,0.,1.)
        tex.write(a,viewport=(0,row,w,len(v)))
    tex.repeat_x=tex.repeat_y=False;tex.build_mipmaps();tex.anisotropy=8
    tex.use(unit)
    return tex
@functools.lru_cache(None)
def meta(i):
    m=json.loads(read(SRC/f'frames/F{i:04d}.json'))
    assert m['frame']==i and m['geometry_sha256']==hw.PLANE_GEO and m['native']
    return m
def clock(f):
    return 775.+f+18.*ss(0.,67.,f)
def pose(f):
    t=max(775.,clock(f));i=int(math.floor(t))
    a=meta(i)['camera'];b=meta(i+1)['camera']
    keys=('fw','right','up','cam','scale','worldX','worldY','worldZ','sunWorld','sun','worldPlane','umbraCenter','exposure','secs','throttle')
    v={k:np.asarray(a[k])*(1.-(t-i))+np.asarray(b[k])*(t-i) for k in keys}
    if f<49.:
        u=1.-ss(-17.,49.,f)
        ang=-.21*u
        v['right'],v['up']=v['right']*math.cos(ang)+v['up']*math.sin(ang),v['up']*math.cos(ang)-v['right']*math.sin(ang)
        ang=.41*u
        v['fw'],v['up']=v['fw']*math.cos(ang)+v['up']*math.sin(ang),v['up']*math.cos(ang)-v['fw']*math.sin(ang)
        v['scale']*=1.+.47*u
    # Orthogonalize interpolated camera and world bases.
    unit=lambda p:p/np.linalg.norm(p)
    v['fw']=unit(v['fw'])
    v['right']=unit(v['right']-v['fw']*np.dot(v['fw'],v['right']))
    v['up']=unit(np.cross(v['right'],v['fw']))
    v['sun']=unit(v['sun'])
    assert np.dot(v['up'],a['up'])>.82
    return v
def signed(v):
    w=v['sunWorld']
    g=v['worldPlane']-17.*w[:2]/w[2]
    return float((np.linalg.norm((g-v['umbraCenter'])/np.array([154.,125.]))-1.)*125.)
def source():
    scene=read(SRC/'shaders/pursuit.comp')
    assert htext(scene)==meta(775)['shader_sha256']
    # The later optical-port atmosphere isn't in use on 775–970 (depth below .442 km).
    assert all(meta(i)['signed_center_km']>-.442 for i in range(775,972))
    scene=rem(scene,'float hazeIn=exposureAir();','float hazeIn=0.;')
    scene=rem(scene,'uniform sampler2D env,back;','')
    # Increase volumetric integration density in situ. Do not add new sources.
    scene=rem(scene,'MAX_VOLUME_STEPS=62','MAX_VOLUME_STEPS=92')
    scene=rem(scene,'int((s1-s0)/.106)','int((s1-s0)/.074)')
    # Slightly stronger upper-sky fill reaches the aircraft through secondary rays only.
    scene=rem(scene,'return L+mix(vec3(.016,.024,.039),vec3(.044,.062,.082),ss(-.19,.32,z))+gap*rim;',
        '''vec3 fill=mix(vec3(.016,.024,.039),vec3(.044,.062,.082),ss(-.19,.32,z));
    float blueHour=1.-ss(.0,2.6,eye);
    vec3 horizonDir=normalize(vec3(.2,.9,.43));
    float strip=pow(max(0.,dot(worldD,horizonDir)),18.);
    return L+fill+gap*rim+blueHour*(vec3(.028,.037,.049)*ss(-.13,.57,z)+strip*vec3(.084,.118,.18));''')
    sc=scene[:scene.index('vec3 dryHeat(')]
    sc=rem(sc,'bool haveDEM;','''bool haveDEM;
uniform float clockFrame,shadowK;
vec2 pHit;float hHit,widthHit,trans;vec3 srHit,nHit,colBefore;''')
    sc=rem(sc,'float z=distUmbra(q,h)/foot;', 'float z=mix(26.,distUmbra(q,h)/foot,shadowK);')
    sc=rem(sc,'sunFlux(distUmbra(p,h))','sunFlux(mix(26.,distUmbra(p,h),shadowK))')
    sc=rem(sc,'vec4 cloud=cloudDensity(c,d,alt,t);','''pHit=p; hHit=h; widthHit=width; srHit=sr; nHit=normal; colBefore=col;
   vec4 cloud=cloudDensity(c,d,alt,t); trans=cloud.a;''')
    sc+=read(PREV/'relief.glsl')
    sc=rem(sc,'float F=footprint;', 'float F=footprint*1.22;')
    sc=rem(sc,'float contourW=clamp(dH,.000145,.004);','float contourW=clamp(dH,.000117,.004);')
    sc=rem(sc,'vec3(.41,.43,.43)','vec3(.44,.47,.48)')
    sc=rem(sc,'.20*hair+.072*fine+.38*ticks+.38*circle','.16*hair+.054*fine+.39*ticks+.39*circle')
    sc=rem(sc,'float cells=max(repeater(p.x,2.,.080),repeater(p.y,2.,.080));','''float cells=max(repeater(p.x,2.,.063),repeater(p.y,2.,.063));
        cells+=.44*max(repeater(p.x,.5,.028),repeater(p.y,.5,.028));''')
    sc=rem(sc,'vec3(.045,.080,.122)','vec3(.039,.071,.111)')
    sc=rem(sc,'float lod=max(3.2,log2(F/.01)+1.9);','float lod=max(3.05,log2(F/.01)+1.8);')
    sc=rem(sc,'float tick=rule((fract(pHit.x*2.)-.5)*.5,widthHit*1.3)*rule(dist,widthHit*13.);',
        '''float tick=rule((fract(pHit.x*2.)-.5)*.5,widthHit*1.6)*rule(dist,widthHit*15.);
    tick+=.6*rule((fract(pHit.x*8.)-.5)*.125,widthHit*1.1)*rule(dist,widthHit*7.);''')
    sc=rem(sc,'show*rule(dist,widthHit*1.65)','show*rule(dist,widthHit*2.05)')
    # Maintain a physical ray footprint for the moving ground.
    return sc,scene,read(D/'combine.glsl')
class Layers:
    def __init__(self,w,h,technical):
        self.w=w; self.h=h;self.technical=technical
        self.ctx=ctx=gl.create_standalone_context(require=430)
        code,scene,post=source()
        self.info=dict(device=ctx.info['GL_RENDERER'],dimension=[w,h],geometry=hw.PLANE_GEO,triangles=486632,
              shader=htext(scene),instrument=htext(code),composite=htext(post),technical=technical)
        self.cs=ctx.compute_shader(code)
        self.scene=ctx.compute_shader(scene)
        self.pg=ctx.program(vertex_shader=hw.QUAD,fragment_shader=post)
        self.quad=ctx.vertex_array(self.pg,[])
        self.buffers=[ctx.buffer(v) for v in (*hw.rig(1)[1],hw.pathnets(1024))]
        for i,buf in enumerate(self.buffers):buf.bind_to_storage_buffer(i)
        self.terrain=[atlas16(ctx,i,k) for i,k in [(0,1),(1,2),(7,3)]]
        self.air,self.shade,lo,inv,slope,top=hw.asset.atmosphere(ctx,1)
        self.air.repeat_x=self.air.repeat_y=self.air.repeat_z=False
        self.shade.repeat_x=self.shade.repeat_y=False
        self.air.use(4);self.shade.use(5)
        for cs in (self.cs,self.scene):
            U(cs,nearTerrain=1,midTerrain=2,farTerrain=3,air=4,shadowAtlas=5,
              airLo=lo,invTex=inv,slope=slope,topH=top,dim=(w,h))
        self.plates=[ctx.texture((w,h),4,dtype='f4') for i in range(5)]
        for i,t in enumerate(self.plates):
            t.repeat_x=t.repeat_y=False
            if i<3:t.use(i+6)
        self.fb=ctx.framebuffer([ctx.texture((w,h),4,dtype='f1')])
        U(self.pg,mapBase=6,maskPlate=7,beauty=8,dim=(w,h))
        ctx.disable(gl.BLEND|gl.DEPTH_TEST)
        print('Layers ready',self.info['device'],w,h,flush=True)
    def integrate(self,f,cs,n,index,shutter):
        for i in range(3 if index==2 else 2):
            self.plates[index+i].bind_to_image(i,read=True,write=True)
        U(cs,spp=n,bounces=6,clockFrame=float(f),shadowK=ss(51.,83.,f),frameSeed=f)
        for j in range(n):
            at=pose(f+((j+.5)/n-.5)*shutter)
            U(cs,**at,j=j,jitter=(hw.vdc(j+1,2)-.5,hw.vdc(j+1,3)-.5))
            cs.run((self.w+7)//8,(self.h+7)//8,1)
            self.ctx.memory_barrier()
            if j%32==31:self.ctx.finish()
        self.ctx.finish()
    def render(self,f,n):
        shutter=.050+.042*ss(46,80,f)+.096*ss(101,129,f)
        if f<125:self.integrate(f,self.cs,self.technical,0,shutter)
        if f>=80:
            self.integrate(f,self.scene,n,2,shutter)
            self.plates[2].build_mipmaps();self.plates[2].use(8)
        v=pose(f);xy,z=route.project(v,route.FUSE,self.w,self.h)
        c=xy[:2].mean(0);span=np.linalg.norm(xy[0]-xy[1])
        self.fb.use()
        U(self.pg,center=(c[0],self.h-c[1]),f=float(f),tick=f,span=span,exposure=v['exposure'])
        self.quad.render(vertices=3)
        im=frame(self.ctx,self.fb,self.w,self.h)
        proof={}
        if f in [0,37,68,80,99,115,124,125,135,138,139,153,177]:
            if f<125:
                check4(self.plates[0]);x=check4(self.plates[1])
                proof['mask_area']=round(float(x[3]),2)
                if f>60:assert x[3]>1000.
            if f>=80:
                check4(self.plates[2]);ct=check4(self.plates[3]);ht=check4(self.plates[4])
                assert 0.<ct[0]<self.w*self.h*n
                assert ht[0]>0. and ht[1]>0.
                if f>139:assert ht[3]==0.
                proof.update(primary_hits=int(ct[0]),terrain_primary=int(ht[0]),secondary_hits=int(ct[1]),lit_hull_hits=int(ht[3]))
        return im,dict(frame=f,reference_shoot_time=clock(f),signed_center_km=signed(v),view=vals(v),instrumented=f<125,
               traced=f>=80,exposure_degrees=360.*shutter,spp=n,max_bounces=6,**self.info,**proof)
