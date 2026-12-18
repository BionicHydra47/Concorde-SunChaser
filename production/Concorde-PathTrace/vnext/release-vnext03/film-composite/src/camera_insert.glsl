// Called from the original focalE.screen() under its original five shutter times.
// All pixel coordinates below refer to the final, top-down 2560x1072 Camera03 sensor.
uniform sampler2D airFrame,airWide;
uniform vec2 moonPixel;
uniform float moonRadius;
uniform float padTop;
float changed=0.;
vec3 plate(vec2 pixel, float mip) {
    vec2 size = vec2(textureSize(airWide,0));
    vec2 v = pixel + vec2(0.,padTop);
    vec2 center = moonPixel + vec2(0.,padTop);
    vec2 ray = v - center;
    // Extend only thin outer-sky margins when a strip gate exceeds the sensor.
    // Use the same angular ray and decay to the surrounding dark-sky colour;
    // the extension never reaches the Moon or the final live aperture.
    vec2 ratios = mix(ray/(-center+2.),ray/(size-center-2.),step(vec2(0.),ray));
    float k=max(max(ratios.x,ratios.y),1.);
    vec2 coord = (center + ray/k)/size;
    vec3 wide = textureLod(airWide,coord,mip).rgb;
    if(k>1.){
        vec3 floorSky=vec3(.094,.113,.143);
        wide = floorSky + (wide - floorSky)*exp(-2.57*(k-1.));
    }
    // Match to exactly the display-referred RGB of the incoming frame. No ACES or
    // gamma is applied again. F1440's off-sensor image is used for matting only.
    vec2 margin=min(pixel,dim-pixel);
    float inset=ss(0.,40.,min(margin.x,margin.y));
    vec3 primary=textureLod(airFrame,pixel/dim,mip).rgb;
    return mix(wide,primary,inset);
}
float emulsionExposure(vec2 uv,float n,float top,float lod){
    // Final strip position determined by focalE's original travel at local t=236.
    vec2 intercept=vec2(.317,.4443);
    vec2 origin=(uv-intercept)*vec2(dim.x,-dim.x)+dim*.5;
    float phase=0.;
    if(top>.5 && n>1.5){
        phase=n<2.5?.091:n<3.5?.235:.571;
    }
    float sunRadius=moonRadius/1.079;
    vec2 shadow=normalize(vec2(.786,-.611))*phase;
    vec2 spot=origin+shadow*vec2(1.,-1.)*sunRadius;
    vec2 rel=(spot-moonPixel)*vec2(1.,-1.)/sunRadius;
    float g=length(rel)-1.079;
    float L=gray(plate(spot,lod));
    // Convert camera display luminance back to film density, not scene RGB.
    // The original gate below still varies the exposure, scratches, lamp and edge.
    float inner=.024+.046*pow(L,.76)+max(L-.19,0.)*.174;
    float aa=max(.0031,.83*exp2(lod)/sunRadius);
    float density=mix(inner,.945*pow(max(.00001,L),.657),ss(-1.48*aa,.70*aa,g));
    float trans=pow(clamp(density,0.,.996),1.6);
    float exposure=.18*trans/max(.001,1.-trans);
    if(phase>0.){
        // Preserve the ground reel's authentic contact beats, direction, gleam,
        // fading prominence light and progressive burnout of the short reel.
        vec2 p=rel+vec2(.013,.0117)-shadow;
        float r=length(p);
        float face=ss(-aa,aa,g)*(1.-ss(1.-aa,1.+aa,r));
        float contact=ss(.064,.107,phase);
        float scatter=exp(-abs(length(p-vec2(.752,-.657)))*5.0);
        float spill=exp(-abs(p.y+.657)*61.-abs(p.x-.752)*1.93)*contact;
        exposure=exposure*(1.-contact*.846)+.8803*(face*9.+(.61*scatter+.26*spill)*contact+phase*.13);
    }
    return exposure;
}
float slope(float a, float b, float t) {
    float x=clamp((t-a)/(b-a),0.,1.);
    return 6.*x*(1.-x)/(b-a);
}
// The original five gate samples set the travelling shutter. Integrate within
// each sample only on the fast-moving silhouette to suppress stepped arc ghosts.
vec2 sensorDelta(float t, vec2 offset, float width, float nd, float tight) {
    float dx=.501*slope(10.,71.,t)+.297*slope(69.,101.,t)
          +1.40*slope(77.,134.,t)+8.53*slope(101.,197.,t)+1.089*slope(157.,236.,t);
    float dy=-.466*slope(11.,61.,t)+.457*slope(117.,174.,t)+.0647*slope(172.,236.,t);
    float dz=3.894*slope(11.,61.,t)-2.05*slope(121.,184.,t)-1.566*slope(172.,236.,t);
    float roll=-.048*slope(11.,61.,t)+.097*slope(69.,167.,t)-.049*slope(172.,236.,t);
    vec2 velocity=vec2(dx,dy)+offset*(dz/width)+vec2(-offset.y,offset.x)*roll;
    return (turn(.205*(nd-.5)*(1.-tight))*velocity)*
         (.089*(1.+.125*(nd-.5)*(1.-tight)))*vec2(1.,-1.);
}
float densityAlongTravel(vec2 uv,float n,float top,float lod,float var,vec2 delta,float width){
    float projected=length(delta)*dim.x/width;
    float gateDist=length(uv-vec2(.50123,.50140));
    int parts=1;
    if(abs(gateDist-.130)<.056 || (top>.5 && n>1.5 && gateDist<.224)){
        parts=projected>8.?13:projected>4.?9:projected>1.7?5:projected>.85?3:1;
    }
    float e=0.;
    for(int i=0;i<parts;i++){
        float tau=(float(i)+.5)/float(parts)-.5;
        float ap=emulsionExposure(uv+delta*tau,n,top,lod)*var;
        e+=pow(ap/(ap+.18),.625);
    }
    return e/float(parts);
}

