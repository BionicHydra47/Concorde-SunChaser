#version 430
uniform vec3 fw,right,up,sun,cam,airLo,invTex;
uniform vec2 dim;
uniform float scale,secs,slope,top,daylight;
uniform sampler2D earth,cloudShadow;
uniform sampler3D air;
in vec2 U;out vec4 color;
float ss(float l,float r,float v){return smoothstep(l,r,v);}
float distanceAt(float h,float d){return 2.*h/(d+sqrt(max(.0000001,d*d-2.*h*(1.-d*d)/6371.)));}
float edge(vec2 v){return ss(0.,.13,min(min(v.x,v.y),min(1.-v.x,1.-v.y)));}
float front(vec2 v){
    float x=dot(v,vec2(.49,-.872));float y=dot(v,vec2(.872,.49));
    return -360.+(1.-daylight)*850. - x -.0019*(y-64.)*(y-64.);
}
float sunlit(float border){return 1.-ss(-8.,6.5,border);}
vec3 source(vec2 v){return mix(vec3(.008,.022,.049),vec3(.69,.49,.31),sunlit(front(v)));}
float hash21(vec2 a){
    vec3 p=fract(vec3(a.xyx)*vec3(.1031,.1030,.0973));
    p+=dot(p,p.yzx+33.33);return fract((p.x+p.y)*p.z);
}
float n2(vec2 p) {
    vec2 i=floor(p),u=fract(p);u=u*u*(3.-2.*u);
    return mix(mix(hash21(i),hash21(i+vec2(1,0)),u.x),mix(hash21(i+vec2(0,1)),hash21(i+1.),u.x),u.y);
}
float fb(vec2 p) {
    float a=0.;for(int i=0;i<6;i++){a+=n2(p)*.53/exp2(float(i));p=mat2(1.86,.54,-.54,1.86)*p+10.;}
    return a;
}

