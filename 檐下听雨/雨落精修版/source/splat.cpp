#include <cmath>
#include <algorithm>
using namespace std;
// Anisotropic poly6 support. Length grows with speed along instantaneous velocity.
extern "C" void splat(float *vol,int X,int Y,int Z,float* p,int count,float radius){
 for(int i=0;i<count;++i,p+=6){
 float x=p[0],y=p[1],z=p[2],irr=1/(radius*radius);
 float speed=sqrtf(1+p[3]*p[3]+p[4]*p[4]+p[5]*p[5]);
 float l=1+.28f*min(1.f,speed/1820),h=l*radius;
 float k=(1-1/(l*l))/(speed*speed);
 for(int a=max(0,int(x-h));a<=min(X-1,int(x+h));a++){
 float s=(a-x)*(a-x);
 for(int b=max(0,int(y-h));b<=min(Y-1,int(y+h));b++){
 float t=s+(b-y)*(b-y),dot=(a-x)*p[3]+(b-y)*p[4];
 float *line=vol+(a*Y+b)*Z;
 for(int c=max(0,int(z-h));c<=min(Z-1,int(z+h));c++){
 float q=dot+(c-z)*p[5];
 float v=max(0.f,1-(t+(c-z)*(c-z)-k*q*q)*irr);line[c]+=v*v*v/sqrtf(l);
 }}}}
}

#include <vector>
struct V {float x,y,z;
 V operator-(V b)const{return{x-b.x,y-b.y,z-b.z};}
 V operator+(V b)const{return{x+b.x,y+b.y,z+b.z};}
 V operator*(float b)const{return{x*b,y*b,z*b};}
 void operator+=(V b){*this=*this+b;}
};
extern "C" void smoothMesh(V* p,int n,int* face,int nf,int iter){
    vector<V> sum(n);
    vector<float> weight(n);
    for(int i=0;i<3*nf;i++)weight[face[i]]+=2.f;
    for(auto &w:weight)w=1.f/max(1.f,w);
    for(int j=0;j<iter;j++){
        fill(sum.begin(),sum.end(),V{});
        for(int i=0;i<3*nf;i+=3){
            int a=face[i],b=face[i+1],c=face[i+2];
            sum[a]+=p[b]+p[c];sum[b]+=p[a]+p[c];sum[c]+=p[a]+p[b];
        }
        float alpha=(j%2==0?.58f:-.26f);
        for(int i=0;i<n;i++)p[i]+=(sum[i]*weight[i]-p[i])*alpha;
    }
}
