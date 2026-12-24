#version 430
in vec2 uv;
out vec4 result;
uniform sampler2D hdr;
uniform float scale,frame;
uniform vec2 res;
vec3 film(vec3 c){
 return clamp((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0.,1.);
}
float grain(vec2 p){
 vec3 q=fract(p.xyx*vec3(.1031,.103,.0973));q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);
}
void main(){
 vec3 c=texture(hdr,uv).rgb*scale;
 vec3 local=vec3(0.);float weights=.0;
 float luma=dot(c,vec3(.2126,.7152,.0722));
 for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){
   vec3 sampleColor=texture(hdr,clamp(uv+vec2(i,j)/res,.5/res,vec2(1.)-.5/res)).rgb*scale;
   vec3 delta=c-sampleColor;
   float h=.009+.112*luma;
   float w=exp(-dot(delta,delta)/(h*h)-.41*float(j*j+i*i));
   local+=w*sampleColor;weights+=w;
 }
 c=mix(c,local/max(.0001,weights),.83);
 vec3 halo=vec3(0.);
 for(int i=0;i<28;i++){
  float a=float(i)*2.399963;
  float f=(float(i)+.5)/28.;
  vec2 d=(.8+f*f*.016*res.x)*vec2(cos(a),sin(a))/res;
  vec3 v=texture(hdr,uv+d).rgb*scale;
  halo+=max(vec3(0.),min(v,vec3(3.))-.41);
 }
 vec2 q=(uv-.5)*vec2(1.31,1.);
 c+=halo*(.083/28.)*vec3(1.13,.97,.84);
 c*=1.065-.50*dot(q,q);
 vec3 col=pow(film(c*.919),vec3(.45454545));
 col+=(grain(gl_FragCoord.xy+frame*vec2(.47,.216))-.5)*(.0025+.0012*sqrt(col.g));
 result=vec4(col,1.);
}
