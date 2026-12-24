// Diagnostic light table. Front-facing part IDs and transformed interior panels
// share an eye and shutter. Neither the wire pass nor the material pass uses a plate.
uniform float frameNo;
uniform sampler2D inside;
layout(std430,binding=7) readonly buffer Anatomy { int grp[]; };
layout(std430,binding=0) readonly buffer Parts { vec4 dim[]; };
const vec3 traceBlue=vec3(.32,.68,1.04);
const vec3 argent=vec3(.74,.90,1.);
const vec3 bronze=vec3(1.24,.257,.035);
float rul(float t,float p,float w){
 return 1.-smoothstep(0.,w,p*abs(fract(t/p+.5)-.5));
}
vec3 table(){
 vec2 p=(uv-.5)*vec2(3840.,1608.)*(1.+.039*frameNo/60.)+vec2(1.21,.27)*frameNo;
 float pix=3840./viewport.x;
 float v=gauss(.00034*p.x)*gauss(.00078*p.y);
 vec3 ink=vec3(.0018,.004,.009)+vec3(.0038,.011,.021)*v;
 float fine=rul(p.x,96.,1.23*pix)+rul(p.y,96.,1.23*pix);
 float ruler=rul(p.x,384.,1.33*pix)+rul(p.y,384.,1.33*pix);
 float crosshair=rul(p.x,384.,1.44*pix)*rul(p.y,384.,20.)+rul(p.y,384.,1.44*pix)*rul(p.x,384.,20.);
 return ink+traceBlue*(.55+.45*v)*(.0028*fine+.0037*ruler+.037*crosshair);
}
vec3 contours(ivec2 xy,vec4 center,vec3 N,float width){
 float s=0.,seam=0.,normal=0.;
 for(int i=0;i<4;i++){
   ivec2 d=i==0?ivec2(-1,0):i==1?ivec2(1,0):i==2?ivec2(0,-1):ivec2(0,1);
   ivec2 at=clamp(xy+d,ivec2(0),ivec2(viewport)-1);
   vec4 b=texelFetch(positionId,at,0);
   vec3 nbr=texelFetch(refNormal,at,0).xyz;
   s=max(s,float(b.w<.5));
   seam=max(seam,step(.5,abs(b.w-center.w)));
   float d1=length(b.xyz-center.xyz);
   normal=max(normal,max(smoothstep(.028,.26,1.-abs(dot(nbr,N))),smoothstep(4.,8.,d1/width)));
 }
 return vec3(s,seam,normal);
}
float internal(ivec2 xy,float g) {
 float r=0.;
 for(int j=0;j<4;j++){
  ivec2 p=xy+(j==0?ivec2(1,0):j==1?ivec2(0,1):j==2?ivec2(-1,0):ivec2(0,-1));
  r=max(r,float(abs(texelFetch(inside,p,0).r-g)>.5));
 }
 return .075+.925*r;
}
// Material-space tooling, with an antialiasing width expressed in model metres.
float box2(vec2 p,vec2 r,float width){
 vec2 d=abs(p)-r;
 return 1.-smoothstep(-width,width,max(d.x,d.y));
}
vec3 head(vec3 c,vec2 p,float r,float m,vec3 lightCol){
 float rho=length(p);
 float t=1.-smoothstep(r-m,r+m,rho);
 float inner=1.-smoothstep(r*.77-m,r*.77+m,rho);
 float cut=box2(p,vec2(.52,.092)*r,.72*m);
 vec3 v=lightCol*(.07+.38*sat(.54+(.40*p.x+.74*p.y)/r)+.65*gauss(length(p/r-vec2(.34,.33))*3.3));
 vec3 b=mix(vec3(.005,.008,.013),v,inner*(1.-cut*.80));
 return mix(c,b,t*smoothstep(.19,1.2,r/max(.00001,m)));
}
vec3 cabinet(vec3 c,vec3 q,vec3 norm,float m,float directKey,float panelNo){
 vec3 d=abs(q);
 float g=noise(q*vec3(4.4,12.,240.))-.5;
 float fast=1.-smoothstep(.003,.008,m);
 c*=1.+g*.055*fast;
 if(abs(norm.x)>.87&&d.y<.254&&d.z<.391){
  vec2 r=q.yz;
  vec2 inset=abs(r);
  float grille=box2(vec2(r.x,inset.y-.223),vec2(.191,.074),m);
  float seam=box2(r,vec2(.218,.353),m)-box2(r,vec2(.214,.349),m);
  float chamfer=box2(r,vec2(.221,.356),m)-box2(r,vec2(.218,.353),m);
  c*=1.-.78*seam;
  c+=vec3(.15,.18,.25)*chamfer;
  float brushed=.055+.07*sat(r.y*2.+.43)+.05*directKey;
  c+=steel*brushed*(.3+.42*(1.-grille));
  float stepY=mod(r.y+.007,.014)-.007;
  float stepX=mod(r.x+.065,.13)-.065;
  float rib=box2(vec2(stepX,stepY),vec2(.059,.0038),m)*grille;
  float lip=box2(vec2(stepX,stepY+.0049),vec2(.058,.0012),m)*grille;
  c*=1.-.86*rib;
  c+=vec3(.084,.105,.121)*lip;
  vec2 screw=abs(r)-vec2(.233,.369);
  c=head(c,screw,.0076,m,argent);
  c=head(c,vec2(screw.x,r.y),.0076,m,argent);
  // Small inset access plate, no lettering.
  vec2 cover=r-vec2(.029,.013);
  float border=box2(cover,vec2(.147,.065),m);
  float seat=box2(cover,vec2(.144,.062),m);
  c=mix(c,vec3(.006,.009,.012),border);
  c=mix(c,vec3(.015,.024,.04)*(.94+.16*g),seat);
  c=head(c,abs(cover)-vec2(.132,.052),.0059,m,vec3(.73,.78,.84));
  vec2 lamp=cover-vec2(-.087,.012);
  for(int j=0;j<3;j++){
   vec2 tv=lamp-vec2(.034*float(j),0.);
   float led=length(tv);
   c=mix(c,vec3(.001,.003,.005),1.-smoothstep(.011-m,.011+m,led));
   vec3 hue=mod(panelNo+float(j),3.)<.5?bronze*1.26:steel*.2;
   c+=hue*(.17*gauss(led/.016)+.89*(1.-smoothstep(.0055-m,.0055+m,led)));
  }
  c+=steel*.13*box2(lamp-vec2(.151,.0),vec2(.011,.005),m);
 }else if(abs(norm.y)>.86){
  float pitch=mod(q.z+.18,.18)-.09;
  if(abs(q.x)<.365&&abs(pitch)<.073){
   c=head(c,vec2(abs(q.x)-.347,abs(pitch)-.054),.0060,m,vec3(.71,.76,.82));
   float gasket=box2(vec2(abs(q.x)-.2025,pitch),vec2(.045,.030),m)-box2(vec2(abs(q.x)-.2025,pitch),vec2(.037,.022),m);
   c*=1.-.6*gasket;
   c+=.12*steel*gauss((pitch-.068)*490.);
  }
 }
 return c;
}
void main(){
 float t=frameNo;
 lit();
 if(t>=110.&&t<118.5)return;
 ivec2 pix=ivec2(gl_FragCoord.xy);
 vec4 hit=texelFetch(positionId,pix,0);
 vec3 base=outputColor.rgb;
 float u=clamp((t-119.)/58.,0.,1.);
 bool tunnel=t>=118.5;
 float material=smoothstep(60.,98.,t);
 if(hit.w<.5){
  if(!tunnel)outputColor=vec4(mix(table(),base,material),0.);
  return;
 }
 vec3 p=hit.xyz;
 int id=int(hit.w-.5);
 int kind=grp[id];
 vec3 N=normalize(texelFetch(refNormal,pix,0).xyz);
 vec3 V=normalize(eye-p);
 if(dot(N,V)<0.)N=-N;
 float fres=pow(1.-sat(dot(N,V)),2.2);
 float dist=length(eye-p);
 float ff=dist*2./(viewport.x*focal);
 vec3 e=contours(pix,hit,N,ff);
 float litKey=.45+.55*dot(N,sun);
 float line=max(max(e.z*.445,e.y*.73),e.x);
 vec3 bp=vec3(.005,.014,.025)+traceBlue*(.018+.018*litKey+.018*fres);
 bp+=argent*(e.x*.54+line*.273);
 bp+=base*.013;
 float shape=gauss((p.x-.15*p.y+28.-t*1.44)/6.);
 vec3 plate=texelFetch(paintMat,pix,0).rgb;
 if(!tunnel){
  float h=texelFetch(inside,pix,0).r;
  if(h>.5&&t<31.){
   int alternate=grp[int(h-.5)];
   float marked=float(alternate==1||alternate==7);
   vec3 wire=mix(traceBlue,vec3(1.,.388,.077),marked*.90);
   bp+=wire*internal(pix,h)*(.246+.35*shape)*(1.-smoothstep(10.,29.,t));
  }
  float edgeA=1.36*(t-8.)/42.-(uv.x-.10*(uv.y-.5)+.15);
  float edgeB=1.32*(t-57.)/44.-(uv.x+.18*(uv.y-.5)+.15);
  vec3 neutral=vec3(.121,.167,.209)*(.69+litKey*.85+fres*.98);
  neutral+=(.40+.29*litKey)*min(base,vec3(.82));
  neutral+=.078*argent*line;
  float tint=float(kind==7||kind==8);
  neutral=mix(neutral,bronze*(.26+.45*litKey+.23*fres)+base*.088,tint*.94);
  if(kind==1)neutral*=vec3(1.03,.69,.54);
  neutral+=bronze*(.5*shape*line);
  vec3 grid=mix(bp,neutral,smoothstep(-.037,.037,edgeA));
  grid+=bronze*gauss(edgeA*95.)*(.051+line*.38);
  vec3 live=base+bronze*.32*gauss(edgeB*22.)*(.48+litKey*.7+fres);
  outputColor=vec4(mix(grid,live,smoothstep(-.022,.022,edgeB)),1.);
  return;
 }
 // A moving strip grazes each ring at the same world X. Slightly warmer
 // machined frame edges and oxide blue inspection cabinets stand out in depth.
 vec3 R=reflect(-V,N);
 float lead=gauss((p.x-(16.9-15.2*u))*.96);
 float warm=gauss((p.x-(19.6-23.3*u))*.66);
 float upper=gauss((R.z-.74)*9.2);
 float lower=gauss((R.z+.15)*13.);
 vec3 shell=base*.65;
 mat4 space=tr[id];
 vec3 coord=(p-space[3].xyz)*mat3(space);
 vec3 o=coord-dim[2*id].xyz;
 vec3 extent=dim[2*id+1].xyz;
 vec3 nLocal=N*mat3(space);
 float m=clamp(ff*.61/max(.22,abs(dot(V,N))),.00004,.018);
 float f=gauss((p.x-12.9+8.25*u)*.49);
 vec3 term=vec3(.060,.139,.22)*(.12+upper+.22*fres+.15*lower);
 vec3 glint=vec3(1.,.16,.016)*(.041+.13*abs(N.x)+.062*fres)*warm;
 if(kind==1){
  shell+=term*.78+glint+.043*argent*line;
  float streak=gauss((p.x-(16.9-15.2*u))*.84);
  float gl=streak*(.75+.25*abs(nLocal.x));
  shell=mix(shell,vec3(1.,.177,.025)*(.23+.44*litKey+.45*fres)+shell*.35,gl);
  float brushed=noise(coord*vec3(9.,62.,83.))-.5;
  shell*=1.+brushed*.084;
  if(abs(nLocal.x)>.82){
   vec2 p0=o.yz/extent.yz;
   float rad=length(p0);
   float angle=atan(p0.x,p0.y);
   const float pitch=2.*PI/48.;
   float tangent=mod(angle+.5*pitch,pitch)-.5*pitch;
   float across=(rad-.974)*extent.z;
   vec2 fast=vec2(tangent*extent.y,across);
   if(rad>.902){
    shell+=vec3(.14,.17,.19)*gauss((rad-.996)*192.);
    shell*=1.-.35*gauss((rad-.959)*338.);
    shell=head(shell,fast,.0092,m,argent);
   }else{
    vec2 hole=vec2(mod(o.y+.087,.174)-.087,o.z+.385*extent.z);
    shell=head(shell,hole,.009,m,argent);
   }
  }
 }
 if(kind==2||kind==4)shell+=term*.42+glint*.36;
 if(kind==8)shell=shell*.5+glint+bronze*.035;
 if(kind==3){
  shell+=term*.08;
  shell+=.015*line*argent;
  vec3 rq=o;rq.y=coord.y-sign(dim[2*id].y)*.58;
  shell=cabinet(shell,rq,nLocal,m,f,float(id));
 }
 shell+=traceBlue*f*.055*sat(N.z);
 shell+=vec3(.017,.042,.076)*max(0.,fres);
 float haze=smoothstep(11.,39.,dist)*.78;
 shell=mix(shell,vec3(.005,.010,.022),haze);
 float front=smoothstep(.0,.36,u+.15*(uv.x-.5));
 outputColor=vec4(mix(bp+shell*.14,shell,front),1.);
}
