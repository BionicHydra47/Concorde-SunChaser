#include <array>
#include <vector>
#include <algorithm>
#include <numeric>
#include <cstdint>
#include <iostream>
#include <fstream>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <limits>
using namespace std;
using Point = array<float,3>;
using Tri = array<Point,3>;
constexpr int B=24;
struct Box {
 Point lo,hi;
 Box(){lo.fill(1e20f);hi.fill(-1e20f);}
 void add(const Point& p){for(int a=0;a<3;a++) {lo[a]=min(lo[a],p[a]);hi[a]=max(hi[a],p[a]);}}
 void absorb(const Box& b){for(int a=0;a<3;a++) {lo[a]=min(lo[a],b.lo[a]);hi[a]=max(hi[a],b.hi[a]);}}
 float area()const{
  float dx=hi[0]-lo[0],dy=hi[1]-lo[1],dz=hi[2]-lo[2];
  return dx<0.f?0.f:dx*dy+dy*dz+dz*dx;
 }
};
struct Bin { Box box; int size=0;
 void absorb(const Bin& b){box.absorb(b.box);size+=b.size;}
 float score()const{return size*box.area();}
};
struct Node{Point lo;float axis;Point hi;float child;};
struct Primitive{Box box;Point center;};
vector<Primitive> prim;
vector<Node> tree;
vector<int> order;
int maxDepth=0,leaves=0,maxLeaf=0;
void build(int i,int begin,int end,int level){
 maxDepth=max(level,maxDepth);
 Box bb,cent;
 for(int j=begin;j<end;j++){
  auto& p=prim[order[j]];
  bb.absorb(p.box);cent.add(p.center);
 }
 Node x;x.lo=bb.lo;x.hi=bb.hi;
 for(int a=0;a<3;a++){x.lo[a]-=.00035f;x.hi[a]+=.00035f;}
 float best=numeric_limits<float>::infinity();int axis=-1,index=-1;
 int count=end-begin;
 if(count>2&&level<29){
  for(int a=0;a<3;a++){
   float d=cent.hi[a]-cent.lo[a];
   if(d<1e-7f)continue;
   float mul=B/d;
   Bin bins[B],left[B];
   for(int j=begin;j<end;j++){
    auto& p=prim[order[j]];int k=min(B-1,int((p.center[a]-cent.lo[a])*mul));
    bins[k].box.absorb(p.box);bins[k].size++;
   }
   Bin acc;
   for(int k=0;k<B-1;k++){acc.absorb(bins[k]);left[k]=acc;}
   Bin right;
   for(int k=B-1;k>0;k--){
    right.absorb(bins[k]);float cost=right.score()+left[k-1].score();
    if(cost<best&&right.size&&left[k-1].size){best=cost;axis=a;index=k;}
   }
  }
 }
 if(axis<0||(count<=7&&best+.9f*bb.area()>=count*bb.area())){
  x.axis=float(-1-begin);x.child=float(count);tree[i]=x;
  maxLeaf=max(maxLeaf,count);leaves++;return;
 }
 float mul=B/(cent.hi[axis]-cent.lo[axis]);
 auto it=partition(order.begin()+begin,order.begin()+end,[&](int j){return int((prim[j].center[axis]-cent.lo[axis])*mul)<index;});
 int cut=int(it-order.begin());if(cut<=begin||cut>=end)abort();
 int child=int(tree.size());x.axis=float(axis);x.child=float(child);tree[i]=x;
 tree.resize(child+2);
 build(child,begin,cut,level+1);build(child+1,cut,end,level+1);
}
int main(int argc,char**argv){
 if(argc!=3)return 2;
 static_assert(sizeof(Node)==32&&sizeof(Tri)==36);
 ifstream src(argv[1],ios::binary|ios::ate);if(!src)return 3;
 auto bytes=src.tellg();int n=int(bytes)/36;
 if(n<1||bytes!=n*36||n>8000000)return 4;
 vector<Tri> tris(n);src.seekg(0);if(!src.read((char*)tris.data(),n*36))return 5;
 order.resize(n);iota(order.begin(),order.end(),0);prim.resize(n);
 for(int j=0;j<n;j++){
  for(auto p:tris[j])prim[j].box.add(p);
  for(int a=0;a<3;a++)prim[j].center[a]=.5f*(prim[j].box.hi[a]+prim[j].box.lo[a]);
 }
 tree.reserve(2*n+2);tree.resize(2);build(1,0,n,0);
 ofstream dst(argv[2],ios::binary);if(!dst)return 6;
 int m=int(tree.size());
 int hdr[5]={m,n,maxDepth,maxLeaf,leaves};
 dst.write((char*)hdr,sizeof(hdr));dst.write((char*)tree.data(),m*32);dst.write((char*)order.data(),n*4);
 dst.flush();
 cout<<"SAH built: "<<m<<" nodes, "<<n<<" triangles, depth "<<maxDepth<<", "<<leaves<<" leaves, maximum "<<maxLeaf<<" triangles\n";
 return dst?0:7;
}
