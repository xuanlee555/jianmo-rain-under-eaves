#include <cmath>
#include <algorithm>
using namespace std;
// Anisotropic poly6 support. Length grows with speed along instantaneous velocity.
extern "C" void splat(float *vol,int X,int Y,int Z,float* p,int count,float radius){
 for(int i=0;i<count;++i,p+=6){
 float x=p[0],y=p[1],z=p[2],irr=1/(radius*radius);
 float speed=sqrtf(1+p[3]*p[3]+p[4]*p[4]+p[5]*p[5]);
 float l=1+.45f*min(1.f,speed/1750),h=l*radius;
 float k=(1-1/(l*l))/(speed*speed);
 for(int a=max(0,int(x-h));a<=min(X-1,int(x+h));a++){
 float s=(a-x)*(a-x);
 for(int b=max(0,int(y-h));b<=min(Y-1,int(y+h));b++){
 float t=s+(b-y)*(b-y),dot=(a-x)*p[3]+(b-y)*p[4];
 float *line=vol+(a*Y+b)*Z;
 for(int c=max(0,int(z-h));c<=min(Z-1,int(z+h));c++){
 float q=dot+(c-z)*p[5];
 float v=max(0.f,1-(t+(c-z)*(c-z)-k*q*q)*irr);line[c]+=v*v*v/l;
 }}}}
}