// Radiance BEFORE lens, tone curve, exhaust and grain; the line at the
// horizon is allowed to carry the last weak straw light into totality.
vec3 twilightReturn(vec3 c,float hor){
    float k=smoothstep(7.60,10.56,secs);
    float rim=exp(-abs(hor)*41.);
    float y=dot(c,vec3(.2126,.7152,.0722));
    vec3 gold=mix(c,vec3(y),.085);
    vec3 cool=vec3(.81,.952,1.215);
    return gold*mix(cool,vec3(1.025,1.005,.98),rim*.83)*
           mix(.342,.266,k)*(1.+.17*rim)+vec3(.0016,.0030,.0060);
}
void main(){
 vec3 rd=normalize(fw+scale*(2.*U.x-1.)*right+scale*(2.*U.y-1.)*(dim.y/dim.x)*up);
 float down=-rd.z;
 float hor=rd.z+.074;
 vec3 solar=normalize(vec3(-1.,.53,.49));
 float yawDot=max(dot(rd,solar),.0);
 float h=max(hor,.0);
 vec3 horizon=mix(vec3(.107,.177,.247),vec3(1.02,.648,.316),.40+.46*rd.y);
 float wash=exp(-h*(13.6-2.3*rd.y));
 vec3 skyC=mix(vec3(.003,.013,.049),vec3(.052,.193,.374),exp(-max(0.,h-.015)*8.4));
 skyC=mix(skyC,horizon,wash);
 skyC+=vec3(.503,.268,.116)*exp(-abs(hor)*96.)+vec3(.064,.067,.074)*pow(yawDot,9.);
 vec2 a0=vec2(.77*rd.x+.74*rd.y+.25*rd.x*rd.y,hor);
 float jet=fb(vec2(a0.x*2.,hor*26.-a0.x*.21));
 float hazef=fb(vec2(a0.x*4.,hor*270.-jet*17.5));
 skyC+=vec3(.049,.039,.029)*ss(.33,.88,jet)*ss(.19,.63,hazef)*exp(-abs(hor-.028)*38.);
 skyC*=.87+.3*jet*exp(-abs(hor)*17.);
 // Backlit ice and high thin haze dissolve into the hollow of the shadow
 float dawn=ss(.02,.31,hor);
 float lim=secs*13.2+2.0-U.x*17.+8.*dawn;
 float sink=1.-smoothstep(.01,.68,daylight);
 vec3 twilight=mix(vec3(.0018,.0045,.012),vec3(.009,.029,.068),exp(-max(0.,hor)*10.));
 twilight+=vec3(.097,.073,.062)*exp(-abs(hor)*62.)+vec3(.009,.022,.037)*exp(-abs(hor)*21.);
 skyC=mix(skyC,twilight,sink);
 float v0=a0.x+secs*.015, v1=rd.z-.056*rd.y;
 float s0=fb(vec2(v0*4.5,v1*12.9));
 float s1=fb(vec2(v0*6.1,v1*58.1-s0*2.1));
 float s2=fb(vec2(v0*18.3,v1*101.6-7.*s0-s1));
 float ice=ss(.47,.8,s0)*ss(.19,.69,s1)*(.21+.75*s2);
 skyC+=vec3(.105,.091,.081)*ice*ss(.03,.17,hor)*(1.-.91*sink);
 // Stable optically thin stratosphere with high ice veil at the distant limb.
 if(down<.071){color=vec4(twilightReturn(skyC,hor),1.);return;}
 float dist=distanceAt(16.54,down);
 vec2 drift=vec2(.68*secs,.0);
 vec2 ray=rd.xy*dist+drift;
 vec2 q=(ray+vec2(-13.,-10.))*vec2(1.,-1.)/158.8+.5;
 vec2 rootQ=q;
 float rel=0.;
 for(int i=0;i<6;i++){
    float h=textureLod(earth,q,.0).a*.816+.128;
    float difference=.46-h;
    rel=mix(rel,difference,.46);
    q=rootQ+rd.xy*vec2(1.,-1.)/109.8*rel/max(.16,down);
 }
 vec4 gp=texture(earth,clamp(q,0.002,0.998));
 float dx=textureOffset(earth,q,ivec2(1,0)).a-textureOffset(earth,q,ivec2(-1,0)).a;
 float dy=textureOffset(earth,q,ivec2(0,1)).a-textureOffset(earth,q,ivec2(0,-1)).a;
 vec3 n=normalize(vec3(-dx*12.,dy*12.,1.));
 vec3 rock=max(vec3(.012),gp.rgb*gp.rgb*vec3(1.28,1.24,1.2)-vec3(.118,.083,.048));
 vec3 sand=mix(vec3(.277,.168,.09),rock*(.15+1.63*max(.0,dot(n,sun))),edge(q));
 float border=front(ray), light=sunlit(border), pen=1.-ss(-8.,9.,border);
 vec2 start=airLo.xy+vec2(41.,33.);
 vec2 castUV=(ray-start+vec2(0.,(airLo.z-.48)*slope))*invTex.xy;
 float sh=mix(1.,texture(cloudShadow,castUV).r,edge(castUV)*.36);
 vec3 bed=sand*mix(vec3(.011,.034,.066),vec3(1.50,1.105,.779),light)*mix(vec3(.24,.36,.53),vec3(1.),sh);
 float haze=exp(-dist*.0098);
 vec3 fog=mix(vec3(.012,.036,.067),vec3(.242,.256,.293),pen);
 vec3 ground=mix(fog,bed,haze);
 float entry=distanceAt(17.-airLo.z-top,down);
 float leave=distanceAt(17.-airLo.z,down);
 float t=entry,tr=1.;vec3 cloud=vec3(0.);
 float stepV=.061;
 int N=min(370,int(ceil((leave-entry)/stepV)));
 float dt=(leave-entry)/max(1.,float(N));
 float offset=.5;
 for(int i=0;i<N&&tr>.002;i++){
    float u=t+(float(i)+offset)*dt;
    vec2 o=rd.xy*u+drift;
    float z=17.-down*u+u*u*(1.-down*down)/12742.;
    vec3 uv=vec3(o-start,z-airLo.z)*invTex+vec3(.5)/vec3(textureSize(air,0));
    float weight=edge(uv.xy)*ss(.0,.035,uv.z)*(1.-ss(.98,1.,uv.z));
    if(weight<.0001)continue;
    vec4 a=textureLod(air,uv,0.); if(a.x<.0002)continue;
    float eddy=sin(o.x*17.+sin(o.y*9.1)+z*14.)*cos(o.y*19.-o.x*5.+z*19.1);
    float byIce=ss(.37,.81,n2(o*.207));
    float extinction=max(0.,a.x*(1.+.34*eddy)-.098)*byIce;
    float da=tr*(1.-exp(-15.0*dt*extinction*weight));
    vec2 flux=clamp(a.yz/a.x,0.,1.);
    float l=sunlit(front(o));
    vec3 direct=mix(vec3(.008,.024,.044),vec3(1.36,1.16,.94),l)*flux.x;
    vec3 ambient=mix(vec3(.014,.029,.052),vec3(.13,.22,.41),l)*flux.y;
    vec3 c=direct*(.49+.51*ss(.04,.8,flux.x))+ambient;
    cloud+=da*mix(mix(vec3(.013,.038,.071),vec3(.33,.345,.37),l),c,exp(-u*.010));
    tr-=da;
 }
 ground=ground*tr+cloud;
 float h1=down-.073;
 float rangeMist=ss(.13,.27,h1);
 vec3 lowVeil=mix(vec3(.014,.029,.063),vec3(.265,.233,.215),1.-sink);
 ground=mix(lowVeil,ground,.34+.66*rangeMist);
 vec3 rim=mix(vec3(.10,.152,.237),vec3(.63,.432,.268),pen);
 ground=mix(ground,mix(skyC,mix(vec3(.134,.155,.202),vec3(.01,.018,.039),sink),.43),exp(-max(h1,0.)*13.));
    float cirrusMask=fb(vec2(a0.x*4.1,h1*16.));
    float cirrus=fb(vec2(a0.x*14.,h1*95.+1.04*a0.x-2.*cirrusMask));
    float flim=ss(.28,.76,cirrus)*ss(.43,.73,cirrusMask)*.084*(1.-ss(.07,.22,h1))*light;
    ground=mix(ground,vec3(.85,.647,.43),flim);
 // Oblique high ice sheets with true perspective parallax and moving shadow.
 vec2 dq=drift+rd.xy*(.146/down);
 float trail=fb(dq*vec2(.79,1.7)+3.);
 float qv=dq.x-.493*dq.y;
 float aero=fb(vec2(qv*3.5,dq.y*14.-qv*1.49-trail*3.20));
 float iceV=.17*ss(.39,.74,trail)*ss(.20,.73,aero);
 iceV*=ss(.05,.21,down);
 ground=mix(ground,mix(vec3(.012,.026,.056),vec3(.93,.73,.58),sunlit(front(dq*4.))),iceV);
 vec3 result=mix(skyC,ground,smoothstep(.00,.039,h1));
 vec2 nearplane=drift+rd.xy*(.095/down);
 float stretch=fb(nearplane*vec2(.64,4.7));
 float comb=fb(nearplane*vec2(1.98,28.3)+stretch*7.3);
 float jetstream=smoothstep(.37,.72,stretch)*smoothstep(.28,.93,comb)*ss(.06,.25,down);
 result=mix(result,vec3(1.18,.98,.82)*daylight,jetstream*.45);
 color=vec4(twilightReturn(result,hor),1.);
}
