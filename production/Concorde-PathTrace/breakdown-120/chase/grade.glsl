#version 430
in vec2 U;
out vec4 color;
uniform sampler2D total;
uniform float exposure,secs;
uniform int tick;
uint grain(uint p){p^=p>>16;p*=0x7feb352du;p^=p>>15;p*=0x846ca68bu;p^=p>>16;return p;}
vec3 at(float lod,vec2 uv){return max(vec3(0.),textureLod(total,uv,lod).rgb);}
// Reject isolated single-pixel Monte Carlo flare spikes; preserve seam and rivet contrast.
vec3 stable(vec3 centre,ivec2 px){
 const vec3 Y=vec3(.2126,.7152,.0722);
 vec3 totalC=vec3(0.);
 float high=0.,low=1.e6;
 for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){
   if(i==0&&j==0)continue;
   vec3 v=texelFetch(total,clamp(px+ivec2(i,j),ivec2(0),textureSize(total,0)-1),0).rgb;
   totalC+=v;
   float l=dot(Y,v);high=max(high,l);low=min(low,l);
 }
 float c=dot(Y,centre),mid=dot(Y,totalC)*.125;
 float spread=high-low;
 float isolated=smoothstep(.007+.035*mid,.016+.19*mid,c-high)*(1.-smoothstep(.1,.56,spread));
 float smoothPatch=1.-smoothstep(.002+.084*mid,.005+.27*mid,spread+abs(c-mid));
 return mix(centre,totalC*.125,max(isolated,.45*smoothPatch));
}
void main(){
 vec2 px=gl_FragCoord.xy;
 vec2 q=U-.5;
 vec3 z=stable(at(0.,U),ivec2(px));
 // Keep small specular energy in the radiance domain through the film shoulder.
 vec3 glow=vec3(.0);
 for(int i=2;i<7;i++) {
   vec3 v=at(float(i),U);
   float t=smoothstep(.32,.85,dot(v,vec3(.2126,.7152,.0722)));
   glow+=v*t*.012;
 }
 z=z*.989+glow*vec3(1.23,.92,.86);
 z*=exposure*(1.-.53*dot(q*vec2(1.,.69),q*vec2(1.,.69)));
 z=(z*(2.51*z+.03))/(z*(2.43*z+.59)+.14);
 z=clamp(z,0.,1.);
 z=pow(z,vec3(1./2.28));
 float Y=dot(z,vec3(.2126,.7152,.0722));
 z=mix(vec3(Y),z,.94);
 z=mix(vec3(.012,.017,.025),vec3(1.0,.987,.957),z);
 float grainF=(float(grain(uint(px.x)+4096u*uint(px.y)+34031u*uint(tick))&1023u)/1023.-.5);
 color=vec4(z+grainF*.0073,1.);
}


