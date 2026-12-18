// Sensor units in this shader match the low-sample raster; the geometry report
// multiplies by 2560 / width. Every solar texel comes from the 04 head + wide.
uniform sampler2D airFrame,airWide,radial;
uniform vec2 moonPixel,filmAnchor,beadAxis;
uniform vec3 portHole;
uniform float moonRadius,padTop,endWidth;
uniform vec4 view[3],detail[3];
float clearSensor=1.;
// INSERT_PLATE
vec2 pointAt(vec2 p,int i){
 vec4 v=view[i];float tilt=detail[i].x;
 return v.xy+turn(v.w)*p*v.z*vec2(1.,1.+tilt*.087)/(1.+p.y*tilt*.79-p.x*tilt*.1);
}
float soft(float a,float b,float t){
 float u=clamp((t-a)/(b-a),0.,1.);return u*u*u*(10.+u*(6.*u-15.));
}
float cellRadius(float n,float t){
 float lastRadius=moonRadius*endWidth/dim.x;
 float tracing=mix(.133,lastRadius,ss(7.,12.,n));
 if(n==0.)tracing=mix(.722*portHole.z/2560.,tracing,soft(1.,28.,t));
 return tracing;
}
vec2 originAt(vec2 uv,float n,float t){
 vec2 axis=filmAnchor*ss(7.,12.,n);
 return moonPixel+((uv-.5)*vec2(1.,-1.)-axis)*moonRadius/cellRadius(n,t);
}
float densityAt(vec2 origin,float n,float top,float lod,float variation){
 float phase=(top>.5&&n>1.5)?(n<2.5?.091:n<3.5?.235:.571):0.;
 float sunRadius=moonRadius/1.079;
 vec2 offset=beadAxis*phase;
 vec2 spot=origin+offset*sunRadius;
 vec2 rel=(spot-moonPixel)/sunRadius;
 float g=length(rel)-1.079;
 float L=gray(plate(spot,lod));
 float inner=.024+.046*pow(max(L,0.),.76)+max(L-.19,0.)*.174;
 float aa=max(.0026,.83*exp2(lod)/sunRadius);
 float density=mix(inner,.945*pow(max(.00001,L),.657),ss(-1.48*aa,.70*aa,g));
 float trans=pow(clamp(density,0.,.996),1.6);
 float exposure=.18*trans/max(.001,1.-trans);
 if(phase>0.){
   vec2 p=rel-offset;
   float face=ss(-aa,aa,g)*(1.-ss(1.-aa,1.+aa,length(p)));
   float contact=ss(.05,.112,phase);
   vec2 dr=p-beadAxis;
   float scatter=exp(-length(dr)*5.0);
   float spill=exp(-abs(dr.y)*58.-abs(dr.x)*2.6)*contact;
   exposure=exposure*(1.-contact*.816)+.88*(face*9.+(.61*scatter+.20*spill)*contact+phase*.13);
 }
 float x=exposure*variation;
 return pow(x/(x+.18),.625);
}
float travelExposure(vec2 uv,float n,float top,float t,float variation,vec2 delta,float width,float zblur){
 float projected=length(delta)*dim.x/width;
 float scale=moonRadius/cellRadius(n,t);
 float mip=max(.01,log2(width*scale/dim.x))+.095+zblur*2.13;
 vec2 origin=originAt(uv,n,t);
 float dist=length(origin-moonPixel)/moonRadius;
 int parts=(abs(dist-1.)<.58 || (top>.5&&n>1.5&&dist<2.))?
     (projected>4.?5:projected>1.5?3:1):1;
 float energy=0.;
 for(int j=0;j<parts;j++){
   float k=(float(j)+.5)/float(parts)-.5;
   energy+=densityAt(origin+delta*vec2(1.,-1.)*k*scale,n,top,mip,variation);
 }
 return energy/float(parts);
}
float bell(float z,float fall){float q=z/fall;return exp(-q*q);}
vec3 portSurround(vec2 offset,float t){
 // Defocused metal outside the iris. The old roof frame is measured on CPU,
 // never bound or copied into the new carrier.
 float r=length(offset);
 float outRing=ss(340.,380.,r);
 vec3 base=mix(vec3(.057,.078,.128),vec3(.164,.239,.415),outRing);
 float screw=mod(atan(offset.y,offset.x)+.312,6.2831853/12.)-6.2831853/24.;
 float dark=.31*bell(r-391.,14.)+.23*bell(r-442.,11.)+.43*bell(r-646.,13.);
 dark+=.35*bell(r-571.,26.)*bell(screw,.043);
 base*=1.-dark;
 base+=vec3(.024,.029,.040)*bell(r-423.,11.)*clamp(.4-dot(offset,vec2(.0008,.0012)),0.,1.);
 return base*(1.-.105*ss(640.,1520.,r));
}
vec3 entryOptics(vec3 emulsion,vec2 uv,vec2 p,float t){
 vec2 off=p*2560.+vec2(1280.,536.)-portHole.xy;
 float fringe=length(off);
 float aperture=portHole.z+82.+1340.*soft(.0,9.,t);
 vec2 probe=originAt(uv,0.,t);
 float z=(length(probe-moonPixel)/moonRadius-1.)*portHole.z;
 float luma=gray(plate(probe,.32));
 float meanL=textureLod(radial,vec2(clamp((z+8.5)/128.,0.,1.),.5),0.).r;
 float spokes=clamp((.112+luma)/(.112+meanL),.24,2.09);
 float sliver=ss(-1.03,1.03,z)*.481*exp(-max(.0,z)/14.9);
 vec3 moon=vec3(.054,.076,.132)+vec3(1.,.997,.978)*sliver*spokes;
 // Preserve the measured limb's bead: diffract locally about the new
 // Camera03 contact axis, driven by the source highlight, not a screen sprite.
 vec2 nearContact=(probe-moonPixel)/moonRadius-beadAxis;
 float spike=bell(length(nearContact),.071)*ss(.27,.84,luma);
 moon+=vec3(.515,.526,.527)*spike;
 moon+=vec3(.035,.042,.046)*max(luma-.58,.0)*ss(-6.,-1.,z);
 vec3 print=mix(moon,emulsion,ss(3.,21.5,t));
 float reveal=1.-ss(aperture-21.,aperture+23.,fringe);
 return mix(portSurround(off,t),print,reveal);
}
