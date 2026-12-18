"""Le machmètre • photographic macro insert for Eclipse 73, original CG.
Reference, not reproduction: the 001's prototype arrangement, as seen in the
Musée de l'Air et de l'Espace photographs (individual markings are artistic).
Blender -b -t 8 -P cockpit.py -- --res 1280 --fps 24 --samples 4 --dest frames
All dimensions expressed in millimetres. Camera unit conversion is 1 BU=1mm;
lens DOF aperture is corrected for the stage scale below.
"""
import bpy, sys, os, math, time, argparse, random
from pathlib import Path
from mathutils import Vector, Euler, Matrix
from math import pi, sin, cos, atan2, radians as rad, sqrt
P=Path(__file__).resolve().parent
ap=argparse.ArgumentParser()
ap.add_argument('--out','--dest',type=str,default=str(P/'frames'))
ap.add_argument('--res',type=int,default=1280)
ap.add_argument('--fps',type=float,default=24.)
ap.add_argument('--samples',type=int,default=4)
ap.add_argument('--threads',type=int,default=6)
ap.add_argument('--start',type=int,default=0)
ap.add_argument('--count',type=int,default=0)
ap.add_argument('--stills',type=str)
ap.add_argument('--export',type=str)
ap.add_argument('--blend',type=str)
args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
out=Path(args.out); out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(623)
scene=bpy.context.scene; sc=scene; rnd=sc.render; rnd.engine='CYCLES'
rnd.resolution_x=args.res; rnd.resolution_y=round(args.res/2.39/2)*2
rnd.resolution_percentage=100; rnd.threads_mode='FIXED'; rnd.threads=args.threads
rnd.use_persistent_data=True; rnd.image_settings.file_format='PNG'; rnd.image_settings.color_mode='RGB'; rnd.image_settings.compression=10
rnd.fps=round(args.fps); rnd.fps_base=rnd.fps/args.fps
cc=scene.cycles; cc.samples=args.samples; cc.use_denoising=False; cc.use_adaptive_sampling=False; cc.max_bounces=1; cc.diffuse_bounces=0; cc.glossy_bounces=1; cc.transparent_max_bounces=2; cc.sample_clamp_indirect=3.0; cc.use_animated_seed=False
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=.35
COL=sc.collection.objects
def obj(name,data=None,loc=(0,0,0),mat=None,parent=None):
    o=bpy.data.objects.new(name,data); COL.link(o); o.location=loc
    if mat: data.materials.append(mat)
    if parent: o.parent=parent
    return o

def mesh(name,v,f,mat=None,loc=(0,0,0),parent=None):
    m=bpy.data.meshes.new(name); m.from_pydata(v,[],f); m.update(); return obj(name,m,loc,mat,parent)
def bevel(o,be=.1,seg=2):
    if be>0:
        mod=o.modifiers.new("Rolled edges",'BEVEL');mod.width=be;mod.segments=seg;mod.harden_normals=True
        mod=o.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
    return o
def block(x,y,z,w,h,d,mat,b=.03,name='Panel',parent=None,rz=0):
    v=[(i*w*.5,j*h*.5,k*d*.5) for k in [-1,1] for j in [-1,1] for i in [-1,1]]
    o=mesh(name,v,[(2,3,1,0),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)],mat,(x,y,z),parent);o.rotation_euler.z=rz;return bevel(o,b,3)
def lathe(x,y,prof,mat,name='Recess',parent=None,N=144,smooth=True):
    verts=[]; faces=[]
    for r,z in prof:
        for i in range(N):
            a=i*math.tau/N; verts.append((r*cos(a),r*sin(a),z))
    for j in range(len(prof)-1):
        for i in range(N):
            ix=j*N+i;nx=j*N+(i+1)%N;faces.append((ix,nx,nx+N,ix+N))
    o=mesh(name,verts,faces,mat,(x,y,0),parent)
    if smooth:
        for p in o.data.polygons:p.use_smooth=True
    return o
def disk(x,y,z,r,d,mat,b=0,name='Disk',N=96,parent=None):
    if b: return lathe(x,y,[(r,z-d),(r,z-b),(r-b*.27,z-b*.3),(r-b,z),(0.0001,z)],mat,name,parent,N)
    return lathe(x,y,[(r,z-d),(r,z),(.0001,z)],mat,name,parent,N,False)
