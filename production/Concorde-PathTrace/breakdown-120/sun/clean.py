"""Clean B2 optical plates with the native volumetric solver. No image inputs."""
import sys,time,math,subprocess,json
from pathlib import Path
sys.dont_write_bytecode=True
home=Path(__file__).resolve().parent
base=home.parents[1]/'vnext'/'release-vnext04'
src=base/'vfx'/'src'
sys.path.insert(0,str(src))
from renderer import GPU, code, sha, uniform, dispatch, np, texarray, vdc, camera, bead_xy, SHUTTER
from PIL import Image
sys.path.append(str(home.parent/'diamond'))
from limb import filter_limb
B2=base/'vfx'/'phase1'/'optics-hemisphere'/'optics-bead-nearside.comp'
assert sha(B2)==json.loads((B2.parent/'QC.json').read_text('utf8'))['shader_sha256']
def optical():
    shader=B2.read_text('utf8')
    # Keep the complete B2 print kernel, discard unneeded diagnostic storage.
    return '\n'.join(row for row in shader.splitlines() if 'opticalStats' not in row)
ACC="""#version 430
layout(local_size_x=8,local_size_y=8) in;
layout(rgba32f,binding=0) uniform image2D clean;
uniform sampler2D skySample;
uniform int sampleIndex,parts;
void main(){
    ivec2 p=ivec2(gl_GlobalInvocationID.xy);
    if(any(greaterThanEqual(p,imageSize(clean))))return;
    vec4 add=vec4(texelFetch(skySample,p,0).rgb,0.)/float(parts);
    imageStore(clean,p,add+(sampleIndex==0?vec4(0.):imageLoad(clean,p)));
}
"""
def make(width,height,steps=384,parts=32):
    t0=time.perf_counter()
    r=GPU((width,height),steps)
    r.heatScale=0.
    y0=(1072.-height/r.wh)/2
    r.skyCS=r.compute('clean-sky',code('sunpass.comp').replace('// SOLAR','#define Z_STEPS %d\n'%steps+filter_limb(code('solar.glsl'))))
    m=r.compute('clean-radiance',ACC)
    pyr=r.compute('pyramid.comp',code('pyramid.comp'))
    opt=r.compute('b2',optical())
    layers=[r.tex(tuple(int(math.ceil(z/2**i)) for z in r.dims)) for i in range(9)]
    jitter=np.array([(vdc(i+1,2),vdc(i+1,3)) for i in range(parts)])
    jitter-=jitter.mean(axis=0)
    a=camera(0)
    for it in range(parts):
        mid=camera(SHUTTER*((it+.5)/parts-.5))
        angle=math.tau*(.61803398875*(it//2)+.1768)+math.pi*(it%2)
        rad=math.sqrt((it//2+.5)/(parts*.5))
        pupil=rad*math.cos(angle),rad*math.sin(angle)
        r.sunpass(mid,offset=(jitter[it,0]/r.wh,jitter[it,1]/r.wh+y0),pupil=pupil)
        r.ctx.finish()
        layers[0].bind_to_image(0,read=True,write=True);r.sky.use(3)
        uniform(m,parts=parts,skySample=3,sampleIndex=it)
        dispatch(r.ctx,m,r.dims)
        if not it%8: print('stratum',it,'of',parts,'seconds',round(time.perf_counter()-t0,2),flush=True)
    for i in range(1,9):
        layers[i-1].use(2);layers[i].bind_to_image(0,read=False,write=True)
        uniform(pyr,lower=2);dispatch(r.ctx,pyr,layers[i].size)
    for i,layer in enumerate(layers):layer.use(i)
    r.sky.bind_to_image(0,read=False,write=True)
    uniform(opt,**{f's{i}':i for i in range(9)},phase=0.,exposure=1.17,grain=0.,flareGate=1.,peak=.87,
            wrapGain=1.,iris=a['iris'],fmm=a['fmm'],beadXY=bead_xy(0),moonXY=a['moonXY'],sunRadius=a['radius'],frameScale=r.wh,yOrigin=y0)
    dispatch(r.ctx,opt,r.dims);r.ctx.finish()
    raw=texarray(r.sky); r.release()
    x=np.empty((height,width,3),'<u2')
    for start in range(0,height,128):
        vv=raw[start:start+128,:,:3]
        assert np.isfinite(vv).all() and vv.min()>=0 and vv.max()<=1
        x[start:start+128]=(vv*65535.+.5).astype('<u2')
    meta=dict(sensor_dimensions=[width,height],moonXY=((a['moonXY']-np.array([0.,y0]))*r.wh).tolist(),radius=a['radius']*r.wh,
          dimensions=[width,height],exposure=1.17,grain=0.,steps=steps,parts=parts,shutter=SHUTTER,phase=0,
          gpu=r.gpu,sources=r.sources,script=sha(Path(__file__)),B2=sha(B2),transfer='B2 stock with 1/2.2 dye plus toe and base, display encoded',
          seconds=round(time.perf_counter()-t0,3))
    return x,meta
def output(x,meta,file,scale=1,hi=False):
    name=home/'clean'/file
    name.parent.mkdir(exist_ok=True)
    y,xw=x.shape[:2];res=(xw//scale,y//scale)
    fi=['ffmpeg','-hide_banner','-v','error','-f','rawvideo','-pixel_format','rgb48le','-video_size',f'{xw}x{y}','-i','pipe:0','-frames:v','1','-filter_threads','2']
    if hi:
        tmp=name.with_suffix('.part.png')
        subprocess.run(fi+['-threads','2','-compression_level','3','-pix_fmt','rgb48be','-y',str(tmp)],input=x.tobytes(),check=True)
        check=subprocess.check_output(['ffmpeg','-v','error','-i',str(tmp),'-frames:v','1','-threads','2','-pix_fmt','rgb48le','-f','rawvideo','pipe:1'])
        assert sha(check)==sha(x)
        tmp.replace(name)
    else:
        if scale!=1:
            buf=subprocess.check_output(fi+['-vf',f'scale={res[0]}:{res[1]}:flags=lanczos+accurate_rnd:param0=3','-threads','2','-pix_fmt','rgb48le','-f','rawvideo','pipe:1'],input=x.tobytes())
            x=np.frombuffer(buf,'<u2').reshape(res[1],res[0],3)
        im=((x.astype('u4')+128)//257).astype('u1')
        Image.fromarray(im).save(name,compress_level=3)
        assert np.array_equal(im,np.asarray(Image.open(name)))
    result={**meta,'dimensions':res,'radius':meta['radius']/scale,'moonXY':[z/scale for z in meta['moonXY']],'bits':16 if hi else 8,'sha256':sha(name),'downsample':scale}
    name.with_suffix('.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(file,res,result['moonXY'],result['radius'],result['sha256'],flush=True)
if __name__=='__main__':
    for mode in sys.argv[1:]:
        if mode=='square':
            native,info=make(3840,3840)
            output(native,info,'F1440-clean-wide.png')
        elif mode=='wide':
            native,info=make(7680,3216)
            output(native,info,'F1440-wide.png',hi=True)
            output(native,info,'F1440.png',scale=2)
        else:raise ValueError(mode)
        del native,info

