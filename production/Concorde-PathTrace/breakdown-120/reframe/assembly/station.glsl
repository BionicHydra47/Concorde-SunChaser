// All metal, paint, environment and ray occlusion from the original D10 rig.
// The opening x-ray uses an independent structural projection at this lens.
void main(){
 float f=frameNo;
 ivec2 p=ivec2(gl_FragCoord.xy);
 lit();
 vec3 color=outputColor.rgb;
 vec4 hit=texelFetch(positionId,p,0);
 if(hit.w<.5){
   outputColor=vec4(mix(table(),color,smoothstep(0.,12.,f)),0.);
   return;
 }
 int id=int(hit.w-.5);int tag=tags[id];
 vec3 N=normalize(texelFetch(refNormal,p,0).xyz);
 vec3 V=normalize(eye-hit.xyz);
 if(dot(N,V)<0.)N=-N;
 if(f<13.){
   float footprint=length(eye-hit.xyz)*2./(viewport.x*focal);
   vec3 e=contours(p,hit,N,footprint);
   float line=max(e.x,max(e.y*.73,e.z*.44));
   float fres=pow(1.-sat(dot(N,V)),2.2);
   vec3 bp=vec3(.005,.014,.025)+traceBlue*(.034+.017*dot(N,sun)+.014*fres);
   bp+=argent*(e.x*.54+line*.273)+color*.012;
   float h=texelFetch(inside,p,0).r;
   if(h>.5){
     int alt=grp[int(h-.5)];
     vec3 stroke=mix(traceBlue,vec3(1.,.388,.077),float(alt==1||alt==7)*.90);
     bp+=stroke*internal(p,h)*(.28+.23*gauss((hit.x+3.)/13.));
   }
   float sweep=(f-1.)*.119-(uv.x+.045*(uv.y-.5)+.041);
   color=mix(bp,color,smoothstep(-.14,.14,sweep));
   color+=bronze*gauss(sweep*25.)*(.061+.26*line);
 }
 if(f>73.){
   float release=1.-smoothstep(246.,257.,f);
   float on=smoothstep(73.,88.,f)*release;
   float solo=smoothstep(116.,139.,f);
   float y=dot(color,vec3(.2126,.7152,.0722));
   float luster=smoothstep(.29,1.05,y);
   float other=tag==1||tag==2||tag==3||tag==6||tag==7?.48:.37;
   float dim=(other+.22*solo)*(1.-.60*luster);
   color*=1.-on*dim;
   if(tag==5){
     int station=id<344?0:(id<354?1:(id<363?2:3));
     float t=f-78.-float(station)*9.25;
     float wave=smoothstep(-3.,3.,t);
     float focus=float(station==1);
     float keep=mix(1.,.10+1.09*focus,solo);
     float scan=gauss(t*.18);
     float angle=.64+.28*max(.0,dot(N,sun))+.35*(1.-sat(dot(N,V)));
     float strength=(.56*wave+.77*scan)*keep+.57*solo*focus;
     vec3 hue=mix(vec3(1.,.188,.027),vec3(1.,.44,.07),.39+.19*focus);
     color+=angle*strength*hue*release;
   }
 }
 outputColor=vec4(color,1.);
}
