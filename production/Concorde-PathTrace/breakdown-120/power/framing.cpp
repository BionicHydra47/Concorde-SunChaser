// CPU frontmost triangle IDs for validating the lens path before rendering.
#include <math.h>
#include <algorithm>
extern "C" __declspec(dllexport) void photo(int w, int h, const float* pts, const float* sides, int num, const float* mat, const float* eye, const float* cam, float* depth, unsigned short* ids, unsigned char* rgb){
 for(int i=0;i<w*h;i++){depth[i]=0;ids[i]=0;for(int c=0;c<3;c++)rgb[i*3+c]=14+c*5;}
 for(int i=0;i<num;i++){
  const float* in=pts+25*i;
  const int side=static_cast<int>(sides[i]); const float* pose=mat+16*side;
  float xy[9], n[3]={},at[3]={};bool good=true;
  for(int j=0;j<3;j++){
   auto p=in+6*j;float q[3],c[4];
   for(int a=0;a<3;a++){
    auto t=pose+4*a;q[a]=t[0]*p[0]+t[1]*p[1]+t[2]*p[2]+t[3];at[a]+=q[a]/3.f;
    n[a]+=t[0]*p[3]+t[1]*p[4]+t[2]*p[5];
   }
   for(int a=0;a<4;a++){auto t=cam+4*a;c[a]=t[0]*q[0]+t[1]*q[1]+t[2]*q[2]+t[3];}
   if(c[3]<.005){good=false;break;}
   xy[3*j]=(1.f+c[0]/c[3])*w*.5f; xy[3*j+1]=(1.f-c[1]/c[3])*h*.5f;xy[3*j+2]=1.f/c[3];
  }
  if(!good)continue;
  float x=xy[0], y=xy[1], ax=xy[3]-x,ay=xy[4]-y,bx=xy[6]-x,by=xy[7]-y;
  float det=ax*by-ay*bx; if(fabs(det)<1.e-6f)continue;
  int xmin=std::max(0,(int)floorf(std::min({x,xy[3],xy[6]})));int xmax=std::min(w-1,(int)ceilf(std::max({x,xy[3],xy[6]})));
  int ymin=std::max(0,(int)floorf(std::min({y,xy[4],xy[7]})));int ymax=std::min(h-1,(int)ceilf(std::max({y,xy[4],xy[7]})));
  if(xmin>xmax||ymin>ymax)continue;
  float norm=sqrtf(n[0]*n[0]+n[1]*n[1]+n[2]*n[2])+1.e-7f;
  float value=(n[0]*(eye[0]-at[0])+n[1]*(eye[1]-at[1])+n[2]*(eye[2]-at[2])>=0 ?1.f:-1.f)/norm;
  float lighting=.44f+.42f*std::max(0.f,value*(.35f*n[0]+.28f*n[1]+.84f*n[2]))+.48f*std::max(0.f,value*(-.6f*n[0]-.63f*n[1]+.52f*n[2]));
  unsigned char out[3];for(int j=0;j<3;j++)out[j]=(unsigned char)std::min(255.f,255*sqrtf(std::max(0.f,in[18+j]))*lighting+7.f);
  for(int r=ymin;r<=ymax;r++)for(int c=xmin;c<=xmax;c++){
   float px=c+.5f-x,py=r+.5f-y, u=(px*by-py*bx)/det, v=(ax*py-ay*px)/det;
   if(u<0||v<0||u+v>1)continue;
   float z=(1.f-u-v)*xy[2]+u*xy[5]+v*xy[8];int idx=r*w+c;
   if(depth[idx]<z){depth[idx]=z;ids[idx]=side+1;for(int j=0;j<3;j++)rgb[idx*3+j]=out[j];}
  }
 }
}
