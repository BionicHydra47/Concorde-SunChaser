
// NEE for the subpixel rounded leading edges. The baseline triangles are
// faceted; a perfectly sharp triangle viewed from 6 km almost never catches a
// source 0.26 degrees wide exactly behind it. Integrate the unresolved bevel
// over a .23 m footprint, using a sampled unobscured solar direction, local
// surface, Schlick reflectance and two BVH visibility probes. This is a
// radiometric approximation, not a painted outline or a screen-space mask.
if(depth==0 && orbit!=0 && slot<.5){
 // A soft reflection of the narrow, cool twilight horizon in the
 // fuselage clear-coat. Reflection must escape the aircraft; neither
 // nacelle interreflection nor plane screen position drives this lobe.
 vec3 rd=reflect(-v,n);
 float lobe=exp(-pow(abs(rd.z+.13)/(.348+.65*rough),2.));
 float polar=.26+.74*smoothstep(-.18,.75,rd.y);
 if(lobe>.002 && dot(rd,ng)>0. && !trace(from,rd,95.,true,sh,st,sb)){
  vec3 nf=F(f0,nv);
  here+=vec3(.129,.194,.293)*clamp(nf,vec3(.009),vec3(.09))*lobe*polar*(1.-soot);
 }
 float sd=mix(.458,.158,smoothstep(0.,1.,beat));
 vec2 u=pair2(25u);
 float cusp=acos(clamp((1.079*1.079-1.-sd*sd)/(2.*sd),-1.,1.));
 float a=-.378+(2.*u.x-1.)*cusp;
 float rho=sqrt(1.079*1.079-pow(abs(sd*sin(a+.378)),2.))-sd*cos(a+.378);
 float rad=sqrt(mix(rho*rho,1.,u.y));
 vec3 keyRay=normalize(sun+.004582*rad*(right*cos(a)+up*sin(a)));
 vec3 ht=normalize(keyRay+v);
 vec3 transverse=normalize(ht-v*dot(ht,v));
 vec3 bevel=p+transverse*.231;
 vec3 probe=bevel+v*65.;
 float ln=dot(n,transverse);
 if(ln>-.22 && !trace(probe,-v,130.,true,sh,st,sb) &&
             !trace(bevel,keyRay,95.,true,sh,st,sb)){
  // Half-vector pairs that face the Sun on this locally rounded shoulder.
  float incidence=max(.00001,dot(v,ht));
  float face=.022+.978*pow(max(0.,ln),2.04);
  float weight=(1.-rho*rho)/max(.0001,2.*(sd-.079));
  float mu=sqrt(max(0.,1.-rad*rad));
  float gain=weight*(.41+.59*mu)*face;
  float approach=exp(-140.*length(keyRay+v));
  vec3 rim=F(f0,incidence)*mix(vec3(.77,.917,1.08),vec3(1.06,.977,.89),approach);
  rim*=gain*mix(.39,.92,1.-rough)*(.65+4.92*approach)*(1.-soot);
  // A flat trailing edge spans multiple shutter positions. Respect
  // the material's actual bevel and avoid over-lighting base faces.
  rim*=mix(.013,1.,smoothstep(-.39,.16,ng.x));
  glintEnergy=dot(rim,vec3(.2126,.7152,.0722));
  here+=rim;
 }
}