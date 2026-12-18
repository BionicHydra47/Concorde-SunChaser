#version 430
// Camera-space partial eclipse. Nothing from the corona pass is composited
// into the occulted disc. A = unobstructed linear photosphere irradiance.
uniform vec3 fw,right,up,sun;
uniform vec2 dim;
uniform float scale,secs,beat;
in vec2 U;out vec4 color;
const vec2 axis=vec2(.9294396,-.3689743);
float h(vec2 p){
 vec3 t=fract(p.xyx*vec3(.1031,.103,.0973));
 t+=dot(t,t.yzx+33.33);return fract((t.x+t.y)*t.z);
}
float field(vec2 p){
 vec2 i=floor(p),x=fract(p);x=x*x*(3.-2.*x);
 return mix(mix(h(i),h(i+vec2(1.,0.)),x.x),mix(h(i+vec2(0.,1.)),h(i+1.),x.x),x.y);
}
void main(){
 vec3 d=normalize(fw+scale*((2.*U.x-1.)*right+(2.*U.y-1.)*(dim.y/dim.x)*up));
 vec2 p=vec2(dot(d-sun,right),dot(d-sun,up))/.004582;
 float s=mix(.458,.158,smoothstep(0.,1.,beat));
 float r=length(p),m=length(p+s*axis),g=m-1.079;
 float pixel=2.*scale/(dim.x*.004582);
 float luminance=0.;
 // Finite solar disc + geometric Moon clip, with limb darkening in radiance
 // space. No additive falloff from the centre of either disc.
 if(r<=1.+pixel&&g>=-pixel){
  for(int j=0;j<4;j++)for(int i=0;i<4;i++){
   vec2 q=p+pixel*((vec2(i,j)+.5)/4.-.5);
   float rr=dot(q,q);
   float occult=length(q+s*axis)-1.079;
   if(rr<1.&&occult>=0.){
    float mu=sqrt(max(0.,1.-rr));
    luminance+=(.41+.59*mu)*(1.+.02*(field(q*178.)-.5));
   }
  }
  luminance*=10.9/16.;
 }
 // Looking upward at the stratosphere: cool weak skylight only, even
 // inside the Moon. The lens is evaluated separately AFTER ray occlusion.
 float grad=pow(clamp(.888-.87*U.y+.435*(.63-U.x),0.,1.),2.35);
 vec3 sky=mix(vec3(.0058,.0133,.0298),vec3(.036,.061,.104),grad);
 float tide=field(vec2(p.x*.113+p.y*.056-secs*.009,p.y*.63-.063*p.x));
 float metering=1.+.39*(1.-smoothstep(.0,.42,beat))+.82*smoothstep(.662,1.,beat);
 float rim=exp(-1.65*(U.x+U.y));
 sky*=(1.12-.14*beat)*(.918+.154*tide);
 sky+=rim*vec3(.018,.022,.023);
 sky*=1.+(metering-1.)*mix(.18,1.,smoothstep(.04,.52,grad));
 color=vec4(sky+luminance*vec3(1.,.974,.916),luminance);
}