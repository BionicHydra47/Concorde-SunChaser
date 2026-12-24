// Composed with the read-only geometry acceleration and studio routines in trace10.glsl.
uniform float focal;
uniform vec3 X,Y,Z;
layout(std430,binding=6) readonly buffer Kinds {int tags[];};
const vec3 ember=vec3(1.,.184,.025);
const vec3 steel=vec3(.44,.68,1.);
float gauss(float s){return exp(-s*s);}
vec3 bay(vec3 D){
 vec2 q=(uv-.5)*vec2(1.65,1.);
 vec2 ctr=vec2(.19*sin(.018*clock_),.17+.10*cos(.034*clock_));
 float key=exp(-3.45*dot(q-ctr,q-ctr));
 vec3 a=vec3(.0015,.0034,.0067)+key*vec3(.014,.025,.046);
 a+=vec3(.0048,.0072,.010)*gauss((D.z+.10)*8.);
 a+=vec3(.012,.006,.0028)*exp(-9.0*(sq(q.y-.21)+sq(q.x-.61*cos(.021*clock_))));
 a+=vec3(.0017,.0033,.0053)*gauss((q.y+.24)*5.5);
 return a;
}
vec3 hall(vec3 D,float rough){
 float w=.022+.48*rough*rough;
 vec3 env=studio(D,rough)*.73;
 env+=vec3(.57,.82,1.)*3.20*card(D,vec3(.22,.76,-.31),.75,.052,w);
 env+=vec3(.88,.92,1.)*2.94*card(D,vec3(-.41,-.48,-.73),.43,.065,w);
 env+=vec3(1.,.77,.44)*2.44*card(D,vec3(-.94,.13,.02),.053,.52,w);
 env+=vec3(.50,.65,.91)*2.3*card(D,vec3(.49,-.89,.20),.051,.5,w);
 return env;
}
float stripe(float t,float freq,float width,float ff) {
 float cell=abs(fract(t*freq+.5)-.5);
 float h=.5*freq*ff;
 return (1.-smoothstep(max(.0,width-h),width+h,cell))*sat(width/(h+.00001));
}
vec3 inspect(vec3 p,vec3 V,vec3 N,float occ,int tag,float met,float rough){
 float t=clock_;
 float motor=gauss((t-99.)/37.);
 float wing=gauss((t-174.)/37.);
 float returnKey=gauss((t-262.)/37.);
 float start=gauss((t-28.)/29.);
 float ring=gauss((p.x-23.3+(t-80.)*.37)*.64);
 float lattice=gauss((p.x+7.2+(t-154.)*.394)*.59);
 float body=gauss((p.x-18.+(t-89.)*.320)*.081);
 float endSweep=gauss((p.x+28.-(t-208.)*.696)*.104);
 float beginSweep=gauss((p.x+24.-t*.876)*.128);
 float glint=sat(dot(N,normalize(vec3(.23,-.51,.92))));
 float fres=pow5(1.-sat(dot(N,V)));
 vec3 v=vec3(.0);
 if(tag==1||tag==2||tag==3){
   float on=(tag==2?1.:tag==3?.66:.068);
   float glow=on*(.033+start*.044+motor*(.044+1.14*ring)+.32*returnKey*endSweep);
   v+=ember*glow*(.37+.58*occ+.25*glint);
   v+=steel*.18*fres*met;
 }
 if(tag==4){
   v+=ember*(.028+.16*endSweep*returnKey+.18*body+.225*start*beginSweep)*occ;
 }
 if(tag==5)v+=ember*(.092+.26*beginSweep*start+.15*returnKey*endSweep)*occ;
 if(tag==6||tag==7){
   v+=ember*wing*(tag==7?.87:.024)*lattice*(.47+.64*occ);
   if(tag==7)v+=ember*(.018+.17*returnKey*endSweep+.16*start*beginSweep);
 }
 if(tag==8)v+=ember*(.043+.13*returnKey*endSweep);
 if(tag==9)v+=ember*.028*returnKey;
 return v;
}
void main(){
 ivec2 pix=ivec2(gl_FragCoord.xy);
 vec4 pi=texelFetch(positionId,pix,0);
 vec2 ndc=(uv*2.-1.)*vec2(1.,viewport.y/viewport.x);
 vec3 D=normalize(X*ndc.x+Y*ndc.y-Z*focal);
 vec3 bg=bay(D);
 if(pi.a<.5){outputColor=vec4(bg,0.);return;}
 int id=int(pi.w-.5);
 int tag=tags[id];
 vec3 p=pi.xyz;
 vec4 n=texelFetch(refNormal,pix,0);
 vec4 c=texelFetch(paintMat,pix,0);
 vec4 feat=texelFetch(features,pix,0);
 vec3 N=normalize(n.xyz),V=normalize(eye-p);
 if(dot(N,V)<0.)N=-N;
 vec3 R=reflect(-V,N);
 float dist=length(eye-p);
 float footprint=max(.00002,dist*2./(viewport.x*focal));
 float met=c.w;
 mat4 obj=tr[id];
 vec3 local=(p-obj[3].xyz)*mat3(obj);
 float grain=(noise(local*vec3(3.,55.,55.))-.5)*.018;
 float coarse=(noise(local*vec3(2.7,6.,5.))-.5)*.024;
 float rough=clamp(n.w+grain+coarse,.095,.86);
 vec3 dye=c.rgb*(1.+(grain+coarse)*(met+.5));
 if(tag==6&&met<.42){
  float panel=max(stripe(local.x-.13*abs(local.y),.80,.0018,footprint),stripe(local.y,.85,.002,footprint));
  dye*=1.-panel*.24;rough+=.04*panel;
 }
 vec3 key=sun;
 vec3 reflected=hall(R,rough)*.72;
 float occ=1.,vis=1.;
 if(transport!=0){
  // Low discrepancy area samples. Angular average is taken in the FP32 film buffer.
  float phi=hash12(gl_FragCoord.xy+vec2(.23,.721))*2.*PI+float(seed)*2.399963;
  float a=fract(hash12(gl_FragCoord.yx+vec2(.97,.19))+.56984029*float(seed));
  vec2 q=sqrt(a)*vec2(cos(phi),sin(phi));
  vec3 origin=p+N*clamp(.00044+.013*footprint,.00053,.0016);
  vec3 L=normalize(basisFor(key)*vec3(q*.095,1.));
  if(dot(key,N)>.0){
    Hit h=castRay(origin,L,83.,true);
    vis=float(h.triangle<0);
  }
  vec3 O=basisFor(N)*vec3(-q.y,q.x,sqrt(1.-a));
  Hit ao=castRay(origin,O,1.55,false);
  occ=smoothstep(.015,1.55,ao.dist);
  if(met>.36||dot(V,N)<.39){
   vec3 ray=normalize(basisFor(R)*vec3(q*rough*rough*.59,1.));
   Hit h=castRay(origin,ray,41.,false);
   if(h.triangle>=0){
    vec3 bounce=reflectedHit(h,ray);
    reflected=mix(bounce,reflected,.13+smoothstep(12.,43.,h.dist)*.87);
   }
  }
 }
 float t=clock_;
 float o=.27+.73*occ;
 vec3 base=direct(p,N,V,dye,met,rough,feat.y,vis,o,reflected);
 vec3 diff=dye*(1.-met);
 vec3 f0=mix(vec3(.034+.04*feat.y),dye,met);
 vec3 edgeL=normalize(vec3(.22,.72,-.51));
 vec3 softL=normalize(vec3(-.36,-.61,-.56));
 base+=(brdf(N,V,edgeL,f0,diff,rough,.095)*vec3(.43,.63,1.03)+brdf(N,V,softL,f0,diff,rough,.165)*vec3(.72,.74,.85))*o;
 float tWing=gauss((t-177.)*.042);
 base+=dye*feat.x;
 float sweep=gauss((p.x-20.+.33*(clock_-80.))*.119);
 float warm=gauss((p.x+10.3+.32*(t-167.))*.22)*tWing;
 float panel=1.-smoothstep(.25,.64,met);
 float reflectance=.5+.5*sat(dot(N,normalize(vec3(.27,-.51,.62))));
 float nv=sat(dot(N,V));
 base*=mix(.79+.185*sweep,.525+.160*sweep,panel);
 base+=met*(vec3(.029,.049,.075)*(.44+nv)+vec3(.029,.024,.021)*sweep)*o;
 base+=warm*vec3(.116,.038,.011)*reflectance*o*(.10+met);
 base+=steel*pow(1.-nv,2.55)*(.025+.073*met);
 if(tag==7)base*=1.-tWing*.40;
 if(tag==4||tag==7)base*=.84;
 float isCamera=float(id>=344&&id<354);
 float isWindow=float(id>=344&&id<=346);
 float isLens=float(id==345||id==350);
 float internal=float(id>=347&&id<354);
 float accent=exp(-sq((p.x+7.53)*2.5));
 float luminous=gauss((p.x+7.53)*6.0);
 if(tag==4)base*=.42;
 if(tag==5){
  if(isCamera<.5)base*=vec3(.37,.44,.50);
  else{
    base*=1.33;
    vec3 lamp=normalize(vec3(-.45,-.80,.25));
    base+=brdf(N,V,lamp,f0,diff,rough,.105)*vec3(1.25,1.10,.85)*o;
    base+=vec3(.029,.043,.061)*o;
    if(id==350||id==352||id==353)base+=vec3(.037,.017,.005)*o;
    if(id==345)base=vec3(.0027,.008,.018)+base*.014;
    if(id==346)base=base*.16+vec3(.72,.165,.018)*luminous;
    if(id==344)base=base*.23+vec3(.61,.149,.026)*luminous;
    if(id==350)base=base*vec3(.91,.76,.61)+.06*vec3(1.,.33,.085);
    if(id==352||id==353)base=base*.78+vec3(.075,.022,.002);
    if(id==351)base*=.54;
  }
 } else {
  base*=mix(.75,.36,reveal);
  base+=cutBorder(id,p)*vec3(.87,.34,.095);
 }
 float seam=exp(-sq((p.x+7.53)*8.2));
 if(id==348||id==349)base+=.08*vec3(1.,.56,.21)*seam;
 if(id==350||id==352||id==353)base+=vec3(.122,.044,.01)*smoothstep(.50,.86,1.-nv);
 if(id==347)base*=.47;
 if(id==348||id==349)base*=.245;
 if(id==350)base+=vec3(.26,.101,.013)*smoothstep(1.11,1.18,p.z);
 if(id==352||id==353)base*=.71;
 float fog=(1.-exp(-max(.0,dist-18.)*.016))*gauss((t-151.)/63.)*.46;
 base=mix(base,bg*1.6,fog);
 float high=max(max(base.r,base.g),base.b);
 base*=high>1.35?(1.35+.97*(1.-exp(-(high-1.35))))/high:1.;
 outputColor=vec4(max(base,vec3(.0)),1.);
}
