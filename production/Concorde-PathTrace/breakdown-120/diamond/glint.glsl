# New long-lens exposure and compact bright-source pupil, evaluated before the film toe.
float radScale=pow(sunRadius/310.,.72);
float RR=length(q)/radScale;
float onAxis=.08+.92*exp(-RR/85.);
vec3 flareColour=vec3(1.00,.829,.592);
vec3 ember=nearSide*flareColour*(.74*G((radial/radScale-.72)/2.8)*G(tangential/(radScale*20.))+.021*G(RR/55.));
float spread=exp(-RR/187.);
float burst=0.;
for (int ray=0;ray<4;ray++){
    float phaseA=float(ray)*.78539816+.227;
    vec2 along=vec2(cos(phaseA),sin(phaseA));
    float pR=abs(dot(q,along));
    float pT=abs(dot(q,vec2(-along.y,along.x)));
    float stamp=.94+radScale*.46+.022*pR;
    burst+=G(pT/stamp)*exp(-pR/(46.+22.*radScale));
}
vec3 star=flareColour*(.059*burst+.034*pow(1.+RR/45.,-2.5));
float band=exp(-abs(q.x)/(258.+47.*zoom))*G(q.y/(1.23+radScale*.28+.004*abs(q.x)));
float smudge=exp(-abs(q.x)/360.)*G(q.y/(16.+.004*abs(q.x)));
vec3 streakLong=vec3(.63,.826,1.00)*(.035*band+.0023*smudge);
vec3 radiance=point+gain*(ember+star+streakLong);
float closePass=smoothstep(410.,1410.,sunRadius);
vec3 grade=vec3(.969,.995,1.021);
scene*=mix(vec3(1.),grade,closePass);
vec3 film=stock(exposure*(scene+radiance));
