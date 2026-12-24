// Geometry coverage and light always come from the same subpixel and lens.
uniform float rimIntensity;
void main(){
 ivec2 p=ivec2(gl_FragCoord.xy);
 vec4 hit=texelFetch(positionId,p,0);
 if(hit.w<.5){outputColor=vec4(0.);return;}
 lit();
 // A broad backlight grazes the metal, motivated by the cover corona.
 // It adds a single visible, shadow-tested source to the original D10 rig.
 if(rimIntensity>0.){
  vec3 V=normalize(eye-hit.xyz);
  vec4 nr=texelFetch(refNormal,p,0);
  vec3 N=normalize(nr.xyz);
  if(dot(N,V)<0.)N=-N;
  vec3 axis=normalize(-.93*Z+.36*Y+.13*X);
  float angle=2.*PI*hash12(gl_FragCoord.xy+vec2(.872,.371))+float(seed)*2.399963;
  float r=sqrt(fract(hash12(gl_FragCoord.yx+vec2(1.31,.65))+float(seed)*.381966));
  vec3 L=normalize(basisFor(axis)*vec3(.21*r*vec2(cos(angle),sin(angle)),1.));
  if(dot(N,L)>0.){
   Hit blocker=castRay(hit.xyz+.00083*N,L,98.,true);
   if(blocker.triangle<0){
    vec4 coat=texelFetch(paintMat,p,0);
    vec3 f0=mix(vec3(.04),coat.rgb,coat.w);
    vec3 bounce=brdf(N,V,L,f0,coat.rgb*(1.-coat.w),nr.w,.111);
    vec3 energy=vec3(1.,.422,.129)*rimIntensity*bounce;
    outputColor.rgb+=energy/(1.+.48*max(max(energy.r,energy.g),energy.b));
   }
  }
 }
 outputColor.a=1.;
}
