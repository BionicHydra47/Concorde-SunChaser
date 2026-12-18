from gpu import *
from irradiance import irradiance
from itertools import product
from math import floor,ceil
flight=(Path(__file__).resolve().parents[5] / 'Concorde-PathTrace/flight')
def tracerCore():
    # Reuse only the project's triangle intersections and MC sampling primitives.
    src=(flight/'path.comp').read_text(encoding='utf-8-sig')
    src=src[src.index('struct Node'):src.index('vec3 sky(')]
    src=src.replace('uint stack[18]','uint stack[32]').replace('if(cur<65536u)','if(n.lo.w>=0.)')
    src=src.replace('stack[sp++]=cur*2u+1u-side;cur=cur*2u+side;', 'uint child=uint(n.hi.w);stack[sp++]=child+1u-side;cur=child+side;')
    src=src.replace('int start=(int(cur)-65536)*LEAF;', 'int start=-int(n.lo.w)-1;').replace('k<start+LEAF;', 'k<start+int(n.hi.w);')
    assert '65536' not in src and 'sp++]=child' in src
    return src
def sobol(i,dim):
    m=[1] if dim==2 else [1,3]
    degree=len(m)
    n=i.bit_length()
    for j in range(degree,n):
        x=m[j-degree]^(m[j-degree]<<degree)
        if degree>1:x^=m[j-1]
        m.append(x)
    v=0
    for b in range(n):
        if i>>b&1:v^=int(format(m[b],f'0{b+1}b')[::-1],2)
    return v
def vdc(x,b=2):
    a=0.;f=1.
    while x:
        x,r=divmod(x,b); f/=b; a+=f*r
    return a
def stat_tex(t,box):
    x,y,w,h=box
    return np.frombuffer(t.read(viewport=(x,y,w,h),components=4,dtype='f4'),np.float32).reshape(h,w,4)
