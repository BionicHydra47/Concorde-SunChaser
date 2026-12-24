// Measure local edge distance in projected pixel units on the actual hit triangle.
// Derivatives tangent to the ray/triangle plane in the thin pinhole camera.
vec3 triDistance(Tri tr, vec2 b, vec3 d, vec3 ng, float t) {
    vec3 ex=tr.b.xyz,ey=tr.c.xyz;
    vec3 g=cross(ex,ey);
    float a=max(dot(g,g),1e-22);
    vec3 bx=cross(ey,g)/a, by=cross(g,ex)/a;
    float nv=max(1.e-6,abs(dot(d,ng)));
    vec3 dx=right+d*dot(ng,right)/nv;
    vec3 dy=up+d*dot(ng,up)/nv;
    float stepmetres=2.*scale*t*max(dot(fw,d),.01)/dim.x;
    vec2 gx=vec2(dot(dx,bx),dot(dy,bx))*stepmetres;
    vec2 gy=vec2(dot(dx,by),dot(dy,by))*stepmetres;
    return vec3(b,1.-b.x-b.y)/max(vec3(1.e-9),vec3(length(gx),length(gy),length(gx+gy)));
}
vec3 study(Tri tr, vec2 b, vec3 d, vec3 ng, vec3 n, vec3 p, float t) {
    vec3 toEdge=triDistance(tr,b,d,ng,t);
    float m=min(min(toEdge.x,toEdge.y),toEdge.z)*2560./dim.x;
    float edges=1.-smoothstep(.32,1.35,m);
    float cylinder=abs(p.y)<4.928?4.219292:5.636708;
    vec2 orifice=vec2(abs(p.y)-cylinder,p.z+1.524348);
    float r=length(orifice),depth=p.x+20.117954;
    float metalOcclusion=exp(-max(0.,depth)*1.2);
    float rim=1.-smoothstep(.04,.20,abs(r-.64));
    float nv=max(0.,dot(n,-d));
    float lam=.5+.5*dot(n,normalize(vec3(-.7,-.11,1.2)));
    float spec=pow(max(dot(n,normalize(-d+normalize(vec3(-1.,.45,.28)))),0.),24.);
    vec3 steel=vec3(.18,.265,.344)*(.25+.56*lam+.22*nv)+vec3(.18,.215,.27)*spec;
    vec3 edgeColor=mix(vec3(.42,.66,.83),vec3(.85,.925,.955),rim);
    vec3 surface=steel+vec3(.15,.25,.30)*pow(1.-nv,3.);
    surface*=.25+.75*metalOcclusion;
    surface=mix(surface,edgeColor,edges*mix(.23,.51,metalOcclusion));
    float residual=abs(depth);
    float lip=(1.-smoothstep(.008,.019,residual))*rim;
    float heated=1.-smoothstep(.008,.048,abs(r-.595));
    float accent=lip*max(edges,.19)+heated*(1.-smoothstep(.05,.15,residual))*.6;
    return mix(surface,vec3(1.,.57,.19),clamp(accent,0.,1.));
}
