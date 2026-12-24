#include <cmath>
#include <algorithm>
struct V{double x,y,z;};
V sub(V a,V b){return {a.x-b.x,a.y-b.y,a.z-b.z};}
V cross(V a,V b){return {a.y*b.z-b.y*a.z,a.z*b.x-b.z*a.x,a.x*b.y-b.x*a.y};}
double dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
extern "C" __declspec(dllexport) void depth(int n,int count,const float* nodes,const V* tris,const V *eyes,const V *targets,float *dist,int *which){
 for(int i=0;i<n;i++){
  V a=eyes[i],b=targets[i],d=sub(b,a);
  double len=std::sqrt(dot(d,d));
  double closest=1.25f;
  int hit=-1;
  V inv{1.f/d.x,1.f/d.y,1.f/d.z};
  for(int k=0;k<count;){
   const float *p=nodes+8LL*k;
   V t={(p[0]-a.x)*inv.x,(p[1]-a.y)*inv.y,(p[2]-a.z)*inv.z};
   V u={(p[4]-a.x)*inv.x,(p[5]-a.y)*inv.y,(p[6]-a.z)*inv.z};
   int next=int(p[3]);
   double lo=std::max({0.,std::min(t.x,u.x),std::min(t.y,u.y),std::min(t.z,u.z)});
   double hi=std::min({closest,std::max(t.x,u.x),std::max(t.y,u.y),std::max(t.z,u.z)});
   if(hi<lo){k=next<0?k+1:next;continue;}
   k++;
   if(next>=0)continue;
   for(int f=-next-1;f<-next-1+int(p[7]);f++){
    auto tri=tris+3LL*f;
    V o=tri[0],v1=sub(tri[1],o),v2=sub(tri[2],o),h=cross(d,v2);
    double det=dot(v1,h);if(std::fabs(det)<1e-13)continue;
    V s=sub(a,o);
    double x=dot(s,h)/det;
    if(x<-.000005f||x>1.000005f)continue;
    V q=cross(s,v1);
    double y=dot(d,q)/det;
    if(y<-.000005f||x+y>1.000005f)continue;
    double depth=dot(v2,q)/det;
    if(depth>0.f&&depth<closest){closest=depth;hit=f;}
   }
  }
  dist[i]=len*(1.f-closest);which[i]=hit;
 }
}
