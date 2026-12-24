#version 430
uniform vec3 eye;
uniform vec4 palette[15];
uniform int quality, seed;
in vec3 p,n;
flat in int id;
out vec4 color;
const float PI=3.14159265359;
const int samples=@NS@;
uniform mat4 shadowView[4*samples];
uniform sampler2DArray maps;
uniform sampler3D coverage;
float densityAt(vec3 P,float level){
 vec3 uv=(P+vec3(17.,8.,1.10))/vec3(10.4,7.,1.6);
 vec3 fade=smoothstep(vec3(0.),vec3(.035),min(uv,1.-uv));
 return textureLod(coverage,uv,level).r*fade.x*fade.y*fade.z;
}
float recess(vec3 p0,vec3 n0){
 // Local hemispherical diffuse access, finite width cones.
 vec3 x=normalize(cross(abs(n0.z)>.85?vec3(0,1,0):vec3(0,0,1),n0));
 vec3 y=cross(n0,x);
 float occ=0.;
 for(int i=0;i<7;i++){
  float a=2.399963*float(i);
  vec3 d=x*cos(a)+y*sin(a);
  float near=densityAt(p0+n0*.029+d*.037,1.20);
  float middle=densityAt(p0+n0*.06+d*.082,2.13);
  float far=densityAt(p0+n0*.122+d*.172,3.07);
  occ+=min(1.,near*.91+middle*.78+far*.9);
 }
 return exp(-occ*.205);
}
float reflectedVisibility(vec3 p0,vec3 n0,vec3 w,float rough){
 vec3 q=p0+n0*.018;
 float occ=0.;
 float scale=.042;
 for(int j=0;j<6;j++){
  float mip=clamp(log2(scale*80.*(.1+rough*.54)),.45,4.5);
  occ+=densityAt(q+w*scale,mip)*exp2(.18*mip);
  scale*=1.81;
 }
 return exp(-occ*1.48);
}
vec4 visibility(vec3 P,vec3 N){
 vec4 acc=vec4(0.);
 float texel=12.0/float(textureSize(maps,0).x);
 for(int g=0;g<4;g++){
  for(int i=0;i<samples;i++){
   int ix=g*samples+i;
   mat4 mat=shadowView[ix];
   vec3 q=(mat*vec4(P+N*texel*.52,1.)).xyz*.5+.5;
   float h=textureLod(maps,vec3(q.xy,float(ix)),0.).r;
   float m=smoothstep(-texel*.82,texel*.32,(h-q.z)*30.);
   if(any(greaterThan(abs(q.xy-.5),vec2(.499))))m=1.;
   acc[g]+=m;
  }
 }
 return acc/float(samples);
}
float sat(float a){ return clamp(a,0.,1.); }
float h12(vec2 p) {
 vec3 f=fract(vec3(p.xyx)*vec3(.1031,.11369,.13787));
 f+=dot(f,f.yzx+19.19);
 return fract((f.x+f.y)*f.z);
}
float noise(vec2 p){
 vec2 b=floor(p),f=fract(p);f=f*f*(3.-2.*f);
 return mix(mix(h12(b),h12(b+vec2(1,0)),f.x),mix(h12(b+vec2(0,1)),h12(b+vec2(1,1)),f.x),f.y);
}
float sheen(vec3 w,vec3 axis,vec2 size,float rough){
 vec3 f=normalize(axis),x=normalize(cross(f,vec3(0,0,1))),y=cross(f,x);
 float c=dot(w,f);
 vec2 xy=abs(vec2(dot(w,x),dot(w,y)))/max(c,.0001);
 vec2 q=1.-smoothstep(size-rough,size+rough,xy);
 return q.x*q.y*step(.01,c);
}
const vec3 k0=vec3(-.44,.45,.77);
const vec3 k1=vec3(.23,-.68,.64);
const vec3 k2=vec3(.96,.04,.16);
vec3 softboxes(vec3 R, float r){
 float a=.018+.93*r*r;
 vec3 v=mix(vec3(.05,.060,.088),vec3(.086,.118,.149),R.z*.5+.5);
 v+=vec3(2.16,2.38,2.85)*sheen(R,k0,vec2(1.14,.174),a);
 v+=vec3(.92,1.23,1.64)*sheen(R,k1,vec2(.64,.5),a);
 v+=vec3(4.8,2.94,1.35)*sheen(R,k2,vec2(.052,.63),a)*(.11/(.074+a*.4));
 v+=vec3(1.32,1.50,1.75)*sheen(R,vec3(-.62,-.51,.035),vec2(.063,.75),a)*.6;
 v+=vec3(.40,.308,.227)*sheen(R,vec3(.3,.92,-.25),vec2(1.4,.55),a);
 v+=vec3(.71,.783,.823)*sheen(R,vec3(.02,.025,1.),vec2(.43,.65),a);
 return v;
}
float fres(float a){a=1.-a;float b=a*a;return b*b*a;}
vec3 fresnel(vec3 F,float N){return F+(1.-F)*fres(sat(N));}
vec3 film(vec3 v){
 v=max(vec3(0),v);
 return (v*(2.51*v+.03))/(v*(2.43*v+.59)+.14);
}
void main(){
 vec3 N=normalize(n),V=normalize(eye-p);
 if(dot(N,V)<0.)N=-N;
 vec3 R=reflect(-V,N);
 vec4 material=palette[id];
 vec3 tint=material.rgb;
 float rough=material.a;
 float metal=(id==4||id==7||id==8||id==11||id==13||id==14)?.18:.84;
 vec2 uv=vec2(p.x+p.z*.7,p.y+p.z*.22);
 if(abs(N.x)>.8)uv=p.yz;
 if(abs(N.y)>.8)uv=p.xz;
 float broad=(noise(uv*vec2(24,38))-.5);
 float fine=(noise(uv*vec2(43,719))-.5)*sat(2.-length(fwidth(uv)*430.));
 float brushed=noise(uv*vec2(10,220))-.5;
 rough+=broad*.032+fine*.09+brushed*.032;
 tint*=1.+.125*broad+.19*fine+.065*brushed;
 float nv=sat(dot(V,N));
 vec3 f0=mix(vec3(.045),tint,metal);
 vec3 F=fresnel(f0,nv);
 vec4 lit=visibility(p,N);
 float ao=mix(.10,1.,lit.w);
 float diffusivity=recess(p,N);
 float visibilityR=reflectedVisibility(p,N,R,rough);
 float facing=.38+.62*sat(R.z+.08);
 vec3 spec=softboxes(R,rough);
 float rOcc=dot(lit.xyz,vec3(.45,.29,.26));
 spec*=mix(.098,1.,(.32*ao+.68*rOcc)*facing)*mix(.32,1.,visibilityR);
 vec3 irr=vec3(.125,.16,.212)*(.32+.68*sat(N.z*.5+.5))*ao;
 irr+=vec3(.98,1.055,1.25)*sat(dot(N,normalize(k0)))*lit.x;
 irr+=vec3(.36,.48,.64)*sat(dot(N,normalize(k1)))*lit.y;
 irr+=vec3(.82,.453,.187)*sat(dot(N,normalize(k2)))*lit.z;
 vec3 light=tint*irr*(1.-metal*.58)*.76+F*spec*(1.-rough*.5);
 light*=mix(.28,1.06,diffusivity);
 if(id==11)light*=.51;
 if(id==7||id==13||id==12)light*=.405;
 color=vec4(light,1.);
}
