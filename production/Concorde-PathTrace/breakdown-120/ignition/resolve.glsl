// Reserve the primary rays' subpixel edges. Lift isolated specular outliers
// only within the same surface by distance, normal and observed variance.
uniform sampler2D beauty,quality;
uniform vec2 dim;
uniform int paths;
in vec2 U;
out vec4 color;
float luminance(vec3 c){return dot(c,vec3(.2126,.7152,.0722));}
void main(){
 ivec2 pos=ivec2(gl_FragCoord.xy);
 vec4 a=texelFetch(beauty,pos,0);
 vec4 q=texelFetch(quality,pos,0);
 color=a;
 if(a.a<.0001 || dot(q.xyz,q.xyz)<.67) return;
 float y=luminance(a.rgb);
 float variance=max(0.,q.a-y*y)/max(1.,float(paths-1));
 float sigma=sqrt(variance);
 float strength=smoothstep(.005,.038,sigma/(y+.008));
 if (strength<.0005) return;
 vec3 total=vec3(0.);float sum=0.;
 for(int t=-1;t<=1;t++)for(int k=-1;k<=1;k++){
  if(t==0&&k==0)continue;
  ivec2 at=clamp(pos+ivec2(k,t),ivec2(0),ivec2(dim)-ivec2(1));
  vec4 b=texelFetch(beauty,at,0);
  vec4 r=texelFetch(quality,at,0);
  float by=luminance(b.rgb);
  float noise=max(0.,r.a-by*by)/max(1.,float(paths-1));
  float diff=y-by;
  vec3 dn=r.xyz-q.xyz;
  float dz=(a.a-b.a)/(.001+a.a*.0035);
  float w=exp(-.40*float(k*k+t*t)-132.*dot(dn,dn)-.48*dz*dz
              -.23*diff*diff/(variance+noise+.00000001));
  total+=w*b.rgb;sum+=w;
 }
 if (sum>.0001){
  vec3 neighbour=total/sum;
  float isolated=(y-luminance(neighbour))/(y+.006);
  float outlier=smoothstep(.32,.77,isolated)*smoothstep(.32,.72,sigma/(.003+y));
  float m=clamp(strength*sum/(sum+1.2),0.,.8);
  m=max(m,outlier*smoothstep(.34,1.95,sum));
  color.rgb=mix(a.rgb,neighbour,m);
 }
}
