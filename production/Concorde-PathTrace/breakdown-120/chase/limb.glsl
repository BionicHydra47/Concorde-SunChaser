// Extra sky and ice on the same 17 km spherical world as the Adrar survey.
// The angular rim is visible outside totality and reflected in the airframe.
// Camera sees kilometre-scale noise in world coordinates, never a translated still.
float hashC(vec2 p){
    vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));
    q+=dot(q,q.yzx+33.33);
    return fract((q.x+q.y)*q.z);
}
float nC(vec2 p) {
    vec2 i=floor(p),u=fract(p);u=u*u*(3.-2.*u);
    return mix(mix(hashC(i),hashC(i+vec2(1,0)),u.x),mix(hashC(i+vec2(0,1)),hashC(i+1.),u.x),u.y);
}
float rollCloud(vec2 p){
    float v=0.;
    for(int i=0;i<5;i++){v+=nC(p)*.52*exp2(-float(i));p=mat2(1.72,.95,-.95,1.72)*p+11.1;}
    return v;
}
float outLight(){return ss(-.145,4.3,-eyeDepth());}
vec3 evening(vec3 d,vec2 ground){
    float h=d.z+.0728;
    float light=outLight();
    float glint=pow(max(0.,dot(d,normalize(vec3(.81,.61,-.04)))),3.8);
    float west=pow(max(0.,dot(d,normalize(vec3(-.76,.66,-.04)))),5.);
    float distant=clamp(daylightAt(ground+132.*d.xy,3.,1.3),.0,1.);
    float warm=.30+.53*glint+.27*distant+.36*west;
    vec3 zenith=mix(vec3(.0019,.0046,.0129),vec3(.0034,.0142,.0375),light);
    vec3 depth=mix(vec3(.011,.032,.074),vec3(.029,.098,.222),light);
    vec3 blue=mix(zenith,depth,exp(-max(0.,h-.020)*7.45));
    vec3 twilight=mix(vec3(.018,.038,.072),vec3(.117,.133,.150),light);
    vec3 copper=mix(vec3(.175,.071,.027),vec3(.822,.429,.187),light);
    float strip=exp(-abs(h)*(36.-light*9.));
    float after=exp(-abs(h)*(132.-light*22.));
    vec3 glow=mix(twilight,copper,min(1.,warm));
    vec3 air0=mix(blue,glow,strip);
    air0+=after*vec3(.579,.252,.093)*(.56+.44*light)*warm;
    air0+=vec3(.032,.020,.015)*glint*light;
    float windAngle=atan(d.y,d.x);
    // Weak high haze on the visible side of the limb. Cylindrical seam beyond shot.
    vec2 a0=vec2(d.x*.92+.63*d.y-.43*d.x*d.y,h);
    float l=nC(a0*vec2(8.,45.));
    float ice=nC(a0*vec2(14.,420.)+vec2(0.,l*4.2));
    air0+=vec3(.086,.067,.045)*ss(.28,.85,l)*ss(.13,.71,ice)*exp(-abs(h-.012)*47.)*warm;
    return air0;
}
vec3 iceVeil(vec3 color,vec3 d,vec2 c,float alt) {
    float down=-d.z;
    if(down<.065)return color;
    float r=rayDist(alt,11.8,down);
    vec2 p=c+r*d.xy;
    float lit=daylightAt(p,11.8,1.07);
    vec2 z=mat2(.94,.342,-.342,.94)*p;
    float wave=rollCloud(z*vec2(.061,.122)+5.1);
    float fringe=rollCloud(z*vec2(.14,.87)+vec2(0.,4.6*wave));
    float wool=rollCloud(z*vec2(.43,2.35)+vec2(1.1*fringe,9.*wave));
    float alpha=ss(.40,.73,wave)*ss(.18,.69,fringe)*(.26+.75*ss(.17,.8,wool));
    alpha*=ss(.065,.144,down)*.53;
    vec3 ice=mix(vec3(.022,.042,.078),vec3(.68,.63,.58),lit);
    return mix(color,ice,alpha*exp(-.004*r));
}

