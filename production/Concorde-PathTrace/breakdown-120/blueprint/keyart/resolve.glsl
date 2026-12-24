#version 430
// Scene-linear average over covered samples only. Never mix a display background
// into an edge. Preserve integer coverage before converting it to file alpha.
uniform sampler2D filmBuffer;
uniform float exposure;
layout(location=0) out uvec4 result;
vec3 curve(vec3 c){return clamp(c*(2.51*c+.03)/(c*(2.43*c+.59)+.14),0.,1.);}
void main(){
 ivec2 p=ivec2(gl_FragCoord.xy);
 vec4 center=texelFetch(filmBuffer,p,0);
 if(center.a<.5){result=uvec4(0u);return;}
 vec3 c=center.rgb/center.a;
 float y=dot(c,vec3(.2126,.7152,.0722));
 float width=.008+.071*y;
 vec3 sum=vec3(0.);float denom=0.;
 for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){
   vec4 n=texelFetch(filmBuffer,p+ivec2(i,j),0);
   if(n.a<.5)continue;
   vec3 rgb=n.rgb/n.a;
   vec3 delta=c-rgb;
   float w=exp(-dot(delta,delta)/(width*width)-.54*float(i*i+j*j))*min(1.,n.a/center.a);
   sum+=rgb*w;denom+=w;
 }
 vec3 straight=mix(c,sum/max(.0001,denom),.44);
 vec3 tone=pow(curve(straight*exposure),vec3(.45454545));
 result=uvec4(round(tone*65535.),center.a+.5);
}
