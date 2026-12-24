#version 430
uniform sampler2D wood,paper,slip,shot,grain,tag;
uniform vec4 view[3],detail[3];
uniform float tick;
uniform vec2 dim;
in vec2 U;out vec4 color;
float ss(float a,float b,float t){return smoothstep(a,b,t);}
float h(vec2 p){return fract(52.982*(fract(.06711056*p.x+.00583715*p.y)));}
mat2 turn(float a){return mat2(cos(a),sin(a),-sin(a),cos(a));}
float box(vec2 p,vec2 b,float r){vec2 q=abs(p)-b+r;return length(max(q,0.))+min(max(q.x,q.y),0.)-r;}
float gray(vec3 v){return dot(v,vec3(.239,.667,.094));}
float ink(float x){return max(.0,min(1.,x));}


// Integrate the continuous arc between the same three low-rate shutter poses.
// Subdivide only during fast travel to avoid printing the letters three times.
vec4 atTime(vec4 a,vec4 b,vec4 c,float u){
 return b+.5*u*(c-a+u*(a+c-2.*b));
}

vec3 screen(vec2 p,float tau){
 vec4 a0=atTime(view[0],view[1],view[2],tau);
 vec4 b0=atTime(detail[0],detail[1],detail[2],tau);
 float pan=a0.x,dip=a0.y,z=a0.z,bank=a0.w;
 float pull=b0.x,extent=b0.y,center=b0.z,develop=b0.w;
 vec2 q=vec2(pan,dip)+turn(bank)*p*vec2(1.,1.+.014*pull)*z/(1.+p.y*.187*pull-.036*pull*p.x);
 float px=z/dim.x;
 float fibre=textureLod(grain,q*vec2(1.6,1.02),.44).r;
 float broad=textureLod(grain,q*.8,3.4).r;
 float softness=.04+max(0.,log2(z*3560./dim.x));
 vec2 bg=q*vec2(.82,1.953)+vec2(.5,.5);
 vec3 c=textureLod(wood,bg,.36+softness).rgb;
 vec2 b=turn(-.119)*(q-vec2(-.186,.126));
 vec2 p0=b*vec2(1.33,1.889)+vec2(.5,.5);
 float deck=box(p0-.5,vec2(.5),.001);
 float oldInk=textureLod(paper,p0,softness+.26).r;
 c*=1.-.63*exp(-abs(deck)*98.);
 c=mix(c,vec3(.72,.645,.535)*(.63+.34*broad+.118*fibre)*(.21+.79*oldInk),1.-ss(-px*1.6,px*1.6,deck));
 vec2 tile=turn(.021)*(q-vec2(.126,.004));
 tile.y+=.00084*sin(39.*tile.x+tile.y)+.00021*sin(204.*tile.x);
 float curl=ss(.19,.31,abs(tile.x));
 float border=box(tile,vec2(.319,.177),.0008);
 border+=.00061*(fibre-.5);
 float co=exp(-abs(border-.002)*151.)*(.16+.41*ss(-.12,.13,tile.y));
 c*=1.-co;
 vec2 uv=(tile-vec2(.095,.0))*vec2(1./.394,1./.29645)+.5;
 vec3 note=textureLod(slip,clamp(uv,.001,.999),max(0.,softness-.16)).rgb;
 float buckle=sin(91.*tile.x+7.4*tile.y)+.47*cos(63.*tile.y+1.9*sin(19.*tile.x));
 note*=vec3(.94,.887,.779)*(.905+.11*fibre+.075*broad-.045*curl+.016*buckle);
 note+=vec3(.027,.023,.015)*exp(-abs(border)*839.);
 c=mix(c,note,1.-ss(-px,px,border));
 vec2 m=turn(.082)*(q-vec2(-.213,-.001));
 float corners=ss(.148,.231,abs(m.x))*ss(.048,.177,abs(m.y));
 m.y+=pull*(.0013*cos(26.*m.x+.8*m.y)-.0048*corners);
 float bd=box(m,vec2(.231,.161),.0008);
 float shade=exp(-abs(bd-.0018)*(229.-127.*corners));
 c*=1.-(.52+.25*corners)*shade;
 c*=1.-.116*exp(-abs(bd)*57.);

 // First contact: an optical identity projection. The area exposed onto the
 // paper then settles around BOTH the full projected jet and the black disc.
 vec2 span=vec2(extent,extent*dim.y/dim.x);
 vec2 printLocal=m+vec2(.0,.012);
 float printBox=box(printLocal,vec2(.215,span.y*.5),.00008*develop);
 vec2 fit=1./span;
 vec2 pos=printLocal*fit+vec2(center,.5);
 float mip=max(.0,log2(z*textureSize(shot,0).x/extent/dim.x)+.011*pull);
 
 vec3 raw=tick==0.?texelFetch(shot,ivec2(gl_FragCoord.x,dim.y-gl_FragCoord.y),0).rgb:
                    textureLod(shot,pos,mip).rgb;
 vec3 tint=vec3(1.,.98,.943)*(.927+.079*fibre+.051*broad);
 vec3 photo=mix(vec3(gray(raw))*vec3(1.06,1.,.927),raw,.68);
 photo*=.971+.074*(fibre-.5);
 photo+=vec3(.021,.017,.013);
 photo=mix(raw,photo,develop);
 vec2 mark=m*vec2(1./.424,1./.033)+vec2(.5,.5-.134/.033);
 float id=textureLod(tag,clamp(mark,.0,.999),softness).r;
 tint=mix(tint,vec3(.19,.16,.129),id);
 vec3 print=mix(tint,photo,1.-ss(-px*.47,px*.47,printBox));
 float gloss=pow(max(.0,1.-abs(.418*m.x-.9*m.y+.17-.034*pull)),12.);
 print+=vec3(.079,.074,.067)*gloss*develop;
 print*=1.+.09*corners*develop;
 c=mix(c,print,1.-ss(-px,px,bd));
 vec2 a=turn(.136)*(q-vec2(-.427,-.111));
 float tape=box(a,vec2(.028,.058),.0007)+.00187*(fibre-.5);
 c*=1.-.15*develop*exp(-max(.0,tape)*770.);
 c=mix(c,vec3(.83,.77,.59)*(.78+.21*fibre),.62*develop*(1.-ss(-px,px,tape)));
 c+=vec3(.075,.064,.044)*exp(-abs(tape)*1150.)*develop;
 float bokeh=ss(.24,.74,abs(q.x+.24*q.y));
 c*=1.-.21*bokeh*develop;
 vec2 li=q-vec2(-.011,.013);
 float window=exp(-pow(abs(li.y+q.x*.31-.053)*4.6,2.));
 c*=mix(vec3(1.),vec3(1.,.987,.959)*(.917+.127*window),develop);
 return c;
}
void main(){
 vec2 p=(vec2(U.x,1.-U.y)-.5)*vec2(1.,dim.y/dim.x);
 vec3 c=vec3(0.);

 // The actual in-focus paper can move about 10 px during the shutter's
 // open interval. Integrate across the approved short shutter.
 int bins=(tick>1. && tick<29.)?27:7;
 int nsp=tick==0.?1:4;
 const vec2 grid[4]=vec2[4](vec2(-.28,-.09),vec2(.09,-.28),vec2(.28,.09),vec2(-.09,.28));
 for(int i=0;i<bins;++i){
   float tau=.62*(2.*(float(i)+.5)/float(bins)-1.);
   for(int j=0;j<nsp;++j)c+=screen(p+(nsp<2?vec2(0.):grid[j]/dim.x),tau);
 }
 c/=float(bins*nsp);
 float vig=max(.0,1.-1.09*dot(p,p));
 c*=mix(1.,.49+.51*vig,detail[1].w);
 c+=(h(gl_FragCoord.xy+tick*vec2(29.,61.))+h(gl_FragCoord.yx+tick*vec2(68.,43.))-1.)*.0075*detail[1].w;
 // Hold the developed paper through the last frame.
 color=vec4(c,1.);
}