def ring(x,y,z,r,w,d,mat,b=.06,name='Trim',N=144,parent=None):
    b=min(b,w*.4,d*.6)
    return lathe(x,y,[(r,z-d),(r,z-b),(r-.33*b,z-.27*b),(r-b,z),(r-w+b,z),(r-w+b*.23,z-.29*b),(r-w,z-b),(r-w,z-d)],mat,name,parent,N)
def poly(coords,z,d,mat,name='Index',parent=None,be=0):
    N=len(coords);v=[(x,y,c) for c in [z-d,z] for x,y in coords]
    f=[tuple(range(N))[::-1],tuple(range(N,2*N))]+[(i,(i+1)%N,N+(i+1)%N,N+i) for i in range(N)]
    return bevel(mesh(name,v,f,mat,parent=parent),be)
def rects(name,sets,z,mat,parent=None):
    verts=[];faces=[]
    for x,y,w,h,a in sets:
        ix=len(verts)
        for u,v in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]:
            verts.append((x+u*w*cos(a)-v*h*sin(a),y+u*w*sin(a)+v*h*cos(a),z))
        faces.append((ix,ix+1,ix+2,ix+3))
    return mesh(name,verts,faces,mat,parent=parent)
def arc(x,y,z,r,w,a,b,mat,name='Trim arc'):
    n=max(8,round(abs(b-a)))
    v=[(x+k*sin(rad(a+(b-a)*i/n)),y+k*cos(rad(a+(b-a)*i/n)),z) for i in range(n+1) for k in (r-w,r)]
    return mesh(name,v,[(2*i,2*i+2,2*i+3,2*i+1) for i in range(n)],mat)
base=Path('/usr/share/fonts/truetype/artifacts')
fonts=[]
for file in ('barlow-condensed/BarlowCondensed_400Regular.ttf','oswald/Oswald_400Regular.ttf','ibm-plex-sans/IBMPlexSans_400Regular.ttf','dm-mono/DMMono_400Regular.ttf','ibm-plex-sans/IBMPlexSans_700Bold.ttf'):
    try:fonts.append(bpy.data.fonts.load(str(base/file)))
    except:fonts.append(bpy.data.fonts.get('Bfont Regular') or bpy.data.fonts[0])
def txt(x,y,z,s,size,mat,font=0,space=1.,parent=None,rx=0,rz=0):
    cv=bpy.data.curves.new(str(s),'FONT');cv.body=str(s);cv.align_x='CENTER';cv.align_y='CENTER';cv.font=fonts[font];cv.size=size;cv.resolution_u=4;cv.space_character=space
    o=obj('Enamel • '+str(s),cv,(x,y,z),mat,parent);o.rotation_euler.x=rx;o.rotation_euler.z=rz
    return o
