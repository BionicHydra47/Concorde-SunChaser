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
 col+=vec3(1.0,.654,.368)*7.7*card(d,vec3(.48,.86,.49),.66,.071,s);
 col+=vec3(.73,.845,1.)*3.9*card(d,vec3(-.18,-.67,.68),.815,.164,s);
 col+=vec3(.48,.66,1.)*2.7*card(d,vec3(-1.,-.16,.08),.188,.72,s);
 col+=vec3(.96,.927,.835)*2.4*card(d,vec3(.97,-.16,.12),.068,.72,s);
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
 base+=brdf(N,V,normalize(vec3(.87,-.33,.13)),f0,diff,rough,.144)*vec3(.24,.19,.15)*envVis;
 base+=brdf(N,V,sun,f0,diff,rough,.077)*vec3(3.49,2.4,1.286)*shad;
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
 float detail=(mid-.5)*.036+(grain-.5)*.08;
 rough=clamp(rough+detail,.079,.79);
 vec3 dye=c.rgb*(1.+detail*(.47+met));
 float swept=exp(-sq((p.x+18.-(clock_-71.)*.535)/9.6));
 vec3 reflected=vec3(0.);
 float visibility=0.;float occ=0.;
 float phi=hash12(gl_FragCoord.xy+vec2(.132,.98)*float(seed))*2.*PI;
 float idx=hash12(gl_FragCoord.yx+vec2(.318,.723)*float(seed)+.154);
 mat3 shadowBasis=basisFor(sun);mat3 halfBasis=basisFor(N);mat3 RB=basisFor(R);
 vec3 origin=p+N*clamp(.00037+footprint*.014,.00056,.0023);
 int nSamples=max(1,samples);
 for(int i=0;i<nSamples;i++){
  float u=fract((float(i)+idx)/float(nSamples));
  float a=phi+float(i)*2.399963;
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
 // A travelling warm studio strip skims the exploded compressor disks; this is not emitted fire.
 float hot=pow(sat(dot(reflect(-V,N),normalize(vec3(.38,-.51,.78)))),12.);
 base+=vec3(1.0,.563,.246)*met*(.022+.37*swept)*(.24+.88*hot)*op;
 // Travelling studio key, viewed through an oblique strip softbox.
 float plateau=smoothstep(26.,86.,clock_)*(1.-smoothstep(150.,197.,clock_));
 float key=exp(-sq((p.x-.23*p.y+28.-(clock_-59.)*.528)/14.5));
 float shell=1.-smoothstep(.18,.63,met);
 base*=mix(1.,.635+.43*key,plateau*shell);
 base*=mix(1.,1.19+.67*key,plateau*(1.-shell));
 float knee=exp(-sq((p.x-5.+(clock_-174.)*.542)*.17));
 base*=1.-.24*shell*(1.-.88*knee)*(smoothstep(155.,171.,clock_)*(1.-smoothstep(191.,213.,clock_)));
 float passage=smoothstep(175.,196.,clock_)*(1.-smoothstep(208.,217.,clock_));
 float glintX=-11.43+10.1*smoothstep(193.,207.,clock_);
 float spot=exp(-sq((p.x-glintX)*.431))*exp(-sq((p.y+.05)*.745));
 float window=smoothstep(1.49,1.53,local.z)*step(abs(local.y),.35)*step(abs(local.x+6.91),4.6);
 base+=vec3(1.,.52,.178)*passage*spot*(window*(.25+.59*met)+.174*sat(N.z));
 // Deliberate change of environment from cool studio to the warm airfield at the adjacent shot.
 // Radial terms model the gradient in the OFF nozzles; the ignition belongs to the next camera.
 float warm=smoothstep(214.,233.,clock_);
 if(warm>.0){
  float cy=abs(p.y)>4.928?5.644:4.212;
  vec2 q=vec2(abs(p.y)-cy,p.z+1.524);
  float radius=length(q);
  float housing=step(p.x,-18.31)*step(3.34,abs(p.y))*step(abs(p.y),6.59);
  float mouth=(1.-smoothstep(.542,.65,radius))*step(p.x,-19.405);
  float edge=smoothstep(.559,.618,radius)*(1.-smoothstep(.645,.669,radius))*(1.-smoothstep(-20.113,-20.073,p.x));
  float left=1.-smoothstep(4.74,5.12,abs(p.y));
  float stage=pow(smoothstep(.045,.601,radius),1.32);
  vec3 cool=vec3(.011,.0058,.0051);
  vec3 neutral=base*vec3(.71,.52,.45)+cool;
  vec3 dull=vec3(.0184,.010,.0109)+base*vec3(.198,.192,.207)/(1.+3.575*base);
  dull+=vec3(.013,.021,.033)*smoothstep(-.19,.585,q.y)*(.5+.5*abs(N.x));
  vec3 throat=vec3(.0067,.0044,.0055)+vec3(.01,.005,.0044)*left+vec3(.0175,.0119,.0109)*stage;
  float tooth=pow(sat(.5+.5*cos(atan(q.y,q.x)*18.+radius*1.5)),2.);
  throat+=stage*vec3(.002,.0016,.0014)*tooth;
  throat+=min(vec3(.010),base*vec3(.224,.158,.123));
  vec3 lip=vec3(.070,.051,.044)+min(base,vec3(.33))*vec3(.83,.75,.68);
  vec3 hotMetal=mix(dull,throat,mouth);
  hotMetal=mix(hotMetal,lip,edge);
  vec3 handoff=mix(neutral,hotMetal,housing);
  base=mix(base,handoff,warm);
 }
 outputColor=vec4(clamp(base,0.,12.),1.);
}

