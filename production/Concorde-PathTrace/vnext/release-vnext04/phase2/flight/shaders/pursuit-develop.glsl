#version 430
in vec2 U;
out vec4 color;
uniform sampler2D total;
uniform float exposure,secs;
uniform int tick;
uint grain(uint p){p^=p>>16;p*=0x7feb352du;p^=p>>15;p*=0x846ca68bu;p^=p>>16;return p;}
void main(){
 vec2 px=gl_FragCoord.xy;
 vec3 z=max(vec3(.0),texelFetch(total,ivec2(px),0).rgb);
 vec2 q=(U-.5)*vec2(1.,.65);
 
 float t=smoothstep(8.95,13.7,secs);
 z*=mix(exposure*(1.-.24*dot(q,q)),1.07*(1.-.89*dot(U-.5,U-.5)),t);

 // No matte, drawn edge or global blur. A short analogue shoulder preserves the sweep of specular.
 vec3 halo=max(vec3(0.),textureLod(total,U,2.2).rgb-.97);
 z+=halo*vec3(.041,.032,.027);
 z=(z*(2.51*z+.03))/(z*(2.43*z+.59)+.14);
 z=clamp(z,0.,1.);
 
 float Y=dot(z,vec3(.2126,.7152,.0722));
 z=pow(mix(z,vec3(Y),.12*t),vec3(1./mix(2.30,2.28,t)));

 float y=dot(z,vec3(.2126,.7152,.0722));
 
 z=mix(vec3(y),z,.92+.08*t);
 z=mix(z,mix(vec3(.022,.029,.041),vec3(1.0,.985,.967),z),t);

 float grainF=(float(grain(uint(px.x)+4096u*uint(px.y)+34031u*uint(tick))&1023u)/1023.-.5);
 color=vec4(z+grainF*.0051,1.);
}

