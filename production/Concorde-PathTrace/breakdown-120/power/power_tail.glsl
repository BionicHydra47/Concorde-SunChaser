 // Motion study key shape. The exposure follows the traveling soft box across the core.
 float crossfade=smoothstep(78.,112.,clock_)*(1.-smoothstep(175.,198.,clock_));
 float strip=exp(-sq((p.x+8.50+clock_*.031)*.83));
 float macro=1.-smoothstep(50.,64.,clock_);
 float rim=pow(1.-abs(dot(V,N)),3.);
 float front=max(0.,dot(N,normalize(vec3(1.,-.08,.3))));
 base+=vec3(.41,.58,.94)*(.085+.2*strip)*rim*met*op;
 base+=vec3(.27,.48,.82)*(.062+.12*strip)*front*met*(.19+.81*op);
 base*=.78+.14*op+.32*strip+.18*macro;
 if(id>=17 && id<=30){
   int stage=(id-17)%7;
   bool low=id<24;
   vec3 tint=low?vec3(.33,.65,1.):vec3(1.,.494,.21);
   float a=atan(local.z,local.y);
   float rad=length(local.yz);
   float hub=1.-smoothstep(.23,.32,rad);
   float band=1.-smoothstep(.01,.015,abs(rad-.146));
   float mark=(1.-smoothstep(.10,.151,abs(sin(a-.13*float(stage)))))*hub;
   float satin=.019+.10*max(N.z,0.)*op;
   base=mix(base,base*(.55+1.04*tint)+satin*tint,crossfade*.64);
   base+=tint*(.046+mark*.84+.23*band)*crossfade;
   float rEdge=.586-float(id-17)*.0115;
   float shoulder=smoothstep(.845,.95,rad/rEdge);
   float phaseLine=smoothstep(.978,.999,cos(a-.64-.05*float(stage)));
   float singleTip=smoothstep(.984,.993,cos(2.*a-.27));
   float marker=shoulder*max(phaseLine,singleTip*.52);
   base+=vec3(1.,.79,.58)*marker*.56+vec3(.82,.88,1.)*.28*marker*crossfade;
   // narrow rush of reflected light when the compressor case peels back
   base+=vec3(1.,.88,.73)*.31*exp(-sq((p.x+11.64+(clock_-72.)*.13)*2.65))*(.08+abs(N.z))*op;
 }
 if(id>=8 && id<=11){
   bool low=id<=9;
   vec3 tint=low?vec3(.10,.48,1.):vec3(1.,.25,.044);
   float a=atan(local.z,local.y);
   float w=low?.066:.083;
   float stripe=(1.-smoothstep(w*1.4,w*1.4+.019,abs(sin(a*2.+(low?.37:1.1)))));
   float dash=1.-smoothstep(.007,.0085,abs(fract(local.x*8.)-.5)*.125);
   float mask=smoothstep(.021,.095,abs(sin(a*2.+(low?.37:1.1))));
   float edge=smoothstep(.938,.951,abs(sin(a)));
   base=.57*base+.08*tint+(.012+.067*edge)*vec3(.6,.78,.93);
   base+=crossfade*((.48+.20*dash)*stripe*(tint*.65+.56)+dash*.094*mask*tint);
 }
 if(id>=63 && id<=72)base*=vec3(.83,.81,.75);
 // Dark metallic rear ramps are a warm optical glow cue, not real thermal data.
 if(id==0 || id==77 || id==1){
   vec2 q=vec2(local.y-.006,local.z-.012);
   float radius=length(q);
   float fire=smoothstep(207.,236.,clock_);
   float blaze=smoothstep(221.,242.,clock_);
   float phi=atan(q.y,q.x);
   float interior=(1.-smoothstep(.548,.659,radius))*smoothstep(-20.15,-19.43,local.x);
   float ray=.64+.36*sq(cos(phi*15.0+.56*radius+.27*noise(vec3(q*5.6, clock_*.05))));
   float circ=smoothstep(.066,.49,radius)*(1.-smoothstep(.5,.67,radius));
   float swirl=.31*noise(vec3(q*4.,clock_*.069))+.11*noise(vec3(q*15.,clock_*.044));
   float falloff=.44+ray*.52+.3*swirl;
   base+=vec3(.27,.044,.006)*fire*interior*(.19+1.55*circ)*falloff;
   base+=vec3(1.11,.158,.028)*blaze*interior*(.043+1.46*circ)*falloff;
   base+=vec3(.29,.042,.012)*blaze*smoothstep(.18,.49,radius)*(1.-smoothstep(.5,.68,radius))*smoothstep(-20.13,-19.70,local.x)*ray;
   base+=vec3(.14,.036,.005)*fire*pow(1.-abs(dot(V,N)),2.);
 }
 outputColor=vec4(clamp(base,0.,10.),1.);
}
