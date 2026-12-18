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

// A mixed pool below each petal conceals the volume handoff. Incoming particles
// crossing its surface are credited to that cup only. Every released particle
// is debited once. Inter-cup transit, collisions and all side flights use step().
constexpr float vol=sep*sep*sep;
struct Store {int mass=0,inlet=0,outlet=0; float due=0, q=0;};
Store cups[3]; // index 2 is the top flower
float roof(float t){
    // Display time is t+5.5 s. The gutter wets before the runoff arrives.
    // Hold back the dry first flash and settle to replenishment after priming.
    float q=9*ramp(t,.64,1.69)+15*ramp(t,1.41,2.98)
            +183*ramp(t,2.37,3.97)+492*ramp(t,3.34,4.96)
            +980*ramp(t,4.24,5.61)+94*ramp(t,5.10,5.85)
            -537*ramp(t,5.93,6.95);
    float spatter=11*expf(-powf((t-1.64f)/.135f,2))+18*expf(-powf((t-2.12f)/.166f,2))
                   +9*expf(-powf((t-2.56f)/.121f,2));
    float broad=.091*expf(-powf((t-7.21f)/.33f,2))-.069*expf(-powf((t-7.95f)/.27f,2))
               +.114*expf(-powf((t-8.68f)/.4f,2))-.058*expf(-powf((t-9.3f)/.32f,2))
               +.066*expf(-powf((t-10.125f)/.31f,2));
    return 1000*(q+spatter)*(1+broad+.071*sin(9.25*t)+.042*cos(16.37*t)+.028*cos(36.1*t));
}
void feed(int N,int k,float time,float rate){
    if(N<=0)return;
    bool inlet=k==3;
    float z=inlet?540:(157+140*k+8);
    float p=time+1.673*k;
    float f=ramp(rate,0,1.72e6);
    float v=inlet?1190.f+125*f:882.f+590*f;
    float radius=std::max(1.3f,(float)sqrt(N*vol/(pi*v*(2*dt))));
    float rad1=radius*(1.f+.064f*sin(23*p)),rad2=radius*radius/rad1;
    float offset=(1-f)*(1-f),ox=offset*6.7*sin(6.1*p)+2.35*cos(16*p),oy=-7.4*offset+2.63*sin(11.7*p);
    if (inlet){ox=4.1*sin(time*8);oy=-3+2*sin(time*17);}
    float seed=rand1()*2*pi;
    for(int j=0;j<N;j++){
       float ang=seed+2.3999632*j;
       float r=sqrtf((j+.18f+.58f*rand1())/N)*(1+.057*cos(ang*3+p*17.2));
       float x=ox+r*rad1*cosf(ang),y=oy+r*rad2*sinf(ang);
       float vx=53*cos(7.8*p)+26*sin(22.4*p)+64*(rand1()-.5)-y*1.47;
       float vy=49*sin(7.16*p)+33*cos(27*p)+67*(rand1()-.5)+x*1.47;
       V xyz{x,y,z+1.1f*(rand1()-.5f)};
       ps.push_back({xyz,{vx,vy,-v+(rand1()-.5f)*163+float(sin(23*p)*67)}});
    }
}
int main(){
 ps.reserve(32000);pairs.reserve(600000);
 FILE *hits=fopen("cache/impact.csv","w"),*log=fopen("cache/ledger.csv","w");
 fprintf(log,"seconds,inlet_ml_s,upper_in,upper_out,upper_stored,mid_in,mid_out,mid_stored,low_in,low_out,low_stored,basin_n,bound_n,total_in,moving_n\n");
 double pending=0;int total=0,landed=0,escaped=0;
 for(int s=0;s<=251*SUB;s++){
   float t=s/(24.f*SUB);
   float q=roof(t);pending+=q*dt/vol;
   if(s%2==0){
      int N=int(pending);pending-=N;total+=N;
      feed(N,3,t,q);
   }
   for(int i=0;i<3;i++){
      auto &c=cups[i];
      float retained=(i==2?1180:(i==1?1400:1570));
      float available=max(0.f,c.mass*vol-retained);
      // A shallow wetting volume followed by a pressure-dependent residence time.
      float tau=.056f-.018f*ramp(available,7200,84500)+.002f*(2-i);
      c.q=available/tau;
      c.due+=c.q*dt/vol;
      if(s%2==0){
         int n=min(c.mass,int(c.due)); c.mass-=n; c.due-=n;c.outlet+=n;
         feed(n,i,t,c.q);
      }
   }
   step();
   ps.erase(remove_if(ps.begin(),ps.end(),[&](P &p){
     if(p.p.z<0 && p.old.z>=0){fprintf(hits,"%.6f,%.3f,%.3f,%.3f\n",t,p.p.x,p.p.y,-p.v.z);landed++;return true;}
     if(p.p.z<-10||p.p.z>585||abs(p.p.x)>205||abs(p.p.y)>205){escaped++;return true;}
     for(int i=0;i<3;i++){
        float height=157+140*i+21.f;
        if(p.old.z>=height && p.p.z<height && p.p.x*p.p.x+p.p.y*p.p.y<40.f*40.f){
           cups[i].mass++; cups[i].inlet++;return true;
        }
     }
     return false;
   }),ps.end());
   if(s%SUB==0) {
     char str[80];snprintf(str,sizeof(str),"cache/flow%03d.bin",s/SUB+1); FILE *fp=fopen(str,"wb");
     for(auto &p:ps){fwrite(&p.p,sizeof(V),1,fp);fwrite(&p.v,sizeof(V),1,fp);}
     fclose(fp);
     int balance=total-landed-escaped-ps.size();
     fprintf(log,"%.6f,%.2f",t+5.5,q/1000);
     for(int i=2;i>=0;i--){Store c=cups[i];balance-=c.mass;fprintf(log,",%d,%d,%d",c.inlet,c.outlet,c.mass);}
     fprintf(log,",%d,%d,%d,%zu\n",landed,escaped,total,ps.size());
     printf("%d %.3f | %.2f mL/s | %zu particles | Q %d %d %d | balance %d\n",s/SUB+1,t+5.5,q/1000,ps.size(),int(cups[2].q/1000),int(cups[1].q/1000),int(cups[0].q/1000),balance);
     if(balance!=0)return 2;
   }
 }
 fclose(hits);fclose(log);
}
