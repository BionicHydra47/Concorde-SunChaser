// Linear HDR bloom from bright sub-pixels. Half-resolution Gaussian integration.
// Radius ratios solve the same radial falloff as the Orbit source without sparse
// point replicas around thin compressor vanes or the roof windows.
in vec2 uv;
uniform vec2 res;
uniform sampler2D sourceHDR;
#ifdef STAGE_EXTRACT
uniform float k;
out vec4 plate;
void main(){
  ivec2 p=ivec2(gl_FragCoord.xy)*2;
  vec3 value=vec3(0.);
  for(int y=0;y<2;y++)for(int x=0;x<2;x++) {
    vec3 c=texelFetch(sourceHDR,p+ivec2(x,y),0).rgb*k;
    value+=max(vec3(0.),min(c,vec3(3.))-.41);
  }
  plate=vec4(value*.25,1.);
}
#else
vec3 weights(int j){
  vec3 sigma=max(vec3(.58),vec3(1.06,4.25,12.5)*(res.x/1920.));
  return exp(-.5*(float(j*j)/(sigma*sigma)));
}
#ifdef STAGE_H
layout(location=0) out vec4 smallOut;
layout(location=1) out vec4 midOut;
layout(location=2) out vec4 farOut;
void main(){
  vec3 norm=vec3(0.),a=norm,b=norm,c=norm;
  for(int i=-36;i<=36;i++){
    vec3 L=texture(sourceHDR,uv+vec2(float(i)/res.x,0.)).rgb;
    vec3 w=weights(i);
    a+=L*w.x;b+=L*w.y;c+=L*w.z;norm+=w;
  }
  smallOut=vec4(a/norm.x,1.);midOut=vec4(b/norm.y,1.);farOut=vec4(c/norm.z,1.);
}
#else
uniform sampler2D midPass,farPass;
out vec4 bell;
void main(){
  vec3 norm=vec3(0.),a=norm,b=norm,c=norm;
  for(int i=-36;i<=36;i++){
    vec2 st=uv+vec2(0.,float(i)/res.y);
    vec3 w=weights(i);
    a+=texture(sourceHDR,st).rgb*w.x;
    b+=texture(midPass,st).rgb*w.y;
    c+=texture(farPass,st).rgb*w.z;norm+=w;
  }
  bell=vec4(.22*a/norm.x+.32*b/norm.y+.46*c/norm.z,1.);
}
#endif
#endif
