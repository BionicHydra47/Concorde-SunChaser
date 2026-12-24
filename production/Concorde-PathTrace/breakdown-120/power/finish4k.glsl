#version 430
in vec2 uv;
uniform sampler2D filmTex;
uniform vec2 res;
uniform float clock_;
uniform int transparent;
uniform float weight;
out vec4 outPixel;
float sq(float x){return x*x;}
vec3 film(vec3 x){
 return clamp(x*(2.51*x+.03)/(x*(2.43*x+.59)+.14),0.,1.);
}
float hash(vec2 p){
 vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));
 q+=dot(q,q.yzx+33.33);
 return fract((q.x+q.y)*q.z);
}
vec3 photo(vec2 p){
 vec2 q=(p-.5)*vec2(1.53,1.);
 float t=smoothstep(63.,191.,clock_);
 vec2 cen=vec2(.07-.19*t,.25-.15*t);
 float light=exp(-5.25*dot(q-cen,q-cen));
 vec3 bg=vec3(.0011,.0025,.0049)+vec3(.012,.026,.050)*light;
 bg+=vec3(.014,.013,.012)*exp(-4.7*dot(q-vec2(-.47,.43),q-vec2(-.47,.43)));
 bg+=vec3(.002,.004,.007)*exp(-18.*sq(q.y+.34));
 vec4 s=texture(filmTex,p)*weight;
 return s.rgb+bg*(1.-s.a);
}
vec3 develop(vec2 p){
 vec2 q=(p-.5)*vec2(1.15,1.);
 return pow(film(.93*photo(p)*(1.053-.595*dot(q,q))),vec3(.45454545));
}
void main(){
 vec2 pitch=1./res;
 vec3 base=develop(uv);
 vec3 sum=base,halo=vec3(0.);
 float total=1.;
 // A low-amplitude texture residual is attenuated only within similarly lit surfaces.
 // No temporal blending or reconstruction from the earlier low-resolution passes.
 for(int i=-2;i<=2;i++) for(int j=-2;j<=2;j++){
  if(i==0&&j==0)continue;
  vec2 d=vec2(i,j);
  vec3 t=develop(uv+pitch*d);
  vec3 diff=t-base;
  float w=exp2(-.71*dot(d,d)-330.*dot(diff,diff));
  sum+=t*w;total+=w;
 }
 vec3 col=mix(base,sum/total,.81);
 // Very soft highlight scattering on the outermost rim of specular reflections.
 for(int i=0;i<15;i++){
   float a=2.39996323*float(i);
   float r=(.55+sq((float(i)+.5)/15.)*17.);
   vec3 c=photo(uv+vec2(cos(a),sin(a))*r*pitch);
   halo+=clamp(c-1.03,0.,1.4);
 }
 col+=halo*(.008/15.)*vec3(1.12,.99,.88);
 col+=(hash(gl_FragCoord.xy)-.5)*(.0039);
 float alpha=texture(filmTex,uv).w*weight;
 outPixel=vec4(col,transparent==1?clamp(alpha,0.,1.):1.);
}
