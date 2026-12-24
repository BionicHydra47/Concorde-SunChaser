// Uniform surface coverage at a sub-voxel pitch. No image data or camera is used.
#include <algorithm>
#include <cmath>
#include <cstdint>
struct V{
 float x,y,z;
 V operator+(V b) const{return {x+b.x,y+b.y,z+b.z};}
 V operator-(V b) const{return {x-b.x,y-b.y,z-b.z};}
 V operator*(float a) const{return {x*a,y*a,z*a};}
 float len()const{return std::sqrt(x*x+y*y+z*z);}
};
extern "C" __declspec(dllexport) void density(int w,int h,int d,int count,const float* verts,unsigned char* grid){
 for(int i=0;i<count;i++){
  const float* q=verts+i*21LL;
  auto at=[q](int k){
    const float* p=q+k*7;
    return V{(p[0]+17.f)*80.f,(p[1]+8.f)*80.f,(p[2]+1.10f)*80.f};
  };
  V a=at(0),b=at(1),c=at(2);
  if(std::min({a.x,b.x,c.x})>=w ||std::min({a.y,b.y,c.y})>=h ||std::min({a.z,b.z,c.z})>=d ||
     std::max({a.x,b.x,c.x})<0 ||std::max({a.y,b.y,c.y})<0 ||std::max({a.z,b.z,c.z})<0)continue;
  float m=(a-b).len(),n=(b-c).len(),o=(a-c).len();
  if(n<=std::min(m,o))std::swap(a,c);
  else if(o<=std::min(m,n))std::swap(b,c);
  int k=std::max(1,int(2.5f*std::max((a-c).len(),(b-c).len())));
  int j=std::max(1,int(2.5f*(b-a).len()));
  for(int y=0;y<=k;y++){
   float t=float(y)/k;
   V r=a*(1-t)+c*t;
   int u=std::max(1,int((1-t)*j));
   V step=(b-a)*((1-t)/u);
   for(int x=0;x<=u;x++){
    V p=r+step*float(x);
    int ix=int(p.x),iy=int(p.y),iz=int(p.z);
    if((unsigned)ix<(unsigned)w&&(unsigned)iy<(unsigned)h&&(unsigned)iz<(unsigned)d)
      grid[(iz*h+iy)*w+ix]=255;
   }
  }
 }
}
