// B portal. Real local-coordinate bore-plane intersections, a weak
// curved 3.1 mm crown shell and an independent far-field register.
// No iris, lettering, mirror picture, black curtain or port alpha wipe.
layout(rgba32f,binding=5) uniform image2D portSamples;
uniform sampler2D B2Head,B2Wide,emulsion1205;
uniform vec3 locX,locY;
uniform vec4 portField;        // registered image centre in GL pixels, radius, actual frame
uniform vec2 srcMoon,wideMoon,emulsionMoon; // GL pixel centres, Y up
uniform float sourceRadius,overscanRadius,emulsionRadius;
vec3 portalSky(vec2 angle,float mip){
 vec2 headSize=vec2(textureSize(B2Head,0));
 vec2 wideSize=vec2(textureSize(B2Wide,0));
 vec2 pixel=srcMoon+sourceRadius*angle;
 vec2 skyPixel=wideMoon+overscanRadius*angle;
 vec2 fence=clamp(skyPixel,vec2(2.),wideSize-2.);
 float over=length(skyPixel-fence)/(wideSize.x*300./1280.);
 vec3 wide=textureLod(B2Wide,fence/wideSize,mip).rgb*exp(-.45*over);
 vec2 border=min(pixel,headSize-pixel);
 float main=smoothstep(-headSize.x*6./1280.,0.,min(border.x,border.y));
 return mix(wide,textureLod(B2Head,pixel/headSize,mip).rgb,main);
}
vec3 clearRoofSky(vec3 p,vec3 d,float cone,bool countSource){
 vec3 b=sky(d,cone)*mix(vec3(.85,.98,1.20),vec3(.93,1.09,1.35),smoothstep(-.18,.27,d.z));
 if(d.z<=.23)return b;
 return (mix(vec3(.010,.021,.044),vec3(.024,.049,.106),smoothstep(-.06,.65,d.z))+
          vec3(.24,.179,.122)*exp(-abs(d.z+.10)*10.))*vec3(1.,1.21,1.62);
}
vec3 portalGrazing(vec3 d,vec3 n,vec3 p,float r,bool lip){
 // Black microbead-blasted aluminium, barely luminous on the upper land.
 // Gradients depend on the actual surface normal and reflected ray.
 vec3 v=-d;
 vec3 key=normalize(vec3(-.22,.69,.69)), warm=normalize(vec3(.31,-.21,.926));
 float nd=max(0.,dot(n,key)), nv=abs(dot(n,v));
 vec3 h=normalize(v+key);
 float nh=clamp(dot(n,h),.0,1.);
 float rough=lip?.40:.52;
 float a2=rough*rough*rough*rough;float q=1.+nh*nh*(a2-1.);
 float D=a2/max(1.e-4,PI*q*q);
 float f=.05+.43*pow(1.-clamp(dot(h,v),0.,1.),5.);
 float asp=atan(p.y,p.x);
 float seed=sin(p.x*12.71+sin(p.y*23.4)*13.2+sin(asp*32.2));
 float fine=.966+.034*seed;
 vec3 ink=vec3(.0061,.0101,.0196)*fine;
 vec3 diffuse=ink*(.090+.215*nd+.055*max(.0,dot(n,warm)));
 vec3 sheen=min(.020,D*f*nd*.017)*vec3(.56,.77,1.15);
 return (diffuse+sheen)*(lip?1.:.47);
}
vec3 planeMm(vec3 a,vec3 b,float z){return a+b*((z-a.z)/b.z);}
vec3 sphereMm(vec3 a,vec3 b,float z,float R,out vec3 n){
 vec3 centre=vec3(0.,0.,z-R);
 vec3 v=a-centre;
 float k=dot(b,v);
 float t=-k-sqrt(max(.0,R*R-dot(v,v)+k*k));
 vec3 P=a+b*t;
 n=normalize(P-centre);
 return P;
}
vec2 slopes(vec3 d){return d.xy/max(.18,-d.z);}
vec3 latentAt(vec2 v,vec2 angular,float lod,float f){
 // Same B2 exposure photographed by the native emulsion renderer. Overscan
 // only outside the image gate comes directly from B2 wide, not a second sky.
 vec2 dims0=vec2(textureSize(emulsion1205,0));
 vec2 z=min(v,dims0-v);
 float main=smoothstep(-12.*dims0.x/1280.,4.*dims0.x/1280.,min(z.x,z.y));
 vec3 raw=portalSky(angular,lod*.72);
 float y=dot(raw,vec3(.239,.667,.094));
 float edgeAA=max(.0026,.83*exp2(lod)/sourceRadius);
 float g=length(angular)-1.;
 float base=.024+.046*pow(max(y,0.),.76)+.174*max(y-.19,0.);
 float contrast=mix(base,.945*pow(max(1.e-5,y),.657),smoothstep(-1.48*edgeAA,.7*edgeAA,g));
 vec3 open=vec3(.031,.030,.032)+vec3(.97,.935,.84)*contrast*.87;
 vec3 positive=textureLod(emulsion1205,v/dims0,lod).rgb;
 vec3 display=mix(open,positive,main);
 // The same registration is used for every ray. The cooler direct view
 // and late emulsion differ in transmission/colour only, not alpha timing.
 float optical=1.-smoothstep(1195.,1204.,f);
 // Match one ray through the live corona and film-density response. Gain is
 // multiplicative: no parallel image layer or screen-opacity reveal.
 vec3 live=clamp(raw*vec3(.93,1.01,1.10)+vec3(.0,.002,.009),0.,.985);
 vec3 transfer=clamp((live+.00048)/(display+.00048),vec3(.075),vec3(3.8));
 display*=pow(transfer,vec3(.97*optical));
 return min(display,vec3(.99));
}
vec3 traversePortal(vec3 p,vec3 d,vec2 px,bool eye,out vec4 optical){
 mat3 local=transpose(mat3(locX,locY,normalize(axisN)));
 vec3 hit=local*(p-apertureCentre)*1000.;
 vec3 w=local*d;
 optical=vec4(0.);
 if(w.z>-.15)return vec3(.00047,.00083,.00156);
 vec3 o=hit;
 float primary=eye?1.:0.;
 float f=portField.w;
 // Photography focus rides away from the front land. Integrate finite
 // entrance-pupil rays only on the bore geometry; far-field stays focused.
 vec2 s=pair2(23u);
 float apert=primary*mix(.12,.60,smoothstep(1180.,1200.,f));
 o.xy+=apert*sqrt(s.x)*vec2(cos(s.y*TAU),sin(s.y*TAU));
 vec3 outer=planeMm(o,w,1.10);
 float r=length(outer.xy);
 vec3 nR=vec3(outer.xy/max(.01,r),0.);
 if(r>55.4) {
  float bevel=1.-smoothstep(55.4,58.7,r);
  vec3 norm=normalize(vec3(0.,0.,1.)-nR*.85*bevel);
  return portalGrazing(w,norm,outer,r,true)*(.78+.22*smoothstep(57.,58.5,r));
 }
 vec3 n1,n2;
 vec3 front=sphereMm(planeMm(o,w,7.0),w,2.45,281.,n1);
 float ca=clamp(-dot(w,n1),.0,1.);
 vec3 w1=refract(w,n1,1./1.48);
 if(w1.z>-.15)return portalGrazing(w,-nR,outer,r,false);
 vec3 back=sphereMm(front+.006*w1,w1,-.68,274.,n2);
 vec3 w2=refract(w1,n2,1.48);
 if(w2.z>-.16)return portalGrazing(w,-nR,outer,r,false);
 // Deep narrow bore; taper and same-axis exit opening test occlusion.
 // There is no opaque surface carrying the eclipse; sightline exits it.
 vec3 turn1=planeMm(back,w2,-9.0);
 vec3 end=planeMm(back,w2,-19.8);
 float r1=length(turn1.xy),r2=length(end.xy);
 float loss=max(r1-53.6,r2-51.65);
 if(loss>=0.){
  vec3 wall=r2>r1-1.95?end:turn1;
  vec3 inset=normalize(vec3(-normalize(wall.xy),.31));
  vec3 dark=portalGrazing(w2,inset,wall,max(r1,r2),false);
  return dark*(.54+.46*exp(-loss*.43));
 }
 vec3 refl=reflect(w,n1);
 float r0=.0034+.079*pow(1.-ca,5.);
 float flint=.0019+.041*pow(1.-clamp(abs(dot(n2,w1)),0.,1.),5.);
 float softFrost=primary*(1.-smoothstep(1196.,1204.,f));
 vec3 tint=vec3(.56,.89,.78)*(.092*max(.0,refl.y+.19)+.22*exp(-dot(refl.xy-vec2(-.15,.07),refl.xy-vec2(-.15,.07))*13.));
 tint+=vec3(.72,.52,.96)*(.072*max(.0,-refl.x+.09));
 // Convert the small physical angular perturbation of the crown shell
 // into the camera's own basis. Unit magnification runs at the end of the bore.
 vec2 aberr=slopes(w2)-slopes(w);
 vec3 error=transpose(local)*vec3(aberr,0.);
 vec2 shift=vec2(dot(error,right),dot(error,up))*dim.x/(2.*scale);
 shift*=.34*(1.-smoothstep(1198.,1204.,f));
 vec2 ang=(px+shift-portField.xy)/max(.45,portField.z);
 vec2 neg=emulsionMoon+ang*emulsionRadius;
 float lod=max(0.,log2(emulsionRadius/max(2.4,portField.z)));
 vec3 img=latentAt(neg,ang,lod,f);
 // Reverse-GGX glass close to face: opening edges go dark from optical
 // pupil clipping, not a screen-space iris. Keep lamp reflections tiny.
 float vig=smoothstep(0.,1.,clamp((-loss)/8.6,0.,1.));
 float tau= (1.-r0)*(1.-flint)*exp(-clamp(length(back-front),0.,12.)*.0037);
 float v=mix(.095,1.,pow(vig,.74));
 float trans=mix(mix(.0,v*tau,smoothstep(1147.,1172.,f)),1.,smoothstep(1197.,1204.,f));
 vec3 observed=pow(max(img,vec3(0.)),vec3(2.2))*trans+tint*(r0+flint)*softFrost*.21;
 if(eye) {
  optical=vec4(observed,1.);
  return vec3(0.);
 }
 return vec3(.0009,.0012,.0017)+observed*.016;
}
