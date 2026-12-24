uniform vec3 fillTint;
vec3 horizonBelt(vec3 n, vec3 face, vec3 eye, vec3 pt, vec3 c, vec3 f0, float nv, float rough){
    // A broad, low, warm grazing reflection of the thin lit horizon. Visibility shoots toward the belt.
    vec3 l=normalize(-.866*east+.47*south-.043*sun);
    float nl=max(.0,dot(l,n));
    if(dot(face,l)<.0||nl<.00001)return vec3(0.);
    vec3 hf=normalize(l+eye);
    float nh=max(.0,dot(n,hf));float a=max(.12,rough*rough);
    float a2=a*a;
    float q=nh*nh*(a2-1.)+1.;
    float D=.5*a2/(max(.00001,nl*lambda(nv,a2)+nv*lambda(nl,a2))*q*q);
    vec3 fres=F(f0,max(.0,dot(eye,hf)));
    vec3 key=nl*(c*(1.-fres)+fres*D)/PI;
    int idx;float dt;vec2 b;
    if(trace(pt,l,88.,true,idx,dt,b))return vec3(0.);
    return vec3(.123,.087,.054)*min(key,vec3(4.));
}
