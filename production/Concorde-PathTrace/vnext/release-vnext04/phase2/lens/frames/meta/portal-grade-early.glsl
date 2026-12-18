#version 430
uniform sampler2D total;
uniform int tick;
in vec2 U;out vec4 color;
float grain(vec2 v){return fract(52.982*(fract(.06711056*v.x+.00583715*v.y)));}

uniform vec3 cam,fw,up,right;
uniform vec2 dim;
uniform float secs,scale;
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


uniform float power,focus;uniform sampler2D plateThrough;
vec3 exhaust(vec3 ro,vec3 rd,out vec2 smear){
 smear=vec2(0.);
 if(ro.z>1.50||ro.x>-20.02||rd.x<.001||power<.001)return vec3(0.);
 vec3 glow=vec3(0.);
 float depth=textureLod(total,U,0.).a;
 float throat=(-20.118-ro.x)/rd.x;
 float last=depth>.1?min(throat,depth+.015):throat;
 float front=max(.04,throat-12.4/rd.x);
 if(last<front)return glow;
 float spread=length(rd.yz);float phi=atan(rd.z,rd.y);
 float stepJit=.3+.4*grain(gl_FragCoord.xy);
 for(int j=0;j<4;j++){
  float y=(j<2?-1.:1.)*((j&1)==0?4.219292:5.636708);vec2 o=ro.yz-vec2(y,-1.524348);
  float t=clamp(-dot(o,rd.yz)/max(.00001,dot(rd.yz,rd.yz)),front,last);
  float rmin=length(o+t*rd.yz);
  if(rmin>1.93) continue;
  float tau=mix(.0,.24,float((j+1)%2));
  float P=power*clamp(1.-tau*(1.-smoothstep(.01,.8,secs))+.033*sin(float(j)*3.41+secs*46.18),.03,1.);
  vec2 entry=o+rd.yz*throat;
  float a0=atan(entry.y,entry.x);
  float open=length(entry);
  float nearest=length(o+t*rd.yz);
  float tx=max(front,t-1.7/max(spread,.001)),tz=min(last,t+1.7/max(spread,.001));
  float dt=(tz-tx)/18.;
  vec2 kink=vec2(0.);
  vec3 g=vec3(0.);
  for(int i=0;i<18;i++){
   float l=tx+dt*(float(i)+stepJit);float along=(throat-l)*rd.x;
   vec2 q=o+l*rd.yz;
   vec2 tc=vec2(q.y*2.63+.37*along+float(j),q.x*2.65-along*.82+secs*13.6);
   float n=n2(tc);
   float cell=n2(tc*vec2(2.72,2.31)+n*1.67+vec2(-secs*3.,12.));
   q+=vec2(.155*(cell-.5),.17*(n-.5))*smoothstep(0.,6.,along);
   float dist=length(q);float fall=exp(-along*.257);
   float aperture=.53*clamp(1.-.074*along,.03,1.)+.038*(n-.5)+.024*(cell-.5)+.048*sin(4.96*along-1.)*fall;
   float width=.064+.044*along;
   float rim=exp(-pow(abs(dist-aperture)/width,2.));
   float gas=exp(-pow(dist/(aperture+.098),2.));
   float knots=smoothstep(.26,.95,sin(along*4.7+n*.4))*(.17+.77*n)*(.12+.88*cell);
   float shock=.96*exp(-abs(dist-.18)*8.7)*knots*smoothstep(.51,1.67,along);
   float edge=exp(-pow(dist/(.83+.07*along),2.))*fall;
   float fluct=(.19+.54*n+.42*cell);
   float view=smoothstep(.03,.33,spread);
   g+=(vec3(.476,.079,.017)*rim*fluct+vec3(.078,.028,.012)*gas*fluct+vec3(1.96,.64,.098)*shock)*fall*dt*(.035+.643*view);
   g+=vec3(.012,.024,.058)*rim*fall*dt*view*fluct;
   kink+=vec2(n-.5,cell-.47)*edge*dt;
  }
  if(abs(last-throat)<.05){
   float crown=exp(-pow(abs(open-.466)*17.,2.))*(.31+.35*n2(entry*14.+float(j)*1.14)+.2*cos(a0*8.));
   g+=vec3(1.01,.132,.009)*(.19*crown+.024*exp(-open*open*5.));
  }
  glow+=g*P;
  smear+=P*kink*vec2(10.,13.);
 }
 return glow;
}
void main(){
 vec3 r=normalize(fw+scale*(2.*U.x-1.)*right+scale*(2.*U.y-1.)*(dim.y/dim.x)*up);vec2 delta;
 vec3 glow=exhaust(cam,r,delta);
 vec2 uv=clamp(U+delta/vec2(2560,1072),vec2(.52)/dim,vec2(1.)-vec2(.52)/dim);
 vec4 base=textureLod(total,uv,0.);
 vec3 x=base.rgb;
 vec3 bloom=vec3(0.);
 for(int i=0;i<9;i++){
  float a=6.283*float(i)/9.;vec2 s=vec2(cos(a),sin(a));
  vec3 fine=textureLod(total,uv+s*4./vec2(2560,1072),0.).rgb;
  vec3 far=textureLod(total,uv+s*19./vec2(2560,1072),0.).rgb;
  bloom+=.045*max(vec3(.0),min(fine,vec3(5.0))-vec3(1.7))+.036*max(vec3(.0),min(far,vec3(5.0))-vec3(1.7));
 }
 x+=bloom*.19+glow;
 vec2 d=U-.5;
 x*=1.07*(1.-.89*dot(d,d));
 vec3 z=max(x,vec3(0.));
 z=(z*(2.51*z+.03))/(z*(2.43*z+.59)+.14);
 float y=dot(z,vec3(.2126,.7152,.0722));z=mix(vec3(y),z,.88);
 z=pow(max(z,vec3(0.)),vec3(1./2.28));
 z=mix(vec3(.022,.029,.041),vec3(1.0,.985,.967),z);
 float g=grain(gl_FragCoord.xy+tick*vec2(37.,91.))+grain(gl_FragCoord.yx+tick*vec2(79.,17.))-1.;
 vec4 port=texture(plateThrough,U);
 vec3 scene=pow(max(z+g*.010,vec3(0.)),vec3(2.2));
 vec3 exposed=pow(max(scene*(1.-port.a)+port.rgb,vec3(0.)),vec3(1./2.2));
 color=vec4(exposed,1.);
}