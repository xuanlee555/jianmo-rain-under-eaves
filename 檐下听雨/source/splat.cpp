#include <cmath>
#include <algorithm>
using namespace std;
extern "C" void splat(float *vol,int X,int Y,int Z,float* p,int count,float radius){
 for(int i=0;i<count;++i,p+=3){
 float x=p[0],y=p[1],z=p[2],irr=1/(radius*radius);
 for(int a=max(0,int(x-radius));a<=min(X-1,int(x+radius));a++){
 float s=1-(a-x)*(a-x)*irr;
 for(int b=max(0,int(y-radius));b<=min(Y-1,int(y+radius));b++){
 float t=s-(b-y)*(b-y)*irr;
 float *line=vol+(a*Y+b)*Z;
 for(int c=max(0,int(z-radius));c<=min(Z-1,int(z+radius));c++){
 float v=max(0.f,t-(c-z)*(c-z)*irr);line[c]+=v*v*v;
 }}}}
}
