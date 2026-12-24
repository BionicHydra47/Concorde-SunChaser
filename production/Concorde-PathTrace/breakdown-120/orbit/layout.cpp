// CPU-only depth and palette for planning the dolly without a GPU.
#include <cmath>
#include <algorithm>
#include <cstdint>
struct S{float x,y,z;};
extern "C" __declspec(dllexport) void layout(
 int w,int h,int n,const float* verts,const int* parts,const float* m,float* depth,unsigned char* dst,const float* view){
 for(int idx=0;idx<n;idx++){
  int start=parts[2*idx],stop=start+parts[2*idx+1];auto a=m+16*idx;auto r=view+16*idx;
  for(int tri=start;tri<stop;tri++){
   auto p=verts+25LL*tri;
   S v[3];bool skip=false;
   for(int i=0;i<3;i++){
    const float *q=p+i*6;float x=q[0],y=q[1],z=q[2];
    float d=a[12]*x+a[13]*y+a[14]*z+a[15];if(d<.035){skip=true;break;}
    v[i]={((a[0]*x+a[1]*y+a[2]*z+a[3])/d+1.f)*.5f*w-.5f,(1.f-(a[4]*x+a[5]*y+a[6]*z+a[7])/d)*.5f*h-.5f,1.f/d};
   }
   if(skip)continue;
   int x0=std::max(0,(int)std::ceil(std::min({v[0].x,v[1].x,v[2].x})));
   int x1=std::min(w-1,(int)std::floor(std::max({v[0].x,v[1].x,v[2].x})));
   if(x1<x0)continue;
   int y0=std::max(0,(int)std::ceil(std::min({v[0].y,v[1].y,v[2].y})));
   int y1=std::min(h-1,(int)std::floor(std::max({v[0].y,v[1].y,v[2].y})));
   if(y1<y0)continue;
   float bx=v[1].x-v[0].x,by=v[1].y-v[0].y,cx=v[2].x-v[0].x,cy=v[2].y-v[0].y;
   float det=bx*cy-by*cx;if(std::abs(det)<1e-10)continue;
   float d=1.f/det;
   float nx=r[0]*p[3]+r[1]*p[4]+r[2]*p[5],ny=r[4]*p[3]+r[5]*p[4]+r[6]*p[5],nz=r[8]*p[3]+r[9]*p[4]+r[10]*p[5];
   float amt=0.28f+0.67f*std::abs(-.23f*nx+.35f*ny+.83f*nz);
   unsigned char cols[3];
   for(int k=0;k<3;k++){
    float base=k==0?.34f:k==1?.4f:.5f;
    float col=std::sqrt(std::clamp(p[18+k],.0f,1.f));
    cols[k]=(unsigned char)std::clamp((base*.43f+.91f*col)*amt*246.f,0.f,255.f);
   }
   for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
    float u=x-v[0].x,t=y-v[0].y;
    float j=(u*cy-t*cx)*d,k=(bx*t-by*u)*d,l=1.f-j-k;
    if(j<0.f||k<0.f||l<0.f)continue;
    int pix=y*w+x;
    float inv=l*v[0].z+j*v[1].z+k*v[2].z;
    if(inv>depth[pix]){
     depth[pix]=inv;
     for(int ch=0;ch<3;ch++)dst[3*pix+ch]=cols[ch];
    }
   }
  }
 }
}
