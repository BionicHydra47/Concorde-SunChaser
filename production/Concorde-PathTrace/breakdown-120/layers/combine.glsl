#version 430
in vec2 U;
out vec4 color;
uniform sampler2D mapBase,maskPlate,beauty;
uniform vec2 dim,center;
uniform float f,span,exposure;
uniform int tick;
float band(float x,float w){return 1.-smoothstep(.24*w,w,abs(x));}
uint hash32(uint p){p^=p>>16;p*=0x7feb352du;p^=p>>15;p*=0x846ca68bu;p^=p>>16;return p;}
float ss(float l,float r,float v){return smoothstep(l,r,v);}
vec3 develop(vec3 v){
 vec2 q=(U-.5)*vec2(1.,.65);
 vec3 z=max(v,vec3(0.))*exposure*(1.-.24*dot(q,q));
 vec3 glow=max(vec3(0.),textureLod(beauty,U,2.785).rgb-.97);
 z+=glow*vec3(.041,.032,.027);
 z=(z*(2.51*z+.03))/(z*(2.43*z+.59)+.14);
 z=pow(clamp(z,0.,1.),vec3(1./2.30));
 float y=dot(z,vec3(.2126,.7152,.0722));
 return mix(vec3(y),z,.92);
}
void main(){
 vec2 p=gl_FragCoord.xy;
 float d=dim.x/2560.;
 vec3 ivory=vec3(.974,.945,.826),ember=vec3(1.,.426,.136);
 float grain=(float(hash32(uint(p.x)+4096u*uint(p.y)+34031u*uint(tick))&1023u)/1023.-.5);
 vec3 traced=f>=80.?develop(texelFetch(beauty,ivec2(p),0).rgb):vec3(0.);
 if(f>=125.){color=vec4(traced+grain*.0036,1.);return;}
 vec3 c=texture(mapBase,U).rgb;
 vec4 model=texture(maskPlate,U);
 vec2 xy=(p-center)/d;
 vec2 q=(p-center)/span;
 float r=length(q),a=atan(q.y,q.x);
 float target=ss(36.,53.,f)*(1.-ss(80.,106.,f));
 float radius=.623+.37*(1.-ss(37.,63.,f));
 float edge=(r-radius)*span/d;
 float dash=ss(.27,.49,sin(a*92.));
 float wedge=ss(.94,.966,cos(4.*a));
 float ring=band(edge,1.05)*(.20+.34*dash)+wedge*band(edge,1.37)*.70;
 float longMark=ss(.87,.97,cos(32.*a))*band(edge,7.)*.55;
 float shortMark=ss(.65,.91,cos(128.*a))*band(edge,3.2)*.34;
 float horizontal=band(xy.y,.82)*ss(.64,.71,abs(q.x))*(1.-ss(1.10,1.35,abs(q.x)));
 float vertical=band(xy.x,.82)*ss(.64,.71,abs(q.y))*(1.-ss(.82,.98,abs(q.y)));
 c+=target*(ivory*(ring+longMark+shortMark+.32*horizontal+.45*vertical)+ember*band(xy.y,1.65)*band(edge,16.));
 float scan=q.x+.10*q.y+(1.39*ss(46.,82.,f)-.68);
 float visible=ss(-.03,.02,scan);
 float lo=model.a,hi=model.a;
 for(int i=0;i<8;++i){
   float a0=float(i)*.78539816;
   float m=texture(maskPlate,U+vec2(cos(a0),sin(a0))*d*1.02/dim).a;
   lo=min(lo,m);hi=max(hi,m);
 }
 c=mix(c,model.rgb+c*(1.-model.a),visible);
 c=mix(c,ivory,visible*min(1.,hi-lo)*.88);
 c+=ember*hi*band(scan,.008)*.80;
 float mb=scan-1.47*(1.-ss(80.,116.,f));
 float reveal=ss(-.016,.016,mb)*ss(80.,87.,f);
 c=mix(c,traced,max(ss(108.,125.,f),reveal*hi));
 c+=ember*hi*band(mb,.006)*.94*ss(80.,86.,f)*(1.-ss(110.,118.,f));
 color=vec4(c+grain*.0036,1.);
}
