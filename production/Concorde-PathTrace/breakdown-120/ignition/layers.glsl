// U is the actual camera pixel. Emitters, depth-limited gas, heat displacement,
// bloom and photographic curve share one camera sample.
uniform sampler2D design;
vec3 response(vec3 x) {
 vec2 d=U-.5;
 x*=1.07*(1.-.89*dot(d,d));
 vec3 z=max(x,vec3(0.));
 z=(z*(2.51*z+.03))/(z*(2.43*z+.59)+.14);
 float y=dot(z,vec3(.2126,.7152,.0722));z=mix(vec3(y),z,.88);
 z=pow(max(z,vec3(0.)),vec3(1./2.28));
 return mix(vec3(.022,.029,.041),vec3(1.0,.985,.967),z);
}
float lead(float start,float end) {
 float t=clamp((float(tick)-start)/(end-start),0.,1.);
 t=mix(t,t*t*(3.-2.*t),.68);
 return mix(-.20,1.20,t);
}
float pass(float line,float x) {return smoothstep(-.006,.006,line-x);}
float pen(float line,float x){return 1.-smoothstep(.00046,.00111,abs(line-x));}
void main(){
 vec3 ray=normalize(fw+scale*(2.*U.x-1.)*right+scale*(2.*U.y-1.)*(dim.y/dim.x)*up);
 vec2 delta;
 vec3 glow=exhaust(cam,ray,delta);
 vec2 uv=clamp(U+delta/vec2(2560,1072),vec2(.52)/dim,vec2(1.)-vec2(.52)/dim);
 vec3 x=textureLod(total,uv,0.).rgb;
 vec3 bloom=vec3(0.);
 for(int i=0;i<9;i++){
  float a=6.283*float(i)/9.;vec2 s=vec2(cos(a),sin(a));
  vec3 fine=textureLod(total,uv+s*4./vec2(2560,1072),0.).rgb;
  vec3 far=textureLod(total,uv+s*19./vec2(2560,1072),0.).rgb;
  bloom+=.045*max(vec3(.0),min(fine,vec3(5.0))-vec3(1.7))+.036*max(vec3(.0),min(far,vec3(5.0))-vec3(1.7));
 }
 vec3 matte=textureLod(design,U,0.).rgb;
 vec3 raw=textureLod(total,U,0.).rgb;
 vec3 lit=response(raw);
 vec3 combined=response(x+bloom*.19+glow);
 // Exaggerate the lens displacement only in the reveal. Display the same
 // depth-clipped emission in false colour over the cold liner, and bend the
 // regular sampling lattice with this frame's optical displacement values.
 vec2 studyDelta;
 vec3 studyGlow=studyGas(cam,ray,studyDelta);
 vec2 field=U*vec2(2560.,1072.)+studyDelta*6.;
 vec2 q=abs(fract(field/70.+.5)-.5)*70.;
 float grid=1.-smoothstep(.16,1.48,min(q.x,q.y));
 vec3 gas=.48*matte;
 float rad=dot(studyGlow,vec3(.8,.18,.02));
 float warm=smoothstep(.018,.105,rad);
 float mid=smoothstep(.108,.29,rad);
 float crest=smoothstep(.26,.47,rad);
 vec3 isoline=mix(vec3(.020,.033,.058),vec3(.334,.051,.023),warm);
 isoline=mix(isoline,vec3(.838,.317,.027),mid);
 isoline=mix(isoline,vec3(1.,.79,.497),crest);
 gas+=isoline;
 gas=mix(gas,vec3(.91,.949,1.),grid*(.25+.43*smoothstep(.41,3.1,length(studyDelta))));
 gas+=.19*matte;
 float pos=U.x-.214*(U.y-.5);
 float reveal=lead(15.,57.);
 float gasIn=lead(69.,105.);
 float cameraIn=lead(95.,126.);
 vec3 z=mix(matte,lit,pass(reveal,pos));
 z=mix(z,gas,pass(gasIn,pos));
 z=mix(z,combined,pass(cameraIn,pos));
 vec3 guide=vec3(1.,.565,.242);
 z=mix(z,guide,max(pen(reveal,pos),pen(gasIn,pos))*.98);
 z=mix(z,vec3(.967,.912,.84),pen(cameraIn,pos)*.86);
 float g=grain(gl_FragCoord.xy+tick*vec2(37.,91.))+grain(gl_FragCoord.yx+tick*vec2(79.,17.))-1.;
 color=vec4(z+g*.014,1.);
}
