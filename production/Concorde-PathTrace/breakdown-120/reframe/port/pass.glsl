// Soft, grazing sky bounce for the exterior breakdown. Use the real BVH
// to shade wings under the fuselage and fin. Camera and light remain fixed.
if(depth==0) {
 vec3 fillAxis=normalize(vec3(.26,.91,.51));
 vec3 fillDir=normalize(fillAxis+.131*basis(fillAxis)*vec3(hemisphere(pair2(17u)).xy,0.));
 float nf=clamp(dot(n,fillDir),0.,1.);
 if(nf>0. && dot(ng,fillDir)>0. && !trace(from,fillDir,90.,true,sh,st,sb)){
  vec3 h=normalize(fillDir+v);
  float nh=clamp(dot(n,h),0.,1.),q=nh*nh*(a2-1.)+1.;
  float ggx=.5*a2/max(1.e-7,(nf*lambda(nv,a2)+nv*lambda(nf,a2))*q*q);
  vec3 ff=F(f0,dot(v,h));
  here+=vec3(.064,.057,.049)*nf*((1.-ff)*diffuse+ff*ggx);
 }
}
