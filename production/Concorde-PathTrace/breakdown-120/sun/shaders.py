from clean import code,B2 as shade,home,filter_limb
def rep(c,old,new):
    assert c.count(old)==1,old
    return c.replace(old,new)
def solar_shader(steps):
    original=filter_limb(code('solar.glsl'))
    c=rep(original,'const float MR=','uniform float shotTime;\nconst float MR=')
    c=rep(c,'return breath*(ambient+closed+arch+basal+plumes+1.04*streams);','''
    // This is the actual native field, with its components gated in order.
    float ph=shotTime;
    float ang=acos(clamp(dot(x,vec2(cos(1.93),sin(1.93))),-1.,1.));
    float delay=ang*2.15;
    float curl=clamp(h,.0,2.);
    float aa=smoothstep(-9.,8.,ph-4.*curl-2.*ang);
    float bb=smoothstep(13.,29.,ph-3.*delay-24.*curl+2.*m.x);
    float cc=smoothstep(25.,35.,ph-delay-17.*curl+2.*m.y);
    float dd=smoothstep(51.,62.,ph-.4*delay-11.*curl+1.65*m.x);
    // At full extension no field terms are omitted.
    float corona=aa*ambient+basal*mix(.11,1.,bb)+closed*bb+arch*cc+plumes*cc+1.04*streams*dd;
    return breath*corona;
    ''')
    c=rep(c,'integrated+=.29*density','integrated+=smoothstep(39.,56.,shotTime-6.*h)*.29*density')
    c=rep(c,'integrated+=exp(-110.*h)*3.0;','integrated+=exp(-110.*h)*mix(.18,3.,smoothstep(20.,45.,shotTime));')
    c=rep(c,'return transmittance*(mix(vec3(.864,.951,1.026)', '''
    float timing=smoothstep(67.,87.,shotTime);
    float gain=mix(.046,1.,smoothstep(14.,49.,shotTime));
    // Early matte display exposes the actual H-alpha loops before the white light plates.
    vec3 falsecolor=vec3(3.35,.56,.087)*promin*(1.-timing)*mix(.56,1.,smoothstep(-4.,9.,shotTime));
    return transmittance*(falsecolor+gain*mix(vec3(.864,.951,1.026)''')
    c=rep(c,'vec3(5.04,.145,.728)*promin);', 'vec3(5.04,.145,.728)*promin*timing);')
    sun=rep(code('sunpass.comp'),'// SOLAR','#define Z_STEPS %d\n'%steps+c)
    # Keep the pupil diameter at or below the production macro plate scale.
    return rep(sun,'-.5*cocInfinityDiameterPx*pupil','-.5*min(2.2,cocInfinityDiameterPx)*pupil')
def combined_shader():
    c=rep(code('combine.comp'),'uniform int sampleIndex,parts;', 'uniform int sampleIndex,parts;\nuniform float shotTime, frameScale;')
    return rep(c,'vec3 hdr=vis*scene.rgb+aerial;','''
    // Display the true aircraft alpha as a positive travelling matte before printing.
    vec2 pt=(vec2(p)+.5)/frameScale;
    float on=smoothstep(102.,114.,shotTime-.009*pt.x);
    float printLine=(shotTime-126.)*49.+.28*(pt.y-710.);
    float pr=1.-smoothstep(-21.,21.,pt.x-printLine);
    float matte=plane.w;
    float glowBar=1.-smoothstep(.0,2.4,abs(pt.x-printLine));
    vec3 pass=mix(vec3(.54,.63,.66)*matte,aerial,pr)+glowBar*vec3(2.8,.64,.15)*matte;
    vec3 hdr=mix(scene.rgb,vis*scene.rgb+pass,on);
    ''')
def print_shader():
    c=rep(shade.read_text('utf8'),'uniform float yOrigin;','uniform float yOrigin,shotTime,filmTick;\n'+(home/'marks.glsl').read_text('utf8'))
    c=rep(c,'float zoom=(fmm-825.)/230.;','float zoom=clamp((fmm-825.)/230.,-.12,1.);')
    c=rep(c,"uint(phase+1.)","uint(filmTick+1.)")
    c=rep(c,'float L=clamp(Y(film),0.,1.);','film=marks(film,sensorPx,uv);\n    float L=clamp(Y(film),0.,1.);')
    return c