def tic():return time.perf_counter()
class Renderer(GPU):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        ctx=self.ctx
        mesh=np.fromfile(tr.PLANE,'<f').reshape(-1,25)
        xyz=mesh[:,:18].reshape(-1,3,6)
        geomKey=sha(xyz[:,:,:3].copy())[:20]
        lookup=list((flight/'mesh-cache').glob(geomKey+'-*.tree'))
        assert len(lookup)==1 and lookup[0].with_suffix('.tris').stat().st_size==len(mesh)*36
        assert sha(lookup[0].with_suffix('.tris'))==sha(xyz[:,:,:3].copy())
        with lookup[0].open('rb') as fd:
            m,n,depth,big,leaves=map(int,np.fromfile(fd,'<i4',5))
            assert n==len(mesh) and depth<31 and m==leaves*2
            nodes=np.fromfile(fd,'f',m*8).reshape(m,2,4)
            idx=np.fromfile(fd,'int32',n)
        assert np.array_equal(np.sort(idx),np.arange(n))
        leaves=nodes[1:,0,3]<0
        assert np.isfinite(nodes[1:]).all() and np.sum(nodes[1:,1,3][leaves])==n
        geo=np.zeros((n,3,4),'f');geo[:,:,:3]=xyz[idx,:,:3]
        geo[:,1:,:3]-=geo[:,:1,:3]
        mat=np.zeros((n,5,4),'f');mat[:,:3,:3]=xyz[idx,:,3:]
        mat[:,3,:3]=mesh[idx,18:21];mat[:,4,:]=mesh[idx,21:25]
        assert np.isfinite(mat).all() and np.isfinite(geo).all()
        self.bounds=np.array(list(product(*zip(xyz[:,:,:3].min(axis=(0,1)),xyz[:,:,:3].max(axis=(0,1))))))
        self.buffers=[ctx.buffer(d) for d in (nodes,geo,mat)]
        for ii,b in enumerate(self.buffers):b.bind_to_storage_buffer(ii)
        self.geo_report=dict(mesh=str(tr.PLANE),sha256=sha(tr.PLANE),sah=str(lookup[0]),sah_sha256=sha(lookup[0]),triangles=n,bvh_nodes=m,max_depth=depth)
        table=irradiance(camera(125))
        self.irr=ctx.texture((table.shape[1],table.shape[0]),3,table,dtype='f4')
        self.irr.repeat_x=True;self.irr.repeat_y=False;self.irr.filter=gl.LINEAR,gl.LINEAR
        self.jet=self.compute('aircraft.comp',code('aircraft.comp').replace('// TRACE_LIBRARY',tracerCore()))
        self.mixCS=self.compute('combine.comp',code('combine.comp'))
        self.plane,self.stats,self.sunstats,self.combined,self.visibility=[self.tex() for _ in range(5)]
        self.openSky=self.tex()
        self.planeF=ctx.framebuffer([self.plane]);self.statsF=ctx.framebuffer([self.stats]);self.sunstatsF=ctx.framebuffer([self.sunstats]);self.visF=ctx.framebuffer([self.visibility])
        self.buffers2=(self.plane,self.stats,self.sunstats,self.combined,self.visibility)
    def render(self,k,N=64,parts=4,depth=4,shutter=.39,variant='main',measure=True,scatter=5.5):
        assert N%parts==0
        ctx=self.ctx
        t0=tic()
        a=camera(k,variant);width,height=self.dims
        pts=np.concatenate([project(camera(k+x*shutter,variant),self.bounds) for x in (-.55,0,.55)])*self.wh
        x0,y0=np.maximum(0,np.floor(pts.min(axis=0)-7)).astype(int)
        x1,y1=np.minimum([width,height],np.ceil(pts.max(axis=0)+7)).astype(int)
        x0,y0,x1,y1=map(int,(x0,y0,x1,y1));inFrame=x1>x0 and y1>y0
        box=(x0,y0,x1-x0,y1-y0) if inFrame else (0,0,1,1)
        if inFrame:
            self.sunpass(a,proposal=True)
            self.map.use(1)
            self.irr.use(4)
        self.planeF.clear(0,0,0,0)
        self.statsF.clear(0,0,0,0);self.sunstatsF.clear(0,0,0,0)
        ctx.memory_barrier()
        jet=self.jet;C=self.mixCS;subN=N//parts
        uniform(jet,skyIrr=4,useCV=getattr(self,"cvGain",1.),totalSamples=N,nSamples=subN,origin=(x0,y0),frameScale=self.wh,solarMap=1,depthMax=depth,withoutLight=int(variant=='no-nee'),scatterGain=scatter)
        uniform(C,parts=parts,planeSample=2,skySample=3)
        tJet=0.;tSky=0.;tMix=0.
        def centered_jitter(n):
            a=np.array([(vdc(q+1,2),vdc(q+1,3)) for q in range(n)])
            a-=a.mean(axis=0)
            return a
        sky_aa=centered_jitter(parts)
        fg_aa=centered_jitter(N)
        for it in range(parts):
            t1=tic()
            t=k+shutter*((it+.5)/parts-.5)
            mid=camera(t,variant)
            jitter=sky_aa[it]
            # The distant image uses the same geometrical circle of confusion.
            # Symmetric pupil pairs, stratified in radius. Each ray is sampled before combination.
            pair=it//2
            angle=math.tau*(.61803398875*pair+.1768)+math.pi*(it%2)
            rad=math.sqrt((pair+.5)/max(1.,parts*.5)) if parts>1 else 0.
            pupil=(rad*cos(angle),rad*sin(angle))
            dy=getattr(self,'offset_y',0.)
            self.sunpass(mid,offset=(jitter[0]/self.wh,jitter[1]/self.wh+dy),pupil=pupil)
            ctx.finish();tSky+=tic()-t1
            if inFrame and variant!='no-plane':
                t1=tic()
                self.plane.bind_to_image(1,read=True,write=True)
                self.stats.bind_to_image(2,read=True,write=True)
                self.sunstats.bind_to_image(4,read=True,write=True)
                for q in range(subN):
                    i=it*subN+q
                    subpose=camera(k+shutter*((i+.5)/N-.5),variant)
                    jit=fg_aa[i]
                    sol=subpose['moonaxis']
                    uniform(jet,**subpose,nearPlane=subpose['near'],solarOff=sol[:2]/(RMOON*sol[2]),j=i,qInStratum=q,jitter=jit,sob2=sobol(i,2),sob3=sobol(i,3))
                    dispatch(ctx,jet,box[2:])
                ctx.finish();tJet+=tic()-t1
            t1=tic()
            self.combined.bind_to_image(0,read=True,write=True);self.visibility.bind_to_image(1,read=True,write=True)
            self.openSky.bind_to_image(5,read=True,write=True)
            self.plane.use(2);self.sky.use(3)
            uniform(C,sampleIndex=it);dispatch(ctx,C,self.dims)
            if it<parts-1 and inFrame:self.planeF.clear(0,0,0,0)
            ctx.memory_barrier();ctx.finish();tMix+=tic()-t1
        report=dict(gpu=self.gpu,gl=self.gl,frame=1440+k,camera=serial(a),variant=variant,shutter_frames=shutter,solar_integral_samples=self.steps,solar_shutter_strata=parts,solar_quadrature_scale=scatter,aircraft_spp=N,secondary_max=depth,aircraft_roi=box if inFrame else None,dimensions=self.dims,jet_s=tJet,sky_s=tSky,mix_s=tMix)
        if measure:
            trc=stat_tex(self.statsF,box)
            ene=stat_tex(self.sunstatsF,box)
            vis=stat_tex(self.visF,box)
            assert np.isfinite(ene).all() and np.isfinite(trc).all() and np.isfinite(vis).all()
            hits=trc.sum((0,1),dtype=np.float64)
            energy=ene.sum((0,1),dtype=np.float64)
            xtra=vis.sum((0,1),dtype=np.float64)
            report.update(primary_hits=int(hits[0]),first_secondary_hits=int(hits[1]),second_secondary_hits=int(hits[2]),indirect_depth2_luma=hits[3]/N,
                solar_unblocked_rays=int(energy[3]),solar_reflection_RGB=(energy[:3]/N).tolist(),solar_reflection_peak=float(ene[:,:,:3].max()/N),
                solar_removed_luma=xtra[1]-xtra[2],foreground_luma=xtra[3],coverage=xtra[0])
            assert abs(xtra[0]-hits[0]/N)<max(.1,1e-6*hits[0]/N),(xtra,hits)
        report['render_s']=tic()-t0
        return self.combined,report
def test():
    p=argparse.ArgumentParser()
    p.add_argument('--step',type=int,default=72)
    p.add_argument('--width',type=int,default=1280)
    p.add_argument('--frames',default='99')
    p.add_argument('--spp',type=int,default=64);p.add_argument('--parts',type=int,default=4)
    p.add_argument('--tag',default='jet')
    p=p.parse_args();r=Renderer((p.width,round(p.width*H/W)),p.step)
    for i in map(int,p.frames.split(',')):
        tex,rep=r.render(i,p.spp,p.parts);pix=texarray(tex)
        print(i,{k:v for k,v in rep.items() if k not in ['camera','gpu']},flush=True)
        write_im(tone(pix[:,:,:3]),p.tag+str(i)+'.png')
    r.release()
if __name__=='__main__':test()
