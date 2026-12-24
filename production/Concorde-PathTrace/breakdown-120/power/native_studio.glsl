#version 430
struct Bounds {vec4 l;vec4 h;};
struct Tri {vec4 p;vec4 u;vec4 v;vec4 c;};
layout(std430,binding=1) readonly buffer T {mat4 tr[];};
layout(std430,binding=2) readonly buffer Bottom {Bounds tree[];};
layout(std430,binding=3) readonly buffer Geometry {Tri faces[];};
layout(std430,binding=4) readonly buffer Top {Bounds tlas[];};
layout(std430,binding=5) readonly buffer Dictionary {Bounds address[];};
uniform int count;
uniform sampler2D positionId,refNormal,paintMat,features;
uniform vec3 eye,sun;
uniform float clock_;
uniform vec2 viewport;
uniform int samples,seed,transport;
in vec2 uv;
out vec4 outputColor;
const float PI=3.14159265359;
float sat(float x){return clamp(x,0.,1.);}
float sq(float x){return x*x;}
float pow5(float x){return x*x*x*x*x;}
bool enters(Bounds b,vec3 src,vec3 inv,float d){
 vec3 h=(b.h.xyz-src)*inv;
 vec3 l=(b.l.xyz-src)*inv;
 vec3 a=min(h,l),c=max(h,l);
 return max(0.,max(max(a.x,a.y),a.z))<=min(d,min(min(c.x,c.y),c.z));
}
float test(Tri t,vec3 o,vec3 rd){
 vec3 p=cross(rd,t.v.xyz);
 float det=dot(t.u.xyz,p);
 if(abs(det)<.000000001)return -1.;
 vec3 v=o-t.p.xyz;
 float w=1./det;
 float b=dot(v,p)*w;
 if(b<0.||b>1.)return -1.;
 vec3 q=cross(v,t.u.xyz);
 float c=dot(q,rd)*w;
 if(c<0.||c+b>1.)return -1.;
 return dot(q,t.v.xyz)*w;
}
struct Hit {float dist;int triangle;int item;};
Hit castRay(vec3 o,vec3 rd,float d,bool quit){
 vec3 inv=1./(rd+vec3(1e-12));
 Hit hit=Hit(d,-1,-1);
 int node=0;
 while(node<count){
  Bounds t=tlas[node];int edge=int(t.l.w);
  if(!enters(t,o,inv,hit.dist)){node=edge<0?node+1:edge;continue;}
  node++;
  if(edge>=0)continue;
  int id=int(t.h.w);
  mat4 A=tr[id];
  vec3 org=(o-A[3].xyz)*mat3(A);
  vec3 dir=rd*mat3(A);
  vec3 invD=1./(dir+vec3(1e-12));
  Bounds obj=address[id];
  int j=int(obj.l.w),end=int(obj.h.w);
  while(j<end){
   Bounds q=tree[j];
   int l=int(q.l.w);
   if(!enters(q,org,invD,hit.dist)){j=l<0?j+1:l;continue;}
   j++;
   if(l>=0)continue;
   int i=-l-1,k=i+int(q.h.w);
   for(;i<k;i++){
    float x=test(faces[i],org,dir);
    if(x>.00045&&x<hit.dist){
     hit.dist=x;hit.triangle=i;hit.item=id;
     if(quit)return hit;
    }
   }
  }
 }
 return hit;
}
float hash12(vec2 p){
 vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));
 q+=dot(q,q.yzx+33.33);
 return fract((q.x+q.y)*q.z);
}
float hash31(vec3 p){
 p=fract(p*vec3(.1031,.1030,.0973));
 p+=dot(p,p.yxz+33.33);
 return fract((p.x+p.y)*p.z);
}
float noise(vec3 p){
 vec3 i=floor(p);vec3 d=fract(p);d=d*d*(3.-2.*d);
 vec2 q=mix(vec2(hash31(i),hash31(i+vec3(0,0,1))),vec2(hash31(i+vec3(1,0,0)),hash31(i+vec3(1,0,1))),d.x);
 vec2 r=mix(vec2(hash31(i+vec3(0,1,0)),hash31(i+vec3(0,1,1))),vec2(hash31(i+vec3(1,1,0)),hash31(i+vec3(1,1,1))),d.x);
 vec2 z=mix(q,r,d.y);return mix(z.x,z.y,d.z);
}
mat3 basisFor(vec3 n){
 vec3 a=normalize(cross(n,abs(n.z)>.87?vec3(1,0,0):vec3(0,0,1)));
 return mat3(a,cross(n,a),n);
}
float lobe(float x,float centre,float span,float w){
 return smoothstep(-w,w,span-abs(x-centre));
}
float card(vec3 r,vec3 axis,float wide,float tall,float soften){
 vec3 d=normalize(axis);
 vec3 a=normalize(cross(d,vec3(0,0,1)));vec3 b=cross(a,d);
 float z=dot(d,r);
 return smoothstep(.05,.55,z)*lobe(dot(a,r),0.,wide,soften)*lobe(dot(b,r),0.,tall,soften);
}
vec3 studio(vec3 d,float rough){
 // Large reflected soft sources, black flags and a warm backlight.
 float s=.018+.41*rough*rough;
 vec3 col=mix(vec3(.009,.013,.022),vec3(.075,.112,.16),smoothstep(-.25,.85,d.z));
 col+=vec3(1.,.769,.527)*6.1*card(d,vec3(.48,.86,.49),.66,.071,s);
 col+=vec3(.697,.84,1.)*4.1*card(d,vec3(-.18,-.67,.68),.815,.164,s);
 col+=vec3(.42,.659,1.)*3.16*card(d,vec3(-1.,-.16,.08),.188,.72,s);
 col+=vec3(.96,.927,.835)*3.75*card(d,vec3(.97,-.16,.12),.068,.72,s);
 col+=vec3(.31,.50,.823)*.94*card(d,vec3(.15,-.31,-1.),.71,.221,s);
 col+=vec3(.38,.44,.58)*exp(-sq((d.z+.05)*11.))*smoothstep(-.2,.37,d.y);
 return col;
}
vec3 brdf(vec3 N,vec3 V,vec3 L,vec3 f0,vec3 diff,float rough,float size){
 float nl=sat(dot(N,L)),nv=max(.003,dot(N,V));if(nl<.001)return vec3(0.);
 vec3 h=normalize(V+L);float nh=sat(dot(N,h)),vh=sat(dot(V,h));
 float alpha=max(.025,rough*rough)+size;float a2=alpha*alpha;
 float q=nh*nh*(a2-1.)+1.;
 float d=a2/(PI*q*q);
 float ggx=.5/max(.0003,nl*sqrt(nv*nv*(1.-a2)+a2)+nv*sqrt(nl*nl*(1.-a2)+a2));
 return nl*(diff/PI+d*ggx*mix(f0,vec3(1.),pow5(1.-vh)));
}
vec3 reflectedHit(Hit hit,vec3 rd){
 Tri t=faces[hit.triangle];
 vec3 N=normalize(mat3(tr[hit.item])*cross(t.u.xyz,t.v.xyz));
 N=dot(-rd,N)<0.?-N:N;
 vec3 diffuse=t.c.rgb*(1.-t.c.a);
 vec3 f0=mix(vec3(.04),t.c.rgb,t.c.a);
 vec3 env=studio(reflect(rd,N),t.p.w+.15);
 return diffuse*(vec3(.15,.205,.25)*(.5+.5*N.z)+vec3(.48,.33,.22)*sat(dot(sun,N)))+
        f0*min(env,vec3(.88))+.5*t.u.w*t.c.rgb;
}
vec3 direct(vec3 pos,vec3 N,vec3 V,vec3 c,float met,float rough,float coat,float shad,float envVis,vec3 reflected){
 vec3 diff=c*(1.-met);float nv=sat(dot(V,N));
 vec3 f0=mix(vec3(.037+.041*coat),c,met);
 vec3 F=mix(f0,vec3(.79-.46*rough),pow5(1.-nv));
 vec3 ambient=mix(vec3(.026,.036,.067),vec3(.152,.213,.301),.5+.5*N.z);
 vec3 base=diff*ambient*envVis;
 base+=reflected*F*(.97-.41*rough);
 base+=brdf(N,V,normalize(vec3(-.48,-.89,.72)),f0,diff,rough,.195)*vec3(.39,.599,.96)*envVis;
 base+=brdf(N,V,normalize(vec3(.87,-.33,.13)),f0,diff,rough,.144)*vec3(.37,.358,.34)*envVis;
 base+=brdf(N,V,sun,f0,diff,rough,.077)*vec3(3.17,2.53,1.81)*shad;
 return base;
}
void main(){
 ivec2 pix=ivec2(gl_FragCoord.xy);
 vec4 pi=texelFetch(positionId,pix,0);
 if(pi.a<.5){outputColor=vec4(0.);return;}
 vec3 p=pi.xyz;
 int id=int(pi.w-.5);
 mat4 A=tr[id];
 vec3 local=(p-A[3].xyz)*mat3(A);
 vec4 n=texelFetch(refNormal,pix,0);
 vec4 c=texelFetch(paintMat,pix,0);
 vec4 f=texelFetch(features,pix,0);
 vec3 N=normalize(n.xyz);vec3 V=normalize(eye-p);
 if(dot(N,V)<0.)N=-N;
 float rough=clamp(n.w,.09,.835);float met=c.w;
 vec3 R=reflect(-V,N);
 float dist=length(eye-p);
 float footprint=dist/viewport.x*.48;
 float mid=noise(local*vec3(6.25,13.,12.));
 float grain=noise(local*(11./max(.032,footprint*2.5))*vec3(.096,1.,1.));
 float detail=(mid-.5)*.018+(grain-.5)*.026;
 rough=clamp(rough+detail,.079,.79);
 vec3 dye=c.rgb*(1.+detail*(.47+met));
 float swept=exp(-sq((p.x+18.-(clock_-71.)*.535)/9.6));
 vec3 reflected=vec3(0.);
 float visibility=0.;float occ=0.;

 // Cranley-Patterson shifted rank-1 lattice over the full shutter window.
 // Every material uses the actual surface frame, fixed ray sequence seed across frames.
 vec2 pixel=vec2(pix);
 float phi=hash12(pixel+vec2(.173,.887));
 float idx=hash12(pixel.yx+vec2(.486,.133));
  mat3 shadowBasis=basisFor(sun);mat3 halfBasis=basisFor(N);mat3 RB=basisFor(R);
 vec3 origin=p+N*clamp(.00037+footprint*.014,.00056,.0023);
 int nSamples=max(1,samples);
 for(int i=0;i<nSamples;i++){
  float k=mod(17.*float(seed*nSamples+i),96.);
  float u=fract((k+.5)/96.+idx);
  float a=2.*PI*fract(.61803398875*k+phi);
  vec2 p2=sqrt(u)*vec2(cos(a),sin(a));
  vec3 L=normalize(shadowBasis*vec3(p2*.112,1.));
  if(dot(L,N)>.0){
   Hit shadow=castRay(origin,L,63.,true);visibility+=float(shadow.triangle<0);
  }
  vec3 dir=halfBasis*vec3(p2,sqrt(1.-u));
  Hit cover=castRay(origin,dir,1.8,false);
  occ+=smoothstep(.0,1.83,cover.dist);
  vec3 rr=normalize(RB*vec3(p2*rough*rough*.78,1.));
  vec3 environment=studio(rr,rough*.84);
  Hit other=castRay(origin,rr,44.,false);
  if(other.triangle>=0&&transport>0){
   vec3 bounce=reflectedHit(other,rr);
   environment=mix(bounce,environment,smoothstep(15.,43.,other.dist));
  }
  reflected+=environment;
 }
 visibility/=float(nSamples);occ/=float(nSamples);reflected/=float(nSamples);
 float op=transport>0?occ:1.;
 vec3 base=direct(p,N,V,dye,met,rough,f.y,visibility,.125+.875*op,reflected);
 base+=dye*f.x;
  // Motion study key shape. The exposure follows the traveling soft box across the core.
 float crossfade=smoothstep(78.,112.,clock_)*(1.-smoothstep(175.,198.,clock_));
 float strip=exp(-sq((p.x+8.50+clock_*.031)*.83));
 float macro=1.-smoothstep(50.,64.,clock_);
 float rim=pow(1.-abs(dot(V,N)),3.);
 float front=max(0.,dot(N,normalize(vec3(1.,-.08,.3))));
 base+=vec3(.41,.58,.94)*(.085+.2*strip)*rim*met*op;
 base+=vec3(.27,.48,.82)*(.062+.12*strip)*front*met*(.19+.81*op);
 base*=.78+.14*op+.32*strip+.18*macro;
 if(id>=17 && id<=30){
   int stage=(id-17)%7;
   bool low=id<24;
   vec3 tint=low?vec3(.33,.65,1.):vec3(1.,.494,.21);
   float a=atan(local.z,local.y);
   float rad=length(local.yz);
   float hub=1.-smoothstep(.23,.32,rad);
   float band=1.-smoothstep(.01,.015,abs(rad-.146));
   float mark=(1.-smoothstep(.10,.151,abs(sin(a-.13*float(stage)))))*hub;
   float satin=.019+.10*max(N.z,0.)*op;
   base=mix(base,base*(.55+1.04*tint)+satin*tint,crossfade*.64);
   base+=tint*(.046+mark*.84+.23*band)*crossfade;
   float rEdge=.586-float(id-17)*.0115;
   float shoulder=smoothstep(.845,.95,rad/rEdge);
   float phaseLine=smoothstep(.978,.999,cos(a-.64-.05*float(stage)));
   float singleTip=smoothstep(.984,.993,cos(2.*a-.27));
   float marker=shoulder*max(phaseLine,singleTip*.52);
   base+=vec3(1.,.79,.58)*marker*.56+vec3(.82,.88,1.)*.28*marker*crossfade;
   // narrow rush of reflected light when the compressor case peels back
   base+=vec3(1.,.88,.73)*.31*exp(-sq((p.x+11.64+(clock_-72.)*.13)*2.65))*(.08+abs(N.z))*op;
 }
 if(id>=8 && id<=11){
   bool low=id<=9;
   vec3 tint=low?vec3(.10,.48,1.):vec3(1.,.25,.044);
   float a=atan(local.z,local.y);
   float w=low?.066:.083;
   float stripe=(1.-smoothstep(w*1.4,w*1.4+.019,abs(sin(a*2.+(low?.37:1.1)))));
   float dash=1.-smoothstep(.007,.0085,abs(fract(local.x*8.)-.5)*.125);
   float mask=smoothstep(.021,.095,abs(sin(a*2.+(low?.37:1.1))));
   float edge=smoothstep(.938,.951,abs(sin(a)));
   base=.57*base+.08*tint+(.012+.067*edge)*vec3(.6,.78,.93);
   base+=crossfade*((.48+.20*dash)*stripe*(tint*.65+.56)+dash*.094*mask*tint);
 }
 if(id>=63 && id<=72)base*=vec3(.83,.81,.75);
 // Dark metallic rear ramps are a warm optical glow cue, not real thermal data.
 if(id==0 || id==77 || id==1){
   vec2 q=vec2(local.y-.006,local.z-.012);
   float radius=length(q);
   float fire=smoothstep(207.,236.,clock_);
   float blaze=smoothstep(221.,242.,clock_);
   float phi=atan(q.y,q.x);
   float interior=(1.-smoothstep(.548,.659,radius))*smoothstep(-20.15,-19.43,local.x);
   float ray=.64+.36*sq(cos(phi*15.0+.56*radius+.27*noise(vec3(q*5.6, clock_*.05))));
   float circ=smoothstep(.066,.49,radius)*(1.-smoothstep(.5,.67,radius));
   float swirl=.31*noise(vec3(q*4.,clock_*.069))+.11*noise(vec3(q*15.,clock_*.044));
   float falloff=.44+ray*.52+.3*swirl;
   base+=vec3(.27,.044,.006)*fire*interior*(.19+1.55*circ)*falloff;
   base+=vec3(1.11,.158,.028)*blaze*interior*(.043+1.46*circ)*falloff;
   base+=vec3(.29,.042,.012)*blaze*smoothstep(.18,.49,radius)*(1.-smoothstep(.5,.68,radius))*smoothstep(-20.13,-19.70,local.x)*ray;
   base+=vec3(.14,.036,.005)*fire*pow(1.-abs(dot(V,N)),2.);
 }
 outputColor=vec4(clamp(base,0.,10.),1.);
}
