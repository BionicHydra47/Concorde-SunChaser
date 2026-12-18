// Film / 15. Equatorial current-sheet folds, magnetic loop arcades and deflected
// polar plumes, in a local solar tangent basis. White-light columns are projected
// line integrals (finite-width Gaussian sheets); not a painted sky, radial blur,
// or a historical ephemeris / MHD claim. Angular unit: tangent of lunar radius.
const float MR=.004944;
const float SR=.004590;
const float PI=3.14159265359;
uniform sampler3D fieldNoise;
uniform vec3 moonaxis;
uniform float physSec, phase;
float G(float x){return exp(-x*x);}
float sat(float x){return clamp(x,0.,1.);}
vec4 nz(vec3 p){return textureLod(fieldNoise,p/96.,0.);}
float n(vec3 p){return nz(p).x;}
mat2 rotation(float a){return mat2(cos(a),sin(a),-sin(a),cos(a));}
float moonR(vec3 ray){
    vec3 v=cross(ray,moonaxis);
    float r=length(v)/(MR*dot(ray,moonaxis));
    if(abs(r-1.)<.012){
        vec3 k=normalize(v);
        r-=.00099*n(k*47.)+.00054*n(k*156.)+.00029*n(k*451.);
    }
    return r;
}
// An optically thin, gently converging envelope over longer, stationary
// striations. Field lines are indexed at the surface; angular density changes
// much faster than radial density. No time-varying displacement of these rays.
float helm(float a,float h,float root,float end,float w,float height,float seed){
    float s=h/height;
    float c=mix(root,end,1.-exp(-1.40*s));
    float width=w*(.31+.69/(1.+pow(max(.0001,s*1.02),1.48)));
    float u=(a-c)/width;
    if(abs(u)>4.)return 0.;
    float u0=u+.0026*n(vec3(3.*u,.51*h,seed));
    float core=G(.93*u0);
    float walls=G((u0-.82)*3.48)+.73*G((u0+.81)*3.13);
    float arch=length(vec2((a-root)/w*(1.+.42*s),s));
    float vault=G(3.9*(arch-.80))*exp(-1.6*s);
    float silk=1.15*n(vec3(4.7*u0,seed,.54*h))+.80*n(vec3(16.6*u0,seed+.39,.84*h))+
               .53*n(vec3(41.*u0,seed+18.,1.17*h))+.24*n(vec3(87.*u0,seed+4.,1.4*h));
    return (.63*core+.32*walls+.20*vault)*(.29+.71*exp2(1.35*silk));
}
float field(vec2 x,float h,float r){
    vec2 m=rotation(.105)*x;
    float a=atan(m.y,max(.00001,abs(m.x)));
    float eq=G(a*1.42);
    float polar=smoothstep(.54,1.31,abs(a));
    // Mild static dipole bias. The high-frequency detail only modulates brightness.
    float shunt=-.054*m.x*m.y*h/(1.+1.6*h);
    vec2 foot=rotation(shunt)*m;
    vec3 seed=vec3(foot,h);
    vec4 low=nz(seed*vec3(6.3,6.3,.77)+vec3(2.,4.,.31));
    vec4 mid=nz(seed*vec3(17.4,17.4,1.37)+vec3(3.,14.,6.2));
    vec2 u=foot+.0018*low.xy+.0007*mid.xy;
    vec3 row=vec3(u,h);
    float sheet=.86*n(row*vec3(9.5,9.5,.53)+8.)+.88*n(row*vec3(29.,29.,.78))+
                .65*n(row*vec3(83.,83.,1.24))+.49*n(row*vec3(172.,172.,1.99)+4.1);
    float brush=.19+.81*exp2(1.32*sheet);
    float patches=.49+.51*exp2(1.16*low.z+.63*mid.z);
    float ambient=.028*exp(-3.7*h)+.00032*exp(-1.43*h);
    float closed=(.46+.87*eq)*exp(-h*(9.8+1.9*polar))*(.37+.63*brush*patches);
    float arch=.31*exp(-h*(5.8+2.1*polar))*(.34+.66*brush)*patches;
    // Open polar flux tubes; short, radial strokes with a weak constant bend.
    vec2 wind=rotation(.063*m.x*m.y*(1.-exp(-2.2*h)))*foot;
    vec3 plumeSeed=vec3(wind,h);
    float hairs=.8*n(plumeSeed*vec3(18.,17.,.36)+.13)+.84*n(plumeSeed*vec3(51.,49.,.68))+
                .56*n(plumeSeed*vec3(136.,121.,1.38)+8.6);
    float plumes=polar*(.19+.81*exp2(1.48*hairs))*exp(-h*6.7)*(.34+.39*patches);
    float streams=0.;
    if(abs(m.x)>.14){
        if(m.x<0.){
            streams+=1.03*helm(a,h,-.312,-.147,.233,.98,9.7)*exp(-2.28*h);
            streams+=.82*helm(a,h,.279,.143,.254,.89,23.4)*exp(-2.59*h);
            streams+=.41*helm(a,h,.097,.067,.17,.75,17.2)*exp(-2.41*h);
            streams+=.32*helm(a,h,-.586,-.395,.16,.69,44.7)*exp(-3.04*h);
        }else{
            streams+=1.16*helm(a,h,-.159,-.049,.271,1.03,6.2)*exp(-2.38*h);
            streams+=.94*helm(a,h,.327,.163,.239,.87,17.1)*exp(-2.80*h);
            streams+=.48*helm(a,h,.066,-.087,.177,.80,57.4)*exp(-2.40*h);
            streams+=.33*helm(a,h,-.496,-.31,.165,.66,32.4)*exp(-3.11*h);
        }
        streams*=smoothstep(.14,.58,abs(m.x))*(.71+.29*patches)*(.78+.22*brush);
    }
    float basal=2.02*exp(-21.*h)*(.62+.38*patches)+4.88*exp(-57.*h)*(.82+.18*brush);
    float breath=1.+.0062*sin(phase*.0121+1.9*m.y+1.02*m.x);
    return breath*(ambient+closed+arch+basal+plumes+1.04*streams);
}
// Tangentially localised H-alpha loops and broken bright knots, in solar basis.
float prominence(vec2 u,float h,vec2 p,float w,float H,float shift,float tilt){
    vec2 t=vec2(-p.y,p.x);
    float a=dot(t,u)-shift+.36*h*tilt;
    float b=dot(u,p);
    if(b<.97||abs(a)>w*2.35||h>H*1.52)return 0.;
    float theta=length(vec2(a/w,(h+.0014)/H))+.078*n(vec3(a*135.,h*90.,6.2));
    float textureH=.47+.54*n(vec3(a*224.,h*78.,3.1))+.18*n(vec3(a*407.,h*167.,7.4));
    float stream=G((theta-1.)*8.81)+.21*G((theta-.72)*9.5);
    float flame=G((a+.002*tilt)/w*1.1)*exp(-h/(.26*H));
    return max(0.,textureH)*(stream+1.40*flame);
}
vec3 light(vec3 ray){
    float lr=moonR(ray);
    if(lr<1.)return vec3(0.);
    vec2 xy=ray.xy/MR;
    vec2 u=normalize(xy-moonaxis.xy/MR);
    float h=lr-1.;
    if(h>5.)return vec3(0.);
    vec2 sunray=ray.xy/SR;
    float solarH=length(sunray)-1.;
    float mixH=max(.0,.54*h+.46*(solarH-.03));
    vec2 f=normalize(mix(u,normalize(sunray),.63));
    float integrated=field(f,mixH,lr);
    // The analytical sheets above are supplemented by an explicit, optically
    // thin 3D K-corona integral. Quadrature over Z_STEPS depth strata; strongly
    // non-uniform near-limb folds and a low-density polar wind.
    if(h<2.27){
        float column=0.;
        float b=length(sunray);
        for(int i=0;i<Z_STEPS;i++){
            float s=2.*((float(i)+.5)/float(Z_STEPS))-1.;
            float z=(.248*s+1.82*s*s*s)*b;
            vec3 p=vec3(sunray,z);
            float R=length(p);
            vec3 l=p/R;
            float tilt=(1.-1./R);
            float fold=.112*l.x-.13*l.z+.063*sin(6.82*l.x-4.5*l.z);
            float y=l.y-fold;
            float latitude=y+.038*tilt*sin(6.1*y+.85*l.z);
            vec3 base=vec3(l.x+.18*tilt*l.y,latitude,l.z*.56);
            vec3 t=base+.003*nz(base*vec3(7.,6.,9.)+vec3(0.,0.,R*.68)).xyz;
            float scale=n(t*vec3(18.,17.,4.5))+.78*n(t*vec3(58.,49.,8.1))+.49*n(t*vec3(121.,116.,12.4));
            float belt=.16+.84*G(y/(.51-.19*tilt));
            float limb=pow(R,-11.4)+.21*pow(R,-5.4)*belt;
            column+=(1.+l.z*l.z)*exp2(1.57*scale)*limb*(.248+5.46*s*s);
        }
        float density=2.*b/float(Z_STEPS)*column;
        integrated+=.29*density*(1.-smoothstep(1.35,2.27,h));
    }
    integrated+=exp(-110.*h)*3.0;
    integrated*=.98+.038*n(vec3(xy*34.,3.13))+ .018*n(vec3(xy*115.,8.1));
    float promin=0.;
    if(h<.124){
        promin+=prominence(u,h,normalize(vec2(-.461,.889)),.044,.039,.007,-1.);
        promin+=prominence(u,h,normalize(vec2(-.461,.889)),.024,.024,-.049,.6);
        promin+=prominence(u,h,normalize(vec2(-.89,-.464)),.023,.034,.011,1.);
        promin+=prominence(u,h,normalize(vec2(-.89,-.464)),.012,.019,-.019,-1.);
        promin+=prominence(u,h,normalize(vec2(.718,.697)),.023,.039,.005,-.4);
        promin+=.74*prominence(u,h,normalize(vec2(.741,.672)),.011,.022,-.008,.95);
        promin+=.54*prominence(u,h,normalize(vec2(.485,-.874)),.014,.017,-.005,.8);
    }
    return mix(vec3(.864,.951,1.026),vec3(.934,1.007,1.057),exp(-5.3*h))*integrated+
              vec3(5.04,.145,.728)*promin;
}
