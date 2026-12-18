#version 430
uniform sampler2D stick,grain,stamp;
uniform float tick;
uniform vec2 dim;
in vec2 U;out vec4 color;
float ss(float a,float b,float t){return smoothstep(a,b,t);}
float h(vec2 p){return fract(52.982*(fract(.06711056*p.x+.00583715*p.y)));}
mat2 turn(float a){return mat2(cos(a),sin(a),-sin(a),cos(a));}
float box(vec2 p,vec2 b,float r){vec2 q=abs(p)-b+r;return length(max(q,0.))+min(max(q.x,q.y),0.)-r;}
float gray(vec3 v){return dot(v,vec3(.239,.667,.094));}
float ink(float x){return max(.0,min(1.,x));}
// Sensor units in this shader match the low-sample raster; the geometry report
// multiplies by 2560 / width. Every solar texel comes from the 04 head + wide.
uniform sampler2D airFrame,airWide,radial;
uniform vec2 moonPixel,filmAnchor,beadAxis;
uniform vec3 portHole;
uniform float moonRadius,padTop,endWidth;
uniform vec4 view[3],detail[3];
float clearSensor=1.;
vec3 plate(vec2 pixel, float mip) {
    vec2 size = vec2(textureSize(airWide,0));
    vec2 v = pixel + vec2(0.,padTop);
    vec2 center = moonPixel + vec2(0.,padTop);
    vec2 ray = v - center;
    // Extend only thin outer-sky margins when a strip gate exceeds the sensor.
    // Use the same angular ray and decay to the surrounding dark-sky colour;
    // the extension never reaches the Moon or the final live aperture.
    vec2 ratios = mix(ray/(-center+2.),ray/(size-center-2.),step(vec2(0.),ray));
    float k=max(max(ratios.x,ratios.y),1.);
    vec2 coord = (center + ray/k)/size;
    vec3 wide = textureLod(airWide,coord,mip).rgb;
    if(k>1.){
        vec3 floorSky=mix(wide,vec3(gray(wide)*vec3(.83,.97,1.18)),.48)*.845;
        wide = floorSky + (wide - floorSky)*exp(-2.57*(k-1.));
    }
    // Match to exactly the display-referred RGB of the incoming frame. No ACES or
    // gamma is applied again. F1440's off-sensor image is used for matting only.
    vec2 margin=min(pixel,dim-pixel);
    float inset=ss(-8.,0.,min(margin.x,margin.y));
    vec3 primary=textureLod(airFrame,pixel/dim,mip).rgb;
    return mix(wide,primary,inset);
}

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
 vec2 sensor=(uv-.5)*vec2(1.,-1.)-axis;
 return moonPixel+sensor*moonRadius/cellRadius(n,t);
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

 vec2 metal=offset+portHole.xy-vec2(1280.,536.);
 float r=length(metal);float a=atan(metal.y,metal.x);
 vec3 steel=vec3(.145,.212,.383)+vec3(.013,.018,.024)*ss(453.,474.,r);
 steel+=vec3(.017,.021,.029)*cos(a+2.03)*.53;
 float screw=mod(a+.325,6.2831853/12.)-6.2831853/24.;
 float inset=length(vec2(r-571.,screw*571.));
 float dimmer=.22*bell(r-381.,12.)+.166*bell(r-442.,11.)+.302*bell(r-645.,15.);
 dimmer+=.263*bell(inset-15.,17.);
 vec3 base=steel*(1.-dimmer)+vec3(.115,.113,.098)*bell(r-429.,11.)*pow(max(0.,cos(a+2.08)),10.);
 base=mix(vec3(.057,.077,.127)*(1.-.20*bell(r-342.,12.)),base,ss(346.,371.,r));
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

 // 4 broad Fourier modes fitted to F1202 annular brightness; no old texels,
 // no image transplant. The field naturally opens into the F1440 exposure.
 float ang=atan(off.y,off.x);
 float c=cos(ang),s=sin(ang);
 float envelope=1.-.3589*c+.2039*s-.323*cos(2.*ang)-.166*sin(2.*ang)
     +.0333*cos(3.*ang)+.0434*sin(3.*ang)+.0201*cos(4.*ang)-.0898*sin(4.*ang);
 float nearWeight=1.-soft(0.,11.,t);
 float rollGain=mix(1.,clamp(envelope,.32,1.67),nearWeight);
 float baseContour=.92*exp(-max(.0,z)/14.9)+.08*exp(-max(.0,z)/32.);
 float sliver=ss(-1.03,1.03,z)*.479*baseContour;
 vec3 moon=vec3(.054,.076,.132)+vec3(1.,.997,.978)*sliver*spokes*rollGain;
 // Only the original, sampled contact contributes. Damp the high frequency
 // hotspot as the filter opens and hand it back at the live camera angle.
 vec2 nearContact=(probe-moonPixel)/moonRadius-beadAxis;
 float direct=bell(length(nearContact),.077)*ss(.24,.81,luma);
 float hot=(1.-ss(.4,5.6,t))+.88*ss(6.,11.,t);
 moon+=vec3(.597,.612,.613)*direct*hot;
 moon+=vec3(.035,.042,.046)*max(luma-.58,.0)*ss(-6.,-1.,z);
 vec3 print=mix(moon,emulsion,ss(3.,21.5,t));
 float reveal=1.-ss(aperture-21.,aperture+23.,fringe);
 return mix(portSurround(off,t),print,reveal);
}


