// Roof runoff. Positions in mm, physical time in seconds. One thread, deterministic seed.
// Double density relaxation (Clavet et al.) with cohesive pressure and XSPH velocity smoothing.
#include <array>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <random>
#include <vector>
using namespace std;
struct V {
 float x=0,y=0,z=0;
 V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
 V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
 V operator*(float f)const{return {x*f,y*f,z*f};}
 void operator+=(V b){*this=*this+b;}
 void operator-=(V b){*this=*this-b;}
 float dot(V b)const{return x*b.x+y*b.y+z*b.z;}
 float norm()const{return sqrtf(dot(*this));}
};
struct P { V p,v,old,relax,visc; float rho=0,rhoN=0; int nxt=-1; };
struct Pair { int i,j; float q; V n; };
constexpr int SUB=9;
constexpr float dt=.0018f,H=7.6f, sep=3.85f, pi=M_PI;
constexpr int W=62,Z=88;
int head[Z*W*W];
vector<P> ps; vector<Pair> pairs;
mt19937 gen(5881);
float rand1(){return (gen()+.5)/4294967296.;}
float ramp(float t,float a,float b){float u=clamp((t-a)/(b-a),0.f,1.f);return u*u*(3-2*u);}
float rot[3]={-.23,.29,-.08};
float lip(float a,int k){float q=cos(6*(a-rot[k]));return 62+17*pow((1+q)*.5,1.85)+1.7*sin(3*a+k);}
float rx(float h){return sqrtf(20.6*20.6+72*h-.68*h*h);}
void project(P &p){
 auto &u=p.p; float r=sqrtf(u.x*u.x+u.y*u.y)+.0001f;
 if(r>61) return;
 float a=atan2f(u.x,-u.y);
 int k=int(floorf((u.z-148)/140));float h=u.z-(157+140*k);
 // Lotus, including the rolled lower drain, as a two-sided parametric shell.
 if(k>=0&&k<3&&h>-6&&h<83){
   float b=lip(a,k),l=clamp(h,0.f,b),R=rx(l),dr=(36-.68*l)/R;
   if(h<0||h>b){
      float d=h-l, x=r-R,len=hypotf(x,d);
      if(len<3.25f){float s=(3.25f-len)/max(len,.01f); u+=V{x*u.x/r,x*u.y/r,d}*s; }
   }else{
      float d=r-R, normal=1.f/sqrtf(1+dr*dr); d*=normal;
      if(fabsf(d)<3.05f){
        float before=hypotf(p.old.x,p.old.y)-rx(clamp(p.old.z-(157+140*k),0.f,b));
        float s=((before<0?-3.05f:3.05f)-d)*normal;
        u+=V{u.x/r,u.y/r,-dr}*s;
      }
   }
 }
 // rounded linked-chain collision surface, alternating orientation
 if (r<13 && u.z>148) {
   int j=roundf((u.z-155)/20);
   for(int i=j-1;i<=j+1;i++){
    if(i<0) continue;
    float phi=.41+i*pi/2, dx=cosf(phi),dy=sinf(phi),x=u.x*dx+u.y*dy, z=u.z-155-i*20;
    float l=clamp(z,-7.f,7.f), dz=z-l;
    float q=5.5f/max(.01f,hypotf(x,dz)); V c{dx*x*q,dy*x*q,155+i*20+l+dz*q}; V D=u-c;
    float d=D.norm(); if(d<3.25) u+=D*((3.25f-d)/max(d,.01f));
   }
 }
}
void step(){
 fill(head,head+Z*W*W,-1); pairs.clear();
 for(int i=0;i<ps.size();i++){
   P &p=ps[i]; p.old=p.p; p.v.z-=9810*dt; p.p+=p.v*dt; p.rho=p.rhoN=0; p.relax=p.visc={};
   project(p);
   V u=p.p;
   int cell=(int(u.z/H+5)*W+int(u.y/H+31))*W+int(u.x/H+31);
   for(int z=cell-W*W; z<=cell+W*W; z+=W*W)
   for(int y=z-W;y<=z+W;y+=W)
   for(int x=y-1;x<=y+1;x++)
   for(int j=head[x];j>=0;j=ps[j].nxt){
     P &o=ps[j]; V d=u-o.p; float f=d.dot(d);
     if(f>=H*H) continue;
     float dist=sqrtf(f+1.e-6f),q=1-dist/H,s=q*q;
     p.rho+=s; o.rho+=s;p.rhoN+=s*q;o.rhoN+=s*q; pairs.push_back({i,j,q,d*(1/dist)});
   }
   p.nxt=head[cell];head[cell]=i;
 }
 for(P &p:ps) {p.rho=.33f*max(-.69f,p.rho-2.63f);p.rhoN=.54f*p.rhoN;}
 for(auto &t:pairs){
   P &p=ps[t.i],&o=ps[t.j];float q=t.q;
   float F=(p.rho+o.rho+(p.rhoN+o.rhoN)*q)*q*.5f+.67f*max(0.f,q-.57f);
   V dir=t.n*F; p.relax+=dir;o.relax-=dir;
   V viscosity=(o.v-p.v)*(.058f*q*q); p.visc+=viscosity; o.visc-=viscosity;
 }
 for(P &p:ps) {
   p.p+=p.relax*min(1.f,.79f/(p.relax.norm()+1e-5f));project(p);
   p.v=(p.p-p.old)*(1/dt)+p.visc; if(p.p.z<527){p.v.x*=.982f; p.v.y*=.982f;}
   // entrainment of overflowing film along the outside and towards the drain
   float h=fmodf(p.p.z-14+560,140)-3, r=hypotf(p.p.x,p.p.y);
   if(p.p.z>140 && h<64 && h>-3 && r>rx(max(h,0.f)) && r<68){
     float drag=clamp((68-r)/9,0.f,1.f);
     float force=(h>46?10.f:(h>14?20.f:13.f))*drag;
     p.v.x-=force*p.p.x/r; p.v.y-=force*p.p.y/r; 
   }
   if(r<41 && (h>83||p.p.z<155)){p.v.x-=.12f*p.p.x; p.v.y-=.12f*p.p.y;} if(p.v.dot(p.v)>2800*2800) p.v=p.v*(2800/p.v.norm());
 }
}
int main(){
 float qty=0;int stage=0; ps.reserve(60000);pairs.reserve(700000);
 FILE *hits=fopen("cache/impact.csv","w");
 for(int s=0;s<=131*SUB;s++){
   float t=s/(24.f*SUB);
   float f=.90*ramp(t,.96,2.12)+.1*ramp(t,1.88,2.41);
   f*=1+.09f*sin(t*17)+.05f*cosf(t*38);
   f+=.07*expf(-powf((t-.88)/.047,2))+.09*expf(-powf((t-1.09)/.05,2));
   float surge=1+.29f*expf(-powf((t-3.48f)/.178f,2))-.136f*ramp(t,3.81,4.57)+.049f*sinf(11*t)*ramp(t,3.42,4);float rate=2.46e6*f*surge, v=1170.f+170*f;
   qty+=rate*dt;
   // Moving cross-section, one sheet per particle spacing
   if(s%2==0&&qty>0){
     float ang=rand1()*2*pi, ca=cos(ang),sa=sin(ang), ox=rand1()-.5,oy=rand1()-.5;
     float R=sqrtf(rate/(pi*v)),rs=R/sep;
     int N=roundf(qty/(sep*sep*sep)); int I=0;
     for(int j=-10;j<=10;j++)for(int k=-10;k<=10;k++){
       float x=j+ox,y=k+oy,r=hypot(x,y);
       if(r>rs*(1+.062f*sin(3*atan2f(y,x)+t*11))+.06f) continue;
       float px=sep*(ca*x-sa*y)+5*sinf(9*t)+1.3f*sinf(31*t),py=sep*(sa*x+ca*y)-3.5f+2.7f*cosf(14*t);
       V pt{px+.55f*(rand1()-.5f),py+.55f*(rand1()-.5f),540+.7f*(rand1()-.5f)};
       ps.push_back({pt,{68*cosf(8*t)+35*(rand1()-.5f),42*sinf(14*t)+35*(rand1()-.5f),-v+155*(rand1()-.5f)}}); I++;
     }
     qty-=I*(sep*sep*v*dt*2);
     qty=clamp(qty,-500.f,500.f);
   }
   step();
   ps.erase(remove_if(ps.begin(),ps.end(),[&](P &p){
    if(p.p.z<0&&p.old.z>=0) fprintf(hits,"%.6f,%.3f,%.3f,%.3f\n",t,p.p.x,p.p.y,-p.v.z);
    return p.p.z<-10||p.p.z>585||abs(p.p.x)>205||abs(p.p.y)>205;
   }),ps.end());
   if(s%SUB==0) {
     char str[80];snprintf(str,sizeof(str),"cache/flow%03d.bin",s/SUB+1); FILE *fp=fopen(str,"wb");
     int d[4]={};for(auto &p:ps){fwrite(&p.p,sizeof(V),1,fp);fwrite(&p.v,sizeof(V),1,fp);d[min(3,max(0,int((p.p.z-13)/140))) ]++;}
     printf("%d %.3f | %.2f L/s | %zu particles: %d %d %d %d\n",s/SUB+1,t,rate/1e6,ps.size(),d[3],d[2],d[1],d[0]); fflush(stdout); fclose(fp);
   }
 }
 fclose(hits);
}
