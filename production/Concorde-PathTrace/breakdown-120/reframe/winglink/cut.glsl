#version 430
in vec3 p,n,albedo;
in vec4 props;
flat in int id;
out vec4 result;
uniform vec3 eye;
uniform float strip,slide,openFactor,terminal;
uniform int choice;
const vec3 gold=vec3(1.0,.36,.046);
float sat(float v){return clamp(v,0.,1.);}
float bell(float t){return exp(-t*t);}
float fill(vec3 d,vec3 axis,vec2 size,float w){
 vec3 z=normalize(axis),x=normalize(cross(z,vec3(0,0,1))),y=cross(z,x);
 vec2 g=abs(vec2(dot(d,x),dot(d,y)))/max(.001,dot(d,z));
 vec2 k=1.-smoothstep(size-w,size+w,g);
 return dot(d,z)>.0?k.x*k.y:0.;
}
float groove(float f,float width){
 float r=abs(fract(f+.5)-.5),s=max(.0001,fwidth(f)*.6);
 return (1.-smoothstep(width-s,width+s,r))*sat(width/s);
}
vec3 env(vec3 r,float rough){
 float a=.018+.93*rough*rough;
 vec3 v=mix(vec3(.037,.039,.052),vec3(.13,.165,.193),.5+.5*r.z);
 v+=vec3(2.16,2.38,2.85)*fill(r,vec3(-.44,.45,.77),vec2(1.14,.174),a);
 v+=vec3(.92,1.23,1.64)*fill(r,vec3(.23,-.68,.64),vec2(.64,.5),a);
 v+=vec3(4.8,2.94,1.35)*fill(r,vec3(.96,.04,.16),vec2(.052,.63),a)*(.11/(.074+a*.4));
 v+=vec3(1.32,1.50,1.75)*fill(r,vec3(-.62,-.51,.035),vec2(.063,.75),a)*.6;
 v+=vec3(.40,.308,.227)*fill(r,vec3(.3,.92,-.25),vec2(1.4,.55),a);
 v+=vec3(.71,.783,.823)*fill(r,vec3(.02,.025,1.),vec2(.43,.65),a);
 return v;
}
void main(){
 vec3 N=normalize(n),V=normalize(eye-p);
 if(dot(N,V)<.0)N=-N;
 vec3 R=reflect(-V,N);
 float nv=sat(dot(V,N));
 float rough=props.y,metal=props.x;
 vec3 tint=albedo;
 float t=p.x-strip;
 if(id==1 && t<0.)discard;
 if((id==2||id==6||id==4) && t<0.)discard;
 if(id==0 && terminal>0.99)discard;
 float panel=0.;
 if(id==1||id==2){
  panel=max(groove((p.x+16.8)/1.49,.0024),groove((p.y+1.45)/.85,.0031));
  tint*=1.-.26*panel;rough+=.04*panel;
 }
 float fres=pow(1.-nv,5.);
 vec3 f0=mix(vec3(.04+.037*props.w),tint,metal);
 vec3 spec=env(R,rough)*mix(f0,vec3(1),fres)*(1.-rough*.5);
 vec3 k0=normalize(vec3(-.44,.45,.77)),k1=normalize(vec3(.23,-.68,.64)),k2=normalize(vec3(.96,.04,.16));
 vec3 irradiance=vec3(.068,.087,.117)*(.62+.38*N.z);
 irradiance+=vec3(.48,.56,.68)*sat(dot(N,k0));
 irradiance+=vec3(.24,.32,.47)*sat(dot(N,k1));
 irradiance+=vec3(.67,.40,.19)*sat(dot(N,k2));
 vec3 v=tint*irradiance*(1.-metal*.63)*.61+spec*.51;
 if(id==1||id==2||id==3){
  v*=1.-.57*bell((abs(p.y)-1.22)*.68);
  v*=.84+.16*bell((p.y+5.3)*.22);
 }
 if(id==4||id==5||id==6){
  v*=.71+.23*slide;
  v+=gold*.055*bell((p.y+5.4)*.76)*sat(1.28-abs(N.z));
  if(id==4)v+=gold*.21*exp(-max(.0,-7.-p.x)*1.9)*(1.-sat(N.z));
  if(id==5){
   float q=bell((p.x+19.5)*.95);
   v+=vec3(.44,.151,.033)*q*.23;
  }
 }
 if(id==0){
  v*=1.-.27*bell((p.z+.44)*2.);
  v*=1.-.59*terminal;
 }
 if(id==1){
  v+=gold*(.050*bell(t*.99)+1.65*bell(t*25.0));
  v+=vec3(1.,.85,.59)*.9*bell(t*73.);
 }
 result=vec4(max(v,vec3(.0001)),1.);
}
