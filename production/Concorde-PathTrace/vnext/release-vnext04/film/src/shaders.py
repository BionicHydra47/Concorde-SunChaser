"""Build complete GPU shaders from the upstream SunChaser source literals.
Only film typography, still-material construction and GPU constants are extracted.
No upstream main(), relative-CWD assets, old film pictures or print kernels execute.
"""
import ast, math
from pathlib import Path
import numpy as np
from PIL import Image,ImageFont,ImageDraw
SUN=(Path(__file__).resolve().parents[5] / 'Concorde-Production/SunChaser')
PROD=(Path(__file__).resolve().parents[5] / 'Concorde-Production')
ENGINE=PROD/'Rebuild-GPU'/'engine'
VERTEX=ENGINE/'settings23'/'quad.glsl'
F=Path('C:/Windows/Fonts')
HERE=Path(__file__).resolve().parent
V=HERE.parents[2]
INSERT=V/'release-vnext03'/'film-composite'/'src'/'camera_insert.glsl'
WOOD=PROD/'concorde'/'editor'/'locked'/'EntryB'/'insert'/'00001.png'
PAPER=SUN/'01-Matinee-B'/'paper.png'
def extract():
    mod=dict(np=np,Image=Image,ImageDraw=ImageDraw,ImageFont=ImageFont,sin=math.sin,cos=math.cos,F=F,font='NotoSerifSC-VF.ttf')
    for fn,names,key in [('focalE.py',{'tex','noise','place','mark','letter'},'strip'),('returnC.py',{'foot','result'},'print')]:
        p=SUN/fn
        tree=ast.parse(p.read_text('utf-8-sig'))
        fs=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='FS')
        mod[key]=fs
        funcs=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
        assert {n.name for n in funcs}==names
        exec(compile(ast.Module(body=funcs,type_ignores=[]),str(p),'exec'),mod)
    return mod