def mat(name,rgb,rough=.45,metal=.15,selflit=0,grain=0):
    m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;add=nt.nodes.new;link=nt.links.new
    p=nt.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*rgb,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
    p.inputs['Emission Color'].default_value=(*rgb,1);p.inputs['Emission Strength'].default_value=selflit
    if grain:
        uv=add('ShaderNodeTexCoord');no=add('ShaderNodeTexNoise');no.inputs['Scale'].default_value=grain;no.inputs['Detail'].default_value=1.;no.inputs['Roughness'].default_value=.6
        link(uv.outputs['Object'],no.inputs['Vector']);b=add('ShaderNodeBump');b.inputs['Strength'].default_value=.33;b.inputs['Distance'].default_value=.23/grain
        link(no.outputs['Fac'],b.inputs['Height']);link(b.outputs[0],p.inputs['Normal'])
        ramp=add('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.24;ramp.color_ramp.elements[0].color=(*(a*.45 for a in rgb),1);ramp.color_ramp.elements[1].position=.76;ramp.color_ramp.elements[1].color=(*(a*1.55 for a in rgb),1)
        link(no.outputs['Fac'],ramp.inputs[0]);link(ramp.outputs[0],p.inputs['Base Color'])
    return m
panel=mat('French blue hammered enamel',(.078,.117,.128),.45,.35,.18,2.8)
face=mat('Carbon dial',(.008,.009,.011),.60,.24,.05,3.2)
black=mat('Parkerised steel',(.012,.017,.020),.32,.63,.08,2.2)
lip=mat('Enamel bevel',(.022,.029,.036),.28,.65,.05,1.8)
rubber=mat('Vulcanised rubber',(.006,.007,.008),.63,.04)
chrome=mat('Bare brass and steel',(.28,.28,.26),.27,.85,.08,2.5)
knob=mat('Patinated aluminium',(.116,.156,.163),.29,.74,.1,3.)
paint=mat('Ivory radium batons',(.73,.70,.55),.43,.03,1.04)
scale=mat('Aged silk labels',(.71,.665,.51),.52,.02,.67)
faint=mat('Grey stencils',(.4,.435,.43),.6,.07,.39)
point=mat('White flight index',(.83,.81,.7),.33,.1,1.33)
gold=mat('Cadmium orange',(.93,.28,.038),.38,.19,.71)
yellow=mat('Indicator glow',(.94,.54,.071),.39,.16,1.45)
red=mat('Warning light',(.95,.078,.02),.39,.1,1.)
on=mat('Amber incandescent',(.9,.36,.05),.18,.07,5.0)
off=mat('Bakelite amber',(.144,.039,.009),.29,.15,.18)
blue=mat('Celestial blue',(.026,.146,.221),.52,.12,.8)
earth=mat('Earth umber',(.139,.062,.025),.52,.12,.39)
# Optically thin lenses. The low-angle rectangular reflections come from the canopy.
def lens_mat():
    m=bpy.data.materials.new('Mineral • bloom & reflection');m.use_nodes=True;nt=m.node_tree; add=nt.nodes.new;link=nt.links.new;nt.nodes.clear()
    o=add('ShaderNodeOutputMaterial'); tr=add('ShaderNodeBsdfTransparent');tr.inputs[0].default_value=(.959,.980,.997,1)
    em=add('ShaderNodeEmission');addsh=add('ShaderNodeAddShader')
    t=add('ShaderNodeTexCoord');mp=add('ShaderNodeVectorMath');mp.operation='DOT_PRODUCT';mp.inputs[1].default_value=(.45,.86,.28)
    link(t.outputs['Reflection'],mp.inputs[0]); ramp=add('ShaderNodeValToRGB')
    cr=ramp.color_ramp;cr.elements[0].position=0;cr.elements[0].color=(.002,.003,.005,1);cr.elements[1].position=1;cr.elements[1].color=(.04,.08,.1,1)
    for k,c in [(.18,(.004,.009,.013)),(.268,(.008,.016,.023)),(.29,(.068,.117,.175)),(.35,(.015,.034,.053)),(.40,(.008,.013,.016)),(.58,(.019,.026,.037)),(.615,(.27,.148,.065)),(.635,(.021,.017,.014))]:
        e=cr.elements.new(k);e.color=(*c,1)
    link(mp.outputs['Value'],ramp.inputs[0]);link(ramp.outputs[0],em.inputs[0]);link(tr.outputs[0],addsh.inputs[0]);link(em.outputs[0],addsh.inputs[1]);link(addsh.outputs[0],o.inputs['Surface'])
    return m
lens=lens_mat()
def glass(x,y,z,r):
    o=lathe(x,y,[(r*(1-i/20.),z+.67*(1-(1-i/20.)**2)) for i in range(21)],lens,'Polished mineral glass',N=128)
    o.visible_shadow=False;o.visible_glossy=False;o.visible_diffuse=False
def screw(x,y,z,r=1.95):
    a=random.uniform(0,pi);disk(x,y,z,r+.37,.18,rubber,.07,'Seat',32);disk(x,y,z+.39,r,.46,chrome,.29,'Screw',32)
    block(x,y,z+.4,r*1.72,.52,.028,rubber,0,'Slot',rz=a)
    block(x-.21*sin(a),y+.21*cos(a),z+.43,r*1.59,.10,.02,knob,0,'Nick',rz=a)
def knob_at(x,y,z,r=5.):
    disk(x,y,z+1,r+1.05,1.2,black,.2,'Seat',56);disk(x,y,z+7,r*.72,6,chrome,.3,'Bolt',36)
    disk(x,y,z+15,r,9,knob,.42,'Adjustment',64);disk(x,y,z+15.17,r*.76,.2,panel,.06,'Cap',64)
    n=49
    for i in range(n):
        a=i*math.tau/n;block(x+r*cos(a),y+r*sin(a),z+10.8,.42,.25,7.8,knob,.05,'Fluting',rz=a)
def enclosure(x,y):
    block(x,y,1,88.5,88.5,4,rubber,1.65,'Rubber isolator');block(x,y,5,87.7,87.7,7,panel,2.26,'Cast chassis')
    for i,j in ((-1,1),(1,1),(-1,-1),(1,-1)):
        screw(x+39*i,y+39*j,8.6,2.16)
    disk(x,y,8.7,41,1,black,.6,'Body')
    lathe(x,y,[(41.5,8.6),(41.4,10.8),(40.95,11.42),(40.6,11.63),(39.75,11.73),(38.54,19.8),(38.2,20.65),(37.6,21.1),(36.8,21.21),(35.8,21.2),(35.3,20.9),(35.2,20.45),(34.1,18.1),(34.1,16.1)],lip,'Anodised bezel')
    ring(x,y,21.3,37.8,.27,.2,chrome,.04);ring(x,y,20.88,35.5,.3,.35,black,.06)
    ring(x,y,18.7,34.8,.7,1.7,rubber);ring(x,y,17.3,34.4,.55,.85,black)
    for ia in (18,72,110,156,200,245,288,336):
        a=rad(ia);screw(x+40.33*sin(a),y+40.33*cos(a),11.77,1.26)
    glass(x,y,20.25,35.17)
def dial(x,y):
    enclosure(x,y);disk(x,y,16.39,34.24,4,face,.15,'Dial',144)
# MACH 001: dial with real aperture and three independently moving reels.
enclosure(0,0)
def aperture():
    l,h,w,b=-28,12.8,-7,4.95
    # Rays from rectangular hole centre to outside circular rim.
    x0=(l+w)/2;y0=(h+b)/2;vx=(w-l)/2;vy=(h-b)/2
    dirs=[math.tau*i/144 for i in range(144)]+[atan2(q*vy,p*vx)%math.tau for p in (-1,1) for q in (-1,1)]
    v=[];f=[];n=len(dirs)
    for i,a in enumerate(sorted(dirs)):
        dx,dy=cos(a),sin(a);d=min(vx/(abs(dx)+1e-12),vy/(abs(dy)+1e-12));t=x0*dx+y0*dy;u=-t+sqrt(t*t+34.17**2-x0*x0-y0*y0)
        v.extend([(x0+k*dx,y0+k*dy,16.4) for k in (d,u)])
        i2=(i+1)%n;f.append((2*i,2*i+1,2*i2+1,2*i2))
    mesh('Cut aperture',v,f,face)
    for x,y,W,H in ((x0,h+.25,w-l+1.6,.48),(x0,b-.25,w-l+1.6,.48),(l-.31,y0,.62,h-b),(w+.31,y0,.62,h-b)):
        block(x,y,16.04,W,H,1.52,black,.14,'Aperture rim')
    for x in (-20.17,-13.33):
        block(x,y0,15.94,.24,h-b,.78,black,.045,'Separator')
    disk(-20.8,6.35,16.94,.67,1,paint,.05,name='Decimal',N=32)
aperture()
rollers=[]
for j,x in enumerate([-24.82,-16.74,-10.12]):
    R=12.5
    o=obj("Mach roller",None,(x,8.85,15.62-R))
    cy=lathe(0,0,[(R,-3.13),(R,3.13)],face,"Counter drum",parent=o,N=72);cy.rotation_euler.y=pi/2
    for k in range(10):
        a=math.tau*k/10
        txt(0,(R+.05)*sin(a),(R+.05)*cos(a),k,8.54,paint,1,parent=o,rx=-a)
    rollers.append(o)
def theta(m):return (m-.5)*140
def labels(x,y,deg,r,msg,size,mat=scale,font=2):
    a=rad(deg);return txt(x+r*sin(a),y+r*cos(a),16.49,msg,size,mat,font)
marks=[]
for i in range(39):
    v=.5+i*.05; a=rad(theta(v))
    major=i%2==0;length=(4.4 if i%10==0 else 3.55) if major else 1.9
    r=32.86-.5*length
    marks.append((r*sin(a),r*cos(a),.87 if major else .41,length,-a))
rects('Mach subdivisions',marks,16.48,paint)
for m,label in ((.5,'0.5'),(1,'1'),(1.5,'1.5'),(2,'2')):
    labels(0,0,theta(m),25.2,label,7.9,paint,0)
txt(2.45,-12.4,16.53,'Mach',8.25,scale,2,.98)
txt(0,16.3,16.49,'',3,faint,2,1.15)
# Adjustable index and limit bug, beneath moving needle.
limit=obj('Striped bug');limit.rotation_euler.z=-rad(theta(2.12))
poly([(-1.16,4),(1.16,4),(1.16,30),(0,31.4),(-1.16,30)],17.39,.36,black,parent=limit)
for i in range(6):
    v=9+i*3.25;poly([(-1.18,v),(1.18,v+1.17),(1.18,v+2.97),(-1.18,v+1.8)],17.43,.06,yellow,parent=limit)
hand=obj('Mach needle')
poly([(-1.6,-7),(1.6,-7),(1.6,12),(1.36,28.5),(0,32.15),(-1.36,28.5),(-1.6,12)],18.01,.6,black,parent=hand,be=.13)
poly([(-1.13,6),(1.13,6),(1.1,28.2),(0,31.42),(-1.1,28.2)],18.08,.13,point,parent=hand,be=.058)
block(0,-5,18.16,4.21,5,.92,lip,.26,'Counterweight',parent=hand)
disk(0,0,18.68,4.25,1.36,black,.24,'Boss');disk(0,0,18.87,3.26,.22,lip,.13);disk(0,0,19.02,1.55,.32,chrome,.18)
knob_at(35.6,-34.83,12,5.1)
# IAS gauge above.
def normal_needle(x,y,a):
    o=obj('Aux. pointer',None,(x,y,0));o.rotation_euler.z=-rad(a)
    poly([(-1.1,-5),(1.1,-5),(1.1,26),(0,32),(-1.1,26)],18.,.7,paint,parent=o,be=.1)
    disk(x,y,18.52,4.01,1.4,black,.27);disk(x,y,18.71,2.1,.28,lip,.1)
    return o
def speed(x,y):
    dial(x,y)
    bat=[]
    for i in range(61):
        a=rad(-90+4.8*i);L=3.4 if i%5==0 else 1.7;r=32.7-L*.5
        bat.append((x+r*sin(a),y+r*cos(a),.87 if i%5==0 else .43,L,-a))
        if i%5==0: labels(x,y,-90+i*4.8,25,(i+10)//10 if i%10==0 else '50',8.8 if i%10==0 else 4.3)
    rects('IAS',bat,16.47,paint)
    arc(x,y,16.7,33.5,.79,151,199,gold)
    txt(x,y-14.7,16.5,'KNOTS',4.8,scale,2);txt(x,y+13,16.5,'×100',4.6,faint,2)
    knob_at(x+36,y-35,12,5.1); return normal_needle(x,y,84)
ias=speed(0,90.45)
# Vertical velocity ribbon to port, attitude sphere to starboard.
block(-68.35,15,5,43.72,202,10,panel,1.38)
block(-68.45,16,10.12,30,192,3,black,1.35)
block(-68.45,16,11.63,23,183,.51,face,.13)
for i in range(-38,38):
    y=2.31*i+5
    if i%5==0:txt(-69.7,y,12.01,abs(i),5.615,paint,0)
    block(-61.5,y,12,6 if i%5==0 else 3,.47,.12,scale,0)
block(-75.1,5,12.06,.58,174,.1,faint,0)
for i in (-1,1):
    block(-88,40*i,11.7,9,37,12,black,.7)
    screw(-85,38*i,17.93,1.85)
block(-80.7,5,14,13,13,5.23,knob,.81)
poly([(-78,4),(-78,6),(-67,5)],17.14,.53,gold)
for x in (-81,-54):
    for y in (-62,-17,22,62):screw(x,y,11.64,1.6)
x,y=95,36
dial(x,y)
for a,b,m in [(-90,90,blue),(90,270,earth)]:
    C=[(x+28.6*sin(rad(i)),y+28.6*cos(rad(i))) for i in range(a,b+1,2)];poly(C[::-1],16.56,.12,m,'Horizon')
for i in range(-10,11):
    u=i*2.36+y;L=52.2 if i==0 else (14 if i%4==0 else (8.6 if i%2==0 else 4.2))
    block(x,u,16.76,L,.39,.1,paint,0)
    if i!=0 and i%4==0:
        for s in [-1,1]:txt(x+s*10,u,16.83,abs(i)*5//2,3.52,paint,2)
for i in [-1,1]:
    block(x+i*14,y,17.7,17,1.35,1,yellow,.3)
    block(x+i*6.2,y-1.1,17.7,1.35,3.6,1,yellow,.3)
knob_at(x-35,y-35,11,6)
dial(95,-54)
for i in range(36):
    a=rad(i*10);block(95+31*sin(a),-54+31*cos(a),16.85,.48,3.23,.11,paint,0,rz=-a)
    if i%3==0:labels(95,-54,i*10,25,['N',3,6,'E',12,15,'S',21,24,'W',30,33][i//3],6.08)
normal_needle(95,-54,62)
# Cadmium status lamps and switch panel.
block(.1,-83,4,88.,75.,8.,panel,1.45);screw(-40,-50,8.18,2.38);screw(40,-50,8.18,2.38)
for j in range(2):
    for i in range(3):
        x=i*14.2-16;y=-55-11.9*j
        block(x,y,9,13.9,10.68,2.69,black,.75);block(x,y,10.81,12.3,9,1.82,on if j+i==1 else off,.48)
        txt(x,y,11.8,(('PITOT','STAT','ANEMO'),('ALT','A.P.','MACH'))[j][i],3.,rubber,1)
for j in (-1,1):
    x=j*30;y=-60;disk(x,y,10.1,4.25,3,chrome,.3);disk(x,y,14.,1.7,4,black,.27);disk(x,y,19.,2.2,5,chrome,.47)
block(0,-4,-3,570,530,5,panel,.63)
block(-120,0,7,46,252,20,lip,.8)
for i in range(-3,5):
    knob_at(-113,i*22,14,6.5);block(-132,i*22,18.1,16,5,4,black,.45);block(-132,i*22,20.3,14,3.1,1,on if i%2 else off,.13)
world=bpy.data.worlds.new('Through the visor');sc.world=world;world.use_nodes=True
world.node_tree.nodes.get('Background').inputs['Color'].default_value=(.07,.125,.184,1)
world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.7
def lighting(typ,name,pos,energy,color,size,goal=(0,0,10)):
    l=bpy.data.lights.new(name,typ);o=obj(name,l,pos);l.energy=energy;l.color=color
    if typ=='AREA':
        l.shape='RECTANGLE';l.size=size[0];l.size_y=size[1]
    else:l.angle=rad(size)
    o.rotation_euler=(Vector(goal)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    return o
key=lighting('SUN','Saharan sun',(-230,320,214),6.4,(1.,.65,.325),2.0)
fill=lighting('AREA','Windshield • sky rim',(64.,126.,79),474000.,(.32,.68,1.),(174.,23.))
bounce=lighting('AREA','Cabin glint',(-122.,-26.,107.),180000.,(1.,.40,.16),(33.,134.))
# Focus and camera translation are animated independently of the hand.
camd=bpy.data.cameras.new('Macro 76 mm');cam=obj('Cockpit dolly',camd);sc.camera=cam
camd.lens=76;camd.sensor_width=36;camd.clip_start=.1;camd.clip_end=2400
camd.dof.use_dof=True;camd.dof.aperture_fstop=.0125;camd.dof.aperture_blades=8;camd.dof.aperture_ratio=1.16
count=round(32*60/104*args.fps)-round(24*60/104*args.fps)
sc.frame_start=1;sc.frame_end=count
def sstep(v):
    x=min(1,max(0,v));return x*x*(3-2*x)
def timepoint(i):
    t=i/(count-1)
    u=.17*t+.83*(1.-(1.-t)**2.4)
    goal=Vector((-24.+23.*u,46.-50.*u+.67*sin(t*pi),17.2))
    view=Vector((149-193*u,80.-34*u,383.-96.*u))
    cam.location=goal+view
    heading=view.normalized();up=Vector((0,1,0));right=up.cross(heading).normalized();up=heading.cross(right)
    cam.rotation_euler=(Matrix((right,up,heading)).transposed() @ Matrix.Rotation(rad(-9.5+6.3*u),3,'Z')).to_euler()
    k=sstep((t-.06)/.405);focal=Vector((-62.,51.,12.7)).lerp(Vector((-16.,7.,16.4)),k)
    camd.dof.focus_distance=heading.dot(cam.location-focal)
    camd.dof.aperture_fstop=.0105+.003*t
    reading=198+sum(sstep((t-j/8+.053)/.065) for j in range(1,8))
    rollers[0].rotation_euler.x=(1+max(0,min(1,reading-199)))*math.tau/10
    rollers[1].rotation_euler.x=(9+max(0,min(1,reading-199)))*math.tau/10
    rollers[2].rotation_euler.x=(reading-190)*math.tau/10
    mach=1.98+.07*min(1,t/.896)+.00034*sin(t*46)+.00018*cos(t*95)
    hand.rotation_euler.z=-rad(theta(mach))
    ias.rotation_euler.z=-rad(82.+8*t+.28*sin(66*t))
    key.data.energy=3.4+2.6*sstep(t/.44)-3.1*sstep((t-.75)/.25)
    bounce.data.energy=145000+81000*sin(t*pi)**3
def frame(i):
    t0=time.time();sc.frame_set(i+1);timepoint(i);rnd.filepath=str(out/f'{i+1:05d}.png')
    bpy.ops.render.render(write_still=True);print('CLOCK',i+1,time.time()-t0,flush=True)
if args.blend:
    for i in range(count):
        timepoint(i)
        for o in [cam,*rollers,hand,ias]:
            o.keyframe_insert(data_path='rotation_euler',frame=i+1)
        cam.keyframe_insert(data_path='location',frame=i+1)
        for k in ['focus_distance','aperture_fstop']:camd.dof.keyframe_insert(data_path=k,frame=i+1)
        for l in [key,bounce]:l.data.keyframe_insert(data_path='energy',frame=i+1)
    bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=args.blend)
# Native raster backup: include all evaluated meshes, surface normals,
# frame-exact animated transforms and lens settings.
def export_geo():
    import struct,numpy as np
    mats=[panel,face,black,lip,rubber,chrome,knob,paint,scale,faint,point,gold,yellow,red,on,off,blue,earth,lens]
    os=[];ids=[];tcount=0
    deps=bpy.context.evaluated_depsgraph_get()
    with open(args.export,'wb') as f:
        def p(fmt,*v):f.write(struct.pack('<'+fmt,*v))
        p('i',len(mats))
        for m in mats:
            n=m.node_tree.nodes.get('Principled BSDF')
            if n: 
                c=n.inputs['Base Color'].default_value
                p('6f',*c[:3],n.inputs['Roughness'].default_value,n.inputs['Metallic'].default_value,n.inputs['Emission Strength'].default_value)
            else:p('6f',0,0,0,0,0,0)
        pos=f.tell();p('i',0)
        for o in list(COL):
            if o.type not in ('MESH','FONT'):continue
            ev=o.evaluated_get(deps);me=ev.to_mesh();me.calc_loop_triangles()
            if len(me.loop_triangles)==0:ev.to_mesh_clear();continue
            mi=mats.index(me.materials[0].original)
            root=o
            while root.parent: root=root.parent
            vel=([None]+rollers+[hand,ias]).index(root) if root in rollers+[hand,ias] else 0
            p('3i',mi,vel,len(me.loop_triangles));os.append(o)
            V=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',V)
            co=np.empty(len(me.loops),'i');me.loops.foreach_get('vertex_index',co)
            no=np.empty(len(me.loops)*3,'f');me.corner_normals.foreach_get('vector',no)
            tr=np.empty(len(me.loop_triangles)*3,'i');me.loop_triangles.foreach_get('loops',tr)
            trans=(root.matrix_world.inverted()@o.matrix_world) if vel else o.matrix_world
            M=np.asarray(trans,dtype='f')
            A=V.reshape((-1,3))[co[tr]]@M[:3,:3].T+M[:3,3]
            B=no.reshape((-1,3))[tr]@M[:3,:3].T
            f.write(np.column_stack((A,B)).astype('<f4').tobytes())
            tcount+=len(me.loop_triangles);ev.to_mesh_clear()
        f.seek(pos);p('i',len(os));f.seek(0,2)
        p('i',count)
        for i in range(count):
            timepoint(i);bpy.context.view_layer.update()
            p('5f',camd.lens,camd.dof.focus_distance,camd.dof.aperture_fstop,key.data.energy,bounce.data.energy)
            for o in [cam,*rollers,hand,ias]:
                M=np.asarray(o.matrix_world,dtype='<f4');f.write(M[:3,:].tobytes())
    print('Exported',len(os),'meshes',tcount,'triangles',count,'frames')
if args.export:export_geo()
elif args.stills:
    for i in map(int,args.stills.split(',')):frame(i-1)
else:
    for i in range(args.start,min(count,args.start+args.count) if args.count else count):frame(i)