// Integrate the continuous arc between the same three low-rate shutter poses.
// Subdivide only during fast travel to avoid printing the letters three times.
vec4 atTime(vec4 a,vec4 b,vec4 c,float u){
 return b+.5*u*(c-a+u*(a+c-2.*b));
}

vec3 screen(vec2 p,float tau){
 vec4 move=atTime(view[0],view[1],view[2],tau);
 vec4 acc=atTime(detail[0],detail[1],detail[2],tau);
 float x=move.x,y=move.y,width=move.z,ang=move.w;
 float tilt=acc.x,tight=acc.y,t=acc.z;
 float d=1.+p.y*tilt*.79-p.x*tilt*.1;
 vec2 q=vec2(x,y)+turn(ang)*p*width*vec2(1.,1.+tilt*.087)/d;
 vec2 ref=q;
 float rib=textureLod(grain,q*vec2(.039,.35),2.7).r;
 float spec=exp(-pow(abs(q.x+q.y*1.46-2.4)*.69,2.0));
 float soft=textureLod(grain,q*vec2(.22,.26),2.4).r;
 float fibre=textureLod(grain,q*vec2(.29,.31),0.).r;
 vec3 lamp=vec3(.97,.881,.721)*(.66+.20*soft+.061*spec+.143*rib+.086*fibre);
 float ledge=exp(-abs(abs(q.y)-.997)*57.);
 lamp*=vec3(.991,.979,.958)*(1.-.241*ledge);
 lamp*=.91+.073*sin(q.x*.83+q.y*.3)+.054*cos(q.x*.76);
 float wobble=.013*sin(q.x*1.5);
 float top=step(q.y,.0);
 float rawY=mix(.444,-.444,top);

 q.y+=mix(.0043*(q.x-.5)+wobble,-.012*(q.x-.5)-.002,top)*(1.-tight);
 q.y-=rawY;
 float curl=top*ss(4.37,5.15,q.x);q.x+=curl*curl*.041;
 q.y+=curl*curl*.115;
 float left=-.89;
 float right=mix(13.89,5.015,top)-q.y*.047*top;
 float bound=max(max(left-q.x,q.x-right),abs(q.y)-.396);
 float px=max(.00015,width/dim.x);
 float surface=1.-ss(-px,px,bound);
 float stripShadow=exp(-max(.0,bound)*(36.-23.*curl))*(.33+.154*curl);
 vec3 bg=lamp*(1.-stripShadow);
 float reg=ref.x-2.51-.021*ref.y-.0022*cos(27.*ref.y)-.0027*(fibre-.5);
 float pencil=(1.-ss(.0045,.008,abs(reg)))*(1.-ss(.213,.222,abs(ref.y)));
 float needle=1.-ss(.002,.006,abs(abs(ref.y)+.003*sin(120.*reg)+abs(reg)*.108-.203));
 needle*=1.-ss(.034,.043,abs(reg));
 float red=min(1.,max(needle,pencil))*(.58+.34*fibre);
 vec3 oxide=vec3(.646,.196,.087);
 if(tick>=225. && surface<.999)clearSensor=0.;
 if(surface<.0001)return mix(bg,oxide,red);
 float dist=abs(q.y);
 float n=floor(q.x);vec2 fp=vec2(fract(q.x)-.5,q.y);
 float nd=h(vec2(n+3.52,top+3.));
 float dy=(nd-.5)*.025*(1.-tight);
 vec2 uv=turn(.205*(nd-.5)*(1.-tight))*vec2(fp.x-dy*.64,fp.y+dy);
 uv=(uv*(1.+.125*(nd-.5)*(1.-tight)))*vec2(1.,-1.)+.5;
 float dev=mod(q.x,.125)-.0625;
 float hbox=box(vec2(dev,dist-.350),vec2(.0286,.0202),.0046);
 float holes=1.-ss(-px,px,hbox);
 vec3 base=vec3(.061,.037,.029)+vec3(.026,.013,.007)*soft;
 float number=textureLod(stamp,vec2((n+ink((fp.x+.455)*5.7))/16.,ink((fp.y+.325)*34.)),max(.55,log2(256.*width*34./dim.x)-.27)).r;
 base+=vec3(.89,.47,.17)*number*.81;
 float gate=1.-ss(-px,px,box(fp,vec2(.4835,.292),.011));
 float zblur=abs(p.y-.018+.19*p.x)*ss(2.,57.,t)*(1.-tight);
 float lod=max(.01,log2(width*2048./dim.x))+.14+zblur*2.4;

 float var=.56+.83*nd;
 vec2 delta=turn(.205*(nd-.5)*(1.-tight))*(pointAt(p,2)-pointAt(p,0))*.5;
 delta*=vec2(1.,-1.)*(1.+.125*(nd-.5)*(1.-tight))*(tick>23.&&tick<219.?.25:1.);
 float emul=travelExposure(uv,n,top,t,var,delta,width,zblur);
 emul*=1.-.62*dot(fp,fp);
 float scratch=.072*(fibre-.5)+.016*(soft-.5);
 vec3 frame=vec3(.031,.030,.032)+vec3(.97,.935,.84)*(emul+scratch);
 frame*=vec3(1.,1.,1.)*mix(.99, .90,top);

 // Ground stages: source magnetosphere and bead jointly define the egress,
 // including the short reel's rising veiling glare. Never a fixed hotspot.
 if(top>.5&&n>1.5){
   float phase=n<2.5?.091:n<3.5?.235:.571;
   vec2 contact=beadAxis*.128;
   vec2 delta=vec2(uv.x-.5,.5-uv.y)-contact;
   float scatter=exp(-length(delta)*6.);
   frame+=vec3(1.,.942,.853)*(phase*(.54+.31*scatter));
 }
 float edgeBurn=exp(-abs(fp.x-.472)*79.)*(.88+.116*fibre);
 frame+=vec3(.033,.015,.005)*edgeBurn;
 frame+=vec3(1.,.51,.23)*.046*pow(max(.0,abs(fp.y)*3.52),12.);
 frame+=vec3(.037,.034,.033)*smoothstep(.406,.51,abs(fp.x));
 
 base=mix(base,frame,gate*step(.0,n));
 base+=vec3(.034,.034,.036)*(spec+.15*rib+.18*soft);
 base+=vec3(.064,.031,.029)*curl*curl;
 base+=vec3(.104,.104,.097)*exp(-abs(bound)*391.);
 base*=.985+.026*fibre;
 base=mix(base,lamp*(.90+.075*rib),holes);
 vec2 lp=turn(mix(.014,-.023,top))*(q-vec2(-.39,.0));
 float tape=box(lp,vec2(.504,.215),.006);
 tape+=.008*(fibre-.5);
 if(tape<.035){
  float tint=textureLod(stick,vec2(lp.x+.5,(lp.y/.425+.5)*.5+(1.-top)*.5),max(0.,lod-.7)).r;
  vec3 slip=vec3(.938,.82,.654)*(.871+.152*soft+.089*(fibre-.5));
  slip=mix(slip,vec3(.082,.061,.068),ink(tint*1.22));
  base*=1.-.37*exp(-max(.0,tape)*100.);
  base=mix(base,slip,1.-ss(-px,px,tape));
 }

 if(tick>=225. && (n!=12. || top>.5 || holes>0. || gate<.999 || tape<px))clearSensor=0.;
 vec3 col=mix(mix(bg,base,surface),oxide,red);
 if(t>206. && n==12. && top<.5){
   vec2 pixel=moonPixel+(fp-filmAnchor)*dim.x/endWidth;
   vec3 live=plate(pixel,0.);
   col=mix(col,live,ss(206.,234.5,t)*gate);
 }
 if(t<22.)col=entryOptics(col,uv,p,t);
 return col;
}
void main(){
 vec2 p=(vec2(U.x,1.-U.y)-.5)*vec2(1.,dim.y/dim.x);
 vec3 col=vec3(0.);

 // Near-static glass/plate joins retain the full-grade optical quantization;
 // stop re-antialiasing the already Lanczos-filtered physical camera raster.
 bool live=tick>=234.5;
 int bins=tick>23.&&tick<219.?17:7;
 int nsp=live?1:4;
 const vec2 grid[4]=vec2[4](vec2(-.28,-.09),vec2(.09,-.28),vec2(.28,.09),vec2(-.09,.28));
 for(int i=0;i<bins;++i){
   float tau=2.*(float(i)+.5)/float(bins)-1.;
   for(int j=0;j<nsp;++j)col+=screen(p+(nsp<2?vec2(0.):grid[j]/dim.x),tau);
 }
 col/=float(bins*nsp);
 float vig=max(0.,1.-2.22*dot(p,p));
 col*=mix(1.,.66+.34*vig,ss(4.,23.,tick)*(1.-ss(206.,234.5,tick)));
 float grainy=h(gl_FragCoord.xy+tick*vec2(35.,63.))+h(gl_FragCoord.yx+tick*vec2(84.,9.))-1.;
 col+=vec3(mix(.009,.019,ss(2.,19.,tick))*(1.-ss(209.,235.,tick)))*grainy;
 color=vec4(col,clearSensor);
}