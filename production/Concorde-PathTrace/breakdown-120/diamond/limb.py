"""Finite ray footprint on the lunar boundary, in sample space before radiance integration.
Call filter_limb(solar_glsl_source) before combining with sunpass.comp.
Uses the camera uniforms frameScale, fpx and cocInfinityDiameterPx."""
def filter_limb(source):
    a='if(lr<1.)return vec3(0.);'
    b='return mix(vec3(.864,.951,1.026)'
    c='vec3(5.04,.145,.728)*promin;'
    assert all(source.count(p)==1 for p in (a,b,c))
    return source.replace(a, """
    // A finite shutter/pupil stratum samples a shrinking projected cone, not a step.
    // MR*fpx is lunar radius in the 2560-unit camera convention. frameScale is the actual sample ratio.
    float aperturePx=(.82/frameScale+.054*cocInfinityDiameterPx);
    float support=aperturePx/(MR*fpx);
    if(lr<1.-support)return vec3(0.);
    float transmittance=smoothstep(1.-support,1.+support,lr);
    lr=max(1.,lr);
    """).replace(b,'return transmittance*(mix(vec3(.864,.951,1.026)').replace(c,c[:-1]+');')