def replace(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def span(s,a,b,new):
    i=s.index(a);return s[:i]+new+s[s.index(b,i):]
TEMPORAL='''
// Integrate the continuous arc between the same three low-rate shutter poses.
// Subdivide only during fast travel to avoid printing the letters three times.
vec4 atTime(vec4 a,vec4 b,vec4 c,float u){
 return b+.5*u*(c-a+u*(a+c-2.*b));
}
'''
def strip_shader(src):
    s=replace(src,'uniform sampler2D dark,diamond,edgeSun,exitSun,stick,grain,stamp;','uniform sampler2D stick,grain,stamp;')
    # Reuse the optical wide-field falloff from camera_insert. Match the exact
    # camera exposure out to the sensor edge; no double gamma, no double grain.
    legacy=INSERT.read_text('utf-8-sig')
    plate=legacy[legacy.index('vec3 plate('):legacy.index('float emulsionExposure')]
    plate=replace(plate,'float inset=ss(0.,40.,min(margin.x,margin.y));','float inset=ss(-8.,0.,min(margin.x,margin.y));')
    plate=replace(plate,'vec3 floorSky=vec3(.094,.113,.143);','vec3 floorSky=mix(wide,vec3(gray(wide)*vec3(.83,.97,1.18)),.48)*.845;')
    inj=(HERE/'emulsion.glsl').read_text('utf-8-sig').replace('// INSERT_PLATE',plate)
    s=span(s,'vec3 screen(vec2 p,float t){',' float d=1.+p.y*tilt',inj+'''
'''+TEMPORAL+'''
vec3 screen(vec2 p,float tau){
 vec4 move=atTime(view[0],view[1],view[2],tau);
 vec4 acc=atTime(detail[0],detail[1],detail[2],tau);
 float x=move.x,y=move.y,width=move.z,ang=move.w;
 float tilt=acc.x,tight=acc.y,t=acc.z;
''')
    s=replace(s,' float tight=ss(175.,229.,t);','')
    s=replace(s,' if(surface<.0001)return mix(bg,oxide,red);',' if(tick>=225. && surface<.999)clearSensor=0.;\n if(surface<.0001)return mix(bg,oxide,red);')
    s=span(s,' float aperture=gray(textureLod(dark,uv,lod).rgb);',' emul*=1.-.62*dot','''
 float var=.56+.83*nd;
 vec2 delta=turn(.205*(nd-.5)*(1.-tight))*(pointAt(p,2)-pointAt(p,0))*.5;
 delta*=vec2(1.,-1.)*(1.+.125*(nd-.5)*(1.-tight))*(tick>23.&&tick<219.?.25:1.);
 float emul=travelExposure(uv,n,top,t,var,delta,width,zblur);
''')
    s=span(s,' if(top>.5&&n>1.5){\n  float burst=', ' float edgeBurn=', '''
 // Ground stages: source magnetosphere and bead jointly define the egress,
 // including the short reel's rising veiling glare. Never a fixed hotspot.
 if(top>.5&&n>1.5){
   float phase=n<2.5?.091:n<3.5?.235:.571;
   vec2 contact=beadAxis*.128;
   vec2 delta=vec2(uv.x-.5,.5-uv.y)-contact;
   float scatter=exp(-length(delta)*6.);
   frame+=vec3(1.,.942,.853)*(phase*(.54+.31*scatter));
 }
''')
    s=s[:s.index(' vec3 col=mix(mix(bg,base,surface),oxide,red);')]+'''
 if(tick>=225. && (n!=12. || top>.5 || holes>0. || gate<.999 || tape<px))clearSensor=0.;
 vec3 col=mix(mix(bg,base,surface),oxide,red);
 if(t>206. && n==12. && top<.5){
   vec2 pixel=moonPixel+(fp-filmAnchor)*dim.x/endWidth;
   vec3 live=plate(pixel,0.);
   col=mix(col,live,ss(206.,234.5,t)*gate);
 }
 if(t<22.)col=entryOptics(col,uv,p,t);
 return col;
}
void main(){
 vec2 p=(vec2(U.x,1.-U.y)-.5)*vec2(1.,dim.y/dim.x);
 vec3 col=vec3(0.);
 int bins=tick>23.&&tick<219.?9:3;
 for(int i=0;i<bins;i++)col+=screen(p,2.*float(i)/float(bins-1)-1.)/float(bins);
 float vig=max(0.,1.-2.22*dot(p,p));
 col*=mix(1.,.66+.34*vig,ss(4.,23.,tick)*(1.-ss(206.,234.5,tick)));
 float grainy=h(gl_FragCoord.xy+tick*vec2(35.,63.))+h(gl_FragCoord.yx+tick*vec2(84.,9.))-1.;
 col+=vec3(mix(.009,.019,ss(2.,19.,tick))*(1.-ss(209.,235.,tick)))*grainy;
 color=vec4(col,clearSensor);
}'''
    s=replace(s,'ink((fp.y+.325)*34.)),.55).r;', 'ink((fp.y+.325)*34.)),max(.55,log2(256.*width*34./dim.x)-.27)).r;')
    return s
def print_shader(src):
    s=replace(src,'uniform sampler2D wood,paper,slip,shot,grain,tag,old;','uniform sampler2D wood,paper,slip,shot,grain,tag;\nuniform vec4 view[3],detail[3];')
    s=span(s,'vec3 screen(vec2 p,float t){',' vec2 q=vec2(pan,dip)', '''
'''+TEMPORAL+'''
vec3 screen(vec2 p,float tau){
 vec4 a0=atTime(view[0],view[1],view[2],tau);
 vec4 b0=atTime(detail[0],detail[1],detail[2],tau);
 float pan=a0.x,dip=a0.y,z=a0.z,bank=a0.w;
 float pull=b0.x,extent=b0.y,center=b0.z,develop=b0.w;
''')
    s=replace(s,'m.y+=.0013*cos(26.*m.x+.8*m.y)-.0048*corners;', 'm.y+=pull*(.0013*cos(26.*m.x+.8*m.y)-.0048*corners);')
    s=span(s,' float printBox=', ' vec3 tint=', '''
 // First contact: an optical identity projection. The area exposed onto the
 // paper then settles around BOTH the full projected jet and the black disc.
 vec2 span=vec2(extent,extent*dim.y/dim.x);
 vec2 printLocal=m+vec2(.0,.012);
 float printBox=box(printLocal,vec2(.215,span.y*.5),.00008);
 vec2 fit=1./span;
 vec2 pos=printLocal*fit+vec2(center,.5);
 float mip=max(.0,log2(z*textureSize(shot,0).x/extent/dim.x)+.011*pull);
 vec3 raw=textureLod(shot,pos,mip).rgb;
''')
    s=replace(s,'photo+=vec3(.021,.017,.013);','photo+=vec3(.021,.017,.013);\n photo=mix(raw,photo,develop);')
    s=replace(s,' vec3 print=mix(tint,photo,1.-ss(-px,px,printBox));',' vec3 print=mix(tint,photo,1.-ss(-px*.47,px*.47,printBox));')
    s=replace(s,'print+=vec3(.085,.079,.067)*gloss;', 'print+=vec3(.079,.074,.067)*gloss*develop;')
    s=replace(s,'print*=1.+.09*corners;', 'print*=1.+.09*corners*develop;')
    s=replace(s,'.69*(1.-ss(-px,px,tape))','.69*develop*(1.-ss(-px,px,tape))')
    s=replace(s,'c*=1.-.21*bokeh;', 'c*=1.-.21*bokeh*develop;')
    s=replace(s,'c*=vec3(1.,.987,.959)*(.917+.127*window);', 'c*=mix(vec3(1.),vec3(1.,.987,.959)*(.917+.127*window),develop);')
    s=replace(s,'for(int i=0;i<5;i++)c+=.2*screen(p,tick+.082*(float(i)-2.));','''int bins=(tick>1. && tick<29.)?13:3;
 for(int i=0;i<bins;i++)c+=screen(p,.84*(2.*float(i)/float(bins-1)-1.))/float(bins);''')
    s=replace(s,'c*=.49+.51*vig;', 'c*=mix(1.,.49+.51*vig,detail[1].w);')
    s=replace(s,'-1.)*.013;', '-1.)*.013*detail[1].w;')
    s=replace(s,'pow((li.y+q.x*.31-.053)*4.6,2.)','pow(abs(li.y+q.x*.31-.053)*4.6,2.)')
    return s
