float hair(float d, float thick){return 1.-smoothstep(max(0.,thick-.65),thick+.65,abs(d));}
float edgeW(float f,float w){return 1.-smoothstep(0.,w,abs(f));}
float graduations(float angle, float count,float r){return (fract(angle*count/6.2831853+.5)-.5)*(6.2831853/count)*r;}
vec3 marks(vec3 col,vec2 pt,vec2 uv){
    float t=shotTime;
    if(t>119. || t<-1.)return col;
    vec3 untouched=col;
    vec3 copper=vec3(.99,.48,.182);
    vec3 pearl=vec3(.783,.849,.902);
    vec3 cobalt=vec3(.24,.42,.529);
    float fade=1.-smoothstep(60.,98.,t);
    vec2 p=pt-moonXY;
    float d=length(p);
    float u=d/sunRadius;
    float a=atan(p.y,p.x);
    float phi=atan(beadXY.y-moonXY.y,beadXY.x-moonXY.x);
    float dr=d-sunRadius;
    float az=a-phi;
    float degree=3.14159265/180.;
    vec2 radial=normalize(beadXY-moonXY);
    vec2 side=vec2(-radial.y,radial.x);
    // Lunar contour, reticle etched at 1, 5 and 15 degrees and converging rays.
    float dur=1.-smoothstep(45.,80.,t);
    float r=sunRadius-31.;
    float gradu=hair(graduations(az,360.,r),.75)*step(-8.,d-r)*step(d-r,0.);
    float mainG=hair(graduations(az,72.,r),.93)*step(-19.,d-r)*step(d-r,.0);
    float maj=hair(graduations(az,24.,r),1.35)*step(-31.,d-r)*step(d-r,4.);
    float ticks=max(gradu,max(mainG,maj))*.8+.38*hair(d-r,.5);
    float base=hair(d-r+37.,.55)*.25;
    float grid=hair(graduations(az,24.,d),.5)*smoothstep(.23,.32,u)*.19;
    grid+=.16*hair((fract(u*5.+.5)-.5)*sunRadius*.2,.53)*smoothstep(.23,.32,u);
    grid*=1.-smoothstep(-93.,-71.,dr);
    float h=hair(dot(p,side),1.12)*step(.45,dot(p,radial)/sunRadius)*(1.-smoothstep(230.,274.,dr));
    float seg=hair(d-sunRadius-130.,.67)*edgeW(az,.23);
    vec2 bead=pt-beadXY;
    float hoop=hair(length(bead)-(96.-73.*smoothstep(22.,90.,t)),1.14);
    col+=1.4*grid*fade*cobalt+max(ticks,base)*fade*pearl;
    col=mix(col,copper,.82*fade*max(max(h,hoop),seg));
    float eq=dot(bead,radial);
    col+=.31*dur*pearl*hair(eq,.61)*smoothstep(120.,150.,length(bead))*(1.-smoothstep(610.,850.,length(bead)));
    float latent=1.-smoothstep(9.,35.,t);
    // Shading in the umbra is left dark except for the etched measurement marks.
    col+=.60*latent*pearl*hair(dr,.92);

    // Isolux contours are evaluated from the real open sky radiance pyramid.
    // A solar-radius wave makes the return to white light.
    float k=.5*dot(textureLod(s3,uv,0.).rgb,vec3(.21,.68,.11))+.5*dot(textureLod(s4,uv,0.).rgb,vec3(.21,.68,.11));
    vec2 px=1./vec2(textureSize(s0,0));
    vec3 l=vec3(.21,.68,.11);
    float dx=dot(textureLod(s3,uv+vec2(px.x*3.,0.),0.).rgb-textureLod(s3,uv-vec2(px.x*3.,0.),0.).rgb,l);
    float dy=dot(textureLod(s3,uv+vec2(0.,px.y*3.),0.).rgb-textureLod(s3,uv-vec2(0.,px.y*3.),0.).rgb,l);
    float logK=log2(max(k,.00016));
    float grad=max(.003,length(vec2(dx,dy))/(4.15888*max(k,.00016))*frameScale);
    float line=abs(fract(logK*1.65+.5)-.5)/(grad*1.65);
    float iso=hair(line,.78);
    float returnWhite=smoothstep(39.,54.,t-14.*clamp(dr/sunRadius,.0,3.)-2.*cos(2.*a));
    float survey=smoothstep(8.,22.,t-3.*dr/sunRadius)*(1.-returnWhite)*smoothstep(12.,30.,dr);
    vec3 paper=vec3(.034,.058,.098)+col*.195+pearl*(.13+.27*col.g)*iso;
    col=mix(col,paper,survey*.96);
    return mix(untouched,clamp(col,0.,1.),smoothstep(-1.,8.,t));
}
