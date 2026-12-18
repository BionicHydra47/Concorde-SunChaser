#version 430
uniform sampler2D total,specTex,covTex,b0,b1,b2,b3,b4,b5,b6;
uniform vec2 dim,beam;
uniform float visibleFlux,visibleSlit,invN;
uniform int diagnostic;
uniform int tick;
in vec2 U;out vec4 color;
float grain(vec2 v){return fract(52.982*fract(.06711056*v.x+.00583715*v.y));}
float q(sampler2D map){return textureLod(map,U,0.).r;}
void main(){
 ivec2 ij=ivec2(gl_FragCoord.xy);
 vec3 x=texelFetch(total,ij,0).rgb;
 float a=texelFetch(covTex,ij,0).r*invN;
 // Resolve only the subpixel bevel sample energy through a compact
 // diffraction footprint to suppress single-hit residual glitter. Neither
 // the silhouette nor the sky nor texture is filtered in this step.
 if(a>0.){
  float central=texelFetch(specTex,ij,0).r;
  float spread=0.,w=0.;
  for(int j=-2;j<=2;j++)for(int i=-2;i<=2;i++){
    ivec2 xy=clamp(ij+ivec2(i,j),ivec2(0),ivec2(dim)-1);
    float coeff=exp(-float(i*i+j*j)*.275);
    spread+=coeff*texelFetch(specTex,xy,0).r;
    w+=coeff;
  }
  float smoothSpec=spread/w;
  x=max(vec3(.0),x+vec3(.94,.99,1.06)*(.83*(smoothSpec-central)));
 }
 // The scatter field was built on the unoccluded emitter, never on the
 // unattenuated image. Off-axis sensor diffusion crosses silhouettes too.
 float lo=q(b0),mid=q(b1),hi=q(b2);
 float w0=.026*lo+.029*mid+.022*hi;
 float skirts=.022*q(b3)+.017*q(b4)+.011*q(b5)+.0056*q(b6);
 vec3 scatter=vec3(1.08,.981,.818)*w0+vec3(1.02,1.,.955)*skirts;
 // Warm emulsion reflection restricted to the steep penumbra.
 float edge=max(.0,mid-min(x.g,7.));
 scatter+=vec3(.060,.020,.0041)*edge;
 // PSF encroachment over dark, in-focus foreground: dense central kernel
 // and a softer shoulder. Driven by nearby *visible* solar pixels.
 float wrap=a*(lo*.093+mid*.044+hi*.009);
 scatter+=vec3(1.08,.986,.843)*wrap*float(diagnostic!=1);
 vec2 delta=(gl_FragCoord.xy-beam)*(1280./dim.x);
 float veil=exp(-length(delta*vec2(.86,1.12))*.0073);
 // Anamorphic cylindrical spread: line integral from the bright tangent
 // area, plus veiling glare from the broad cone. No time-keyed attenuation.
 float streak=(.052*exp(-abs(delta.y)*.75)+.015*exp(-abs(delta.y)*.157)
              +.0029*exp(-abs(delta.y)*.061))*exp(-abs(delta.x)*.0044);
 scatter+=vec3(.78,.964,1.13)*streak*visibleSlit*float(diagnostic!=2);
 scatter+=vec3(1.,.960,.924)*.035*veil*visibleFlux;
 x+=scatter;
 vec2 d=U-.5;
 x*=1.05*(1.-.95*dot(d,d));
 vec3 z=max(x,vec3(.0));
 z=(z*(2.51*z+.03))/(z*(2.43*z+.59)+.14);
 float y=dot(z,vec3(.2126,.7152,.0722));
 z=mix(vec3(y),z,.91);
 z=pow(max(z,vec3(0.)),vec3(1./2.32));
 z=mix(vec3(.015,.024,.041),vec3(1.,.994,.981),z);
 float g=grain(gl_FragCoord.xy+tick*vec2(37.,91.))+grain(gl_FragCoord.yx+tick*vec2(79.,17.))-1.;
 color=vec4(z+g*.012,1.);
}