// Incompressibility, short-range cohesion and wet copper boundary projection.
// A single population travels from the eave to the pool. There is no respawn in a cup.
// Positions mm, velocities mm / physical second, display clock at 24 fps.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <random>
#include <vector>
#include <chrono>
#include <cstring>
using namespace std;

struct V {
  float x=0,y=0,z=0;
  V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
  V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
  V operator*(float f)const{return {x*f,y*f,z*f};}
  void operator+=(V b){*this=*this+b;}
  void operator-=(V b){*this=*this-b;}
  float dot(V b)const{return x*b.x+y*b.y+z*b.z;}
  float len()const{return sqrtf(dot(*this)+1.e-10f);}
};
struct P {
  V p,v,old,dp,dv;
  float rho=0,near=0; int next=-1;
  unsigned id=0;
  bool wall=false;
};
struct Pair {int i,j;float q; V n;};
vector<P> ps;
vector<Pair> links;
vector<int> cells;
vector<int> occupied;
mt19937 gen(28731);
float rand1(){return (gen()+.5)/4294967296.;}
constexpr float pi=M_PI;
inline float sq(float a){return a*a;}
inline float sat(float x){return clamp(x,0.f,1.f);}
inline float ramp(float x,float lo,float hi){float a=sat((x-lo)/(hi-lo));return a*a*(3-2*a);}
inline float bump(float t,float pos,float len){return expf(-sq((t-pos)/len));}
float rimBias=1.f,adhere=.16f,releaseWet=0,projectClock=0;
float eddies=1.f;
float filmCohesion=.22f,disturbance=1.f;
float cohesion=.595f,viscosity=.014f,adhesion=1.f,headPulse=0.47f;
float sep=3.45f,H,vol,dt,pace=.3888f,rateGain=1.f;
int sub=12,W,Z,W2;
unsigned ninput=0;
float phi[3]={-.23,.29,-.08};
float bore[3]={16.6,16.2,15.8};
float lip(float a,int k){
    float phase=a-(k==0?-.765f:(k==1?.822f:2.1f));
    float droop=-1.72f*cosf(phase)-1.28f*cosf(2*phase+.39f)+.87f*sinf(5*a+2.13f*k);
    return rimBias*droop+62+(15+2*sinf(3*a+k))*powf(.5f*(1+cosf(6*(a-phi[k]))),1.38f)+1.7f*sinf(3*a+k);
}
float rim(float h,float a,int k){
    float q=cosf(6*(a-phi[k]));
    return sqrtf(20.6f*20.6f+72*h-.68f*h*h)+min(1.f,h*.03f)*(1.63f*q-1.37f*powf((1-q)*.5f,8)+1.1f*sinf(a*3+1.1f*k)+.32f*sinf(11*a+.09f*h+k)) +max(h-64.f,0.f)*.28f;
}
constexpr int A=512,L=84;
struct Profile {float r,dh,da;};
Profile profile[3][A][L];
float crest[3][A],pinX[3],pinY[3];
void setup(){
    for(int k=0;k<3;k++){
        pinX[k]=cosf(phi[k]+.42f);pinY[k]=sinf(phi[k]+.42f);
        for(int i=0;i<A;i++){
            float a=i*(2*pi/A);crest[k][i]=lip(a,k);
            for(int h=0;h<L;h++){
                float r=rim(h,a,k);
                float dz=(rim(h+.25f,a,k)-rim(h-.25f,a,k))*2.f;
                float da=(rim(h,a+.007f,k)-rim(h,a-.007f,k))/(.014f*r);
                profile[k][i][h]={r,dz,da};
            }
        }
    }
}
inline void project(P &p,bool adhesive){
    V& u=p.p;
    float r2=u.x*u.x+u.y*u.y;if(r2>65*65||u.z<136.f)return;
    float r=sqrtf(r2+.0001f);
    int k=int((u.z-144.f)/140.f);
    float h=u.z-(157+140*k);
    float pad=.435f*sep;
    if(k>=0&&k<3&&h>-7&&h<86){
        float dx=u.x/r,dy=u.y/r;
        // Rolled metal throat and its real cross-pin.
        if(h>-5&&h<7 && r<30){
            float c=clamp(r,bore[k]+.69f,20.7f);
            float d=r-c, zz=h-.03f, l=sqrtf(d*d+zz*zz+1.e-6f),rad=pad+1.09f;
            if(l<rad){
                float m=(rad-l)/l;
                if((p.old.z-(157+140*k)-.03f)*zz<0 && fabsf(d)<pad*.6f){zz=-zz;m=rad/l+1;}
                u+=V{dx*d,dy*d,zz}*m;p.wall=true;
            }
            V q{pinY[k],-pinX[k],0};float x=u.dot(q);V D=q*x+V{0,0,u.z-(158.5f+140*k)};
            float f=D.len();
            if(f<1.55f+pad&&r<22.6f){u+=D*((1.55f+pad-f)/max(.01f,f));p.wall=true;}
            h=u.z-(157+140*k);r=sqrtf(u.x*u.x+u.y*u.y+.0001f);dx=u.x/r;dy=u.y/r;
        }
        if(r>12&&h>-6&&h<84){
            float ix=atan2f(u.x,-u.y)*(A/(2*pi));if(ix<0)ix+=A;
            int i=int(ix)&(A-1),j=(i+1)&(A-1);
            float v=ix-floorf(ix);float top=crest[k][i]+v*(crest[k][j]-crest[k][i]);
            float y=clamp(h,0.f,top);int a=int(y);float f=y-a;
            auto &row0=profile[k][i],&row1=profile[k][j];
            float R=(row0[a].r+f*(row0[a+1].r-row0[a].r))*(1-v)+(row1[a].r+f*(row1[a+1].r-row1[a].r))*v;
            float dz=row0[a].dh+(row1[a].dh-row0[a].dh)*v,da=row0[a].da+(row1[a].da-row0[a].da)*v;
            float rad=.94f+pad;
            if(h<0||h>top){
                float d=r-R, b=h-y, l=sqrtf(d*d+b*b+.00001f);
                if(l<rad){u+=V{dx*d,dy*d,b}*((rad-l)/l);p.wall=true;}
                if(adhesive&&l<rad+sep&&d>0&&h>top)
                    p.dv+=V{-dx*d,-dy*d,-b}*((rad+sep-l)*5.f/(l*sep));
            }else{
                float inv=1.f/sqrtf(1.f+dz*dz+da*da);
                V n{(dx+dy*da)*inv,(dy-dx*da)*inv,-dz*inv};
                float d=(r-R)*inv;
                if(fabsf(d)<rad){
                    float old=d+n.dot(p.old-u);
                    float sign=old>0?1.f:-1.f;
                    if(p.old.z>157+140*k+top+pad*.4f||p.old.z<157+140*k-pad*.4f)sign=d>0?1.f:-1.f;
                    u+=n*(sign*rad-d);p.wall=true;
                    d=sign*rad;
                }
                if(adhesive&&d>0&&d<rad+1.6f*sep){
                    // Wetting attraction on convex copper. It weakens after separation.
                    float w=sat((rad+1.6f*sep-d)/(1.55f*sep));
                    // Local contact-angle hysteresis in the two lower cups. A fast, thick
                    // rivulet can out-run adhesion at the convex shoulder and leave on its tangent.
                    float bleed=0;
                    if(k<2&&releaseWet>0&&projectClock>15.55f&&h<58.f&&h>17.f&&p.v.z<-146.f){
                        float phase=ix*(2*pi/A);
                        float mask=(.5f+.5f*cosf(2.f*phase-.47f-.62f*k));
                        float az=1.f-.59f*mask*mask;
                        float oscillation=.67f+.25f*cosf(4.55f*projectClock+3.f*phase+1.96f*k)
                                                 +.15f*sinf(7.31f*projectClock-2.f*phase);
                        bleed=sat(releaseWet*(k==1?.78f:1.12f)*az*oscillation*ramp(-p.v.z,146,465))
                          *ramp(projectClock,15.55f,16.83f)*ramp(h,17,31)*ramp(h,58,48);
                        float radial=dx*p.v.x+dy*p.v.y;
                        if(radial<-30.f){
                            float lose=min(175.f,-radial-13.f)*bleed*.062f;
                            p.dv.x+=lose*dx;p.dv.y+=lose*dy;
                        }
                    }
                    p.dv-=n*((1-.974f*bleed)*w*dt*22200.f*adhesion*(1.f+.31f*sinf(ix*(4*pi/A)+k*1.7f)+.29f*cosf(ix*(6*pi/A)-k*1.81f)+.13f*cosf(1.88f*h)));
                    p.dv-=p.v*((.008f+.006f*sat((h-44)/14))*w);
                }
            }
        }
    }
    if(r2<14*14&&u.z>137){
        int j=int(roundf((u.z-155)*.05f));
        for(int i=max(0,j-1);i<=min(19,j+1);i++){
            float dx=(i%2)?-.39860933f:.91712082f,dy=(i%2)?.91712082f:.39860933f;
            float x=u.x*dx+u.y*dy,z=u.z-155-i*20,l=clamp(z,-7.f,7.f),d=z-l;
            float q=5.5f/sqrtf(x*x+d*d+1.e-6f);V c{dx*x*q,dy*x*q,155+i*20+l+d*q};
            V D=u-c;float L=D.len();float rad=1.72f+pad;
            if(L<rad){u+=D*((rad-L)/max(L,.01f));p.wall=true;}
            if(adhesive&&L<rad+.96f*sep){p.dv-=D*(dt*9000.f/max(1.f,L));}
        }
    }
}
float roof(float t){
    // Inlet schedule in millilitres per physical second.
    t+=.64f*ramp(t,10.13,12.19)*(1-ramp(t,14.31,16.54));
    float q=5*ramp(t,9.19,10.31)+23*ramp(t,9.91,11.48)+94*ramp(t,10.72,12.13)
      +219*ramp(t,11.45,12.92)+491*ramp(t,11.99,13.71)+188*ramp(t,13.20,14.73)
      -109*ramp(t,15.03,16.29);
    q+=19*bump(t,10.63,.109)+24*bump(t,11.23,.145)+47*bump(t,11.72,.151);
    q*=1+headPulse*ramp(t,11.17,12.64)*(1-ramp(t,14.08,15.61));
    float wind=1+.135f*bump(t,15.56f,.34f)-.147f*bump(t,16.65f,.48f)+.147f*bump(t,17.67f,.39f)
        -.129f*bump(t,18.37f,.35f)+.084f*bump(t,18.92f,.39f)-.097f*bump(t,19.69f,.27f)+.119f*bump(t,20.47f,.37f);
    return max(0.f,q*rateGain*wind*(1+.069f*sinf(9.21*t)+.045f*cosf(14.78*t)+.028f*cosf(31.14*t)));
}
void pour(int n,float t,float q,float duration){
    if(n<1)return;
    float b=ramp(q,24,744),v=767+316*b+87*sinf(10.59f*t)+64*cosf(18.2f*t);
    if(q<36)v=393+(v-393)*ramp(q,7,36);
    float a0=5.13f*t+.57f*sinf(9.7f*t)-.3f*cosf(3.41f*t);
    float R=sqrtf(n*vol/(pi*v*duration));
    // Azimuthal swell and an eccentric feed on the upper links introduce vorticity.
    float X=3.6f*cosf(t*4.68f)+3.7f*sinf(7.44f*t)+1.33f*cosf(14.9f*t);
    float Y=-2.33f+2.6f*sinf(7.3f*t)+3.8f*cosf(3.97f*t);
    float rr=1+.17f*sinf(6.41f*t)+.075f*cosf(14.31f*t);
    float a1=rand1()*2*pi;
    for(int i=0;i<n;i++){
        float a=a1+i*2.399963f;
        float r=sqrtf((i+.16f+.68f*rand1())/n)*R*(1+.119f*sinf(3*a+7.82*t));
        float x=X+cosf(a)*r*rr,y=Y+sinf(a)*r/rr;
        float vx=77*cosf(a0)+43*sinf(20.1*t)+111*(rand1()-.5f)-(2.04f+5.4f*sinf(4.7*t))*y;
        float vy=65*sinf(9.11f*t)+38*cosf(24.85*t)+87*(rand1()-.5f)+(2.04f+5.4f*sinf(4.7*t))*x;
        if(q<49){
            float k=ramp(q,5,49);
            x=k*x+(1-k)*(7.45f+1.43f*sinf(4.9f*t)+(rand1()-.5f)*3.3f);
            y=k*y+(1-k)*(-3.6f+1.17f*cosf(7.f*t)+(rand1()-.5f)*3.2f);
            vx*=.22f+.78f*k;vy*=.22f+.78f*k;
        }
        float hz=548+sep*.51f*(rand1()-.5f);
        ps.push_back({{x,y,hz},{vx,vy,-v+168*(rand1()-.5f)+87*cosf(24*t+a)}});
        ps.back().id=++ninput;
    }
}
void step(float t){
    projectClock=t;
    for(int i:occupied)cells[i]=-1;
    occupied.clear();links.clear();
    float wind=-118.f-88.f*sinf(t*2.11f)-190.f*bump(t,17.92f,.53f);
    for(int i=0;i<(int)ps.size();i++){
        auto &p=ps[i];p.old=p.p;p.v.z-=dt*9810.f;
        p.v.x+=dt*wind*(p.p.z<154?1.f:.47f);p.p+=p.v*dt;
        p.dp={};p.dv={};p.rho=0;p.near=0;p.wall=false;
        project(p,true);
        const V u=p.p;
        int cell=(int(u.z/H+6)*W+int(u.y/H+W*.5f))*W+int(u.x/H+W*.5f);
        if(cell<W2+W+1||cell>=int(cells.size())-W2-W-2)abort();
        for(int z=cell-W2;z<=cell+W2;z+=W2)
        for(int y=z-W;y<=z+W;y+=W)
        for(int x=y-1;x<=y+1;x++)
        for(int j=cells[x];j>=0;j=ps[j].next){
            auto &o=ps[j];V d=u-o.p;float f=d.dot(d);
            if(f>=H*H)continue;
            float length=sqrtf(f+1.e-6f),q=1-length/H,qq=q*q;
            p.rho+=qq;o.rho+=qq;p.near+=qq*q;o.near+=qq*q;
            links.push_back({i,j,q,d*(1/length)});
        }
        if(cells[cell]<0)occupied.push_back(cell);
        p.next=cells[cell];cells[cell]=i;
    }
    for(auto &p:ps){
        float radius=hypotf(p.p.x,p.p.y);
        float zone=fmodf(p.p.z+123.f,140.f);
        float open=(p.p.z<154)?1.f:ramp(zone,65,89)*ramp(zone,141,129);
        float release=open*ramp(radius,12,36);
        float hold=cohesion+(filmCohesion+.073f*sinf(.047f*p.p.z+17.1f*t+.21f*p.p.x+.14f*p.p.y)-cohesion)*release;
        p.rho=.137f*sep*max(-hold,p.rho-2.86f);
        p.near=.204f*sep*p.near;
    }
    for(auto &link:links){
        auto &p=ps[link.i],&o=ps[link.j];float q=link.q;
        float distance=(p.rho+o.rho+(p.near+o.near)*q)*q*.5f+.183f*sep*max(0.f,q-.534f);
        V dp=link.n*distance;p.dp+=dp;o.dp-=dp;
        V dv=(o.v-p.v)*(viscosity*q*q);
        p.dv+=dv;o.dv-=dv;
    }
    for(auto &p:ps){
        float len=p.dp.len();p.p+=p.dp*min(1.f,.188f*sep/len);
        project(p,false);
        p.v=(p.p-p.old)*(1/dt)+p.dv;
        if(p.wall)p.v=p.v*.985f;
        // Resolved drain wake. The flow bends around the pin as it leaves the throat.
        int k=int((p.p.z-126.f)/140.f);
        float z=p.p.z-(157+140*k);
        float r=hypotf(p.p.x,p.p.y);
        if(z<1.f&&z>-23.f&&r<24.f&&p.v.z<-200.f){
            float a=t*10.37f+2.32f*k+.018f*z;
            float b=6.4f*t+3.4f*k+.007f*z;
            float rot=.7f*sinf(b)+.64f*cosf(a+.13f*p.p.x);
            float g=dt*disturbance*ramp(z,1,-3)*ramp(z,-23,-15);
            p.v.x+=g*(2230.f*sinf(a)+1160.f*cosf(1.71f*a+.19f*p.p.y)-296.f*p.p.y*rot);
            p.v.y+=g*(1800.f*cosf(1.3f*b)+1460.f*sinf(1.67f*a+.17f*p.p.x)+305.f*p.p.x*rot);
            p.v.z+=g*(2380.f*cosf(1.5f*a+.23f*p.p.x)+2930.f*sinf(2.03f*a+.3f*p.p.y));
        }
        // Water crossing a rolled, already wet lip loses normal impulse to the copper.
        if(z>44.f&&z<78.f&&r>40.5f&&r<62.f){
            float vn=(p.p.x*p.v.x+p.p.y*p.v.y)/r;
            if(vn>36.f){
                float decel=(vn-36)*ramp(r,40.5f,45.7f)*ramp(r,62,52)*ramp(z,44,58)*ramp(z,78,69)*adhere;
                p.v.x-=decel*p.p.x/r;p.v.y-=decel*p.p.y/r;
            }
        }
        // A low-order curl field for sub-resolution shear in the free jets.
        float exposure=p.p.z<145.f?1.f:ramp(-z,2,7)*ramp(-z,85,61);
        if(exposure>0&&r<51.f&&p.v.z<-205.f){
            float scale=dt*exposure*eddies*ramp(-p.v.z,205,792);
            float flow=p.p.z+510.f*t;
            float a=.18f*p.p.x+.32f*p.p.y+.29f*flow+.45f*k;
            float b=.35f*p.p.x-.19f*p.p.y+.21f*flow+k;
            float c=.34f*p.p.y+.12f*p.p.x+.41f*flow;
            float da=sinf(a),db=cosf(b),dc=cosf(c+.5f*da);
            p.v.x+=scale*(2150.f*da+1090.f*db-1570.f*dc);
            p.v.y+=scale*(-1210.f*da+2050.f*db+535.f*dc);
            p.v.z+=scale*(640.f*da-835.f*db+1750.f*dc);
        }
        float drag=1-dt*1.35f;
        p.v.x*=drag;p.v.y*=drag;
        if(p.v.dot(p.v)>2720*2720)p.v=p.v*(2720/p.v.len());
    }
}
int main(int argc,char **argv){
    if(argc<2){fprintf(stderr,"solver output_dir [spacing=3.45 mm] [substeps=12] [rate=1] [outlet radius=16.2 mm] [end frame=504]\n");return 1;}
    char path[512];auto file=[&](const char* filename,const char* mode="w"){
        snprintf(path,512,"%s/%s",argv[1],filename);auto f=fopen(path,mode);if(!f){perror(path);exit(1);}return f;
    };
    if(argc>=3)sep=atof(argv[2]);
    if(argc>=4)sub=atoi(argv[3]);
    if(argc>=5)rateGain=atof(argv[4]);
    if(argc>=6)for(int i=0;i<3;i++)bore[i]=atof(argv[5])+.4f*(1-i);
    int last=argc>=7?atoi(argv[6]):504;
    if(argc>=8)bore[0]=atof(argv[7]);
    if(argc>=9)bore[2]=atof(argv[8]);
    if(argc>=10)cohesion=atof(argv[9]);
    if(argc>=11)viscosity=atof(argv[10]);
    if(argc>=12)adhesion=atof(argv[11]);
    if(argc>=13)headPulse=atof(argv[12]);
    if(argc>=14)filmCohesion=atof(argv[13]);
    if(argc>=15)disturbance=atof(argv[14]);
    if(argc>=16)eddies=atof(argv[15]);
    if(argc>=17)rimBias=atof(argv[16]);
    if(argc>=18)adhere=atof(argv[17]);
    if(argc>=19)releaseWet=atof(argv[18]);
    for(float r:bore)if(r<10||r>20)return 2;
    if(viscosity>.1f||cohesion>1||adhesion>2)return 3;
    H=sep*2.014f;vol=sep*sep*sep;dt=pace/(24*sub);
    W=2*int(244/H+5);W2=W*W;Z=int(640/H+8);
    cells.resize(W2*Z,-1);occupied.reserve(100000);ps.reserve(200000);links.reserve(2350000);
    setup();auto tic=chrono::steady_clock::now();
    auto impacts=file("impact.csv");auto ledger=file("ledger.csv");auto metal=file("metal.csv");
    fprintf(impacts,"second,x,y,speed,vx,vy,id\n");
    fprintf(metal,"second,cup,x,y,speed,outer,id\n");
    fprintf(ledger,"frame,second,inlet_ml_s,input_n,landed_n,escaped_n,active_n,upper_n,mid_n,low_n,upper_outer,mid_outer,low_outer,upper_core,mid_core,low_core,upper_spill,mid_spill,low_spill,drained_mm\n");
    double debt=0;int landed=0,escaped=0;
    auto settings=file("settings.txt");fprintf(settings,"%.7f %d %.7f %.7f %.7f %.7f %.7f\n",sep,sub,pace,rateGain,bore[0],bore[1],bore[2]);fclose(settings);
    auto runfile=file("run.txt");for(int k=2;k<argc;k++)fprintf(runfile,"%s%s",k>2?" ":"",argv[k]);fclose(runfile);
    // The pool solver uses the actual contact times at its own dynamic height.
    float plane=0;int first=217,emitStep=2;int down[3]={},side[3]={};
    for(int stepNo=0;stepNo<=(last-first)*sub;stepNo++){
        float t=(first-1)/24.f+stepNo/(24.f*sub);
        float q=roof(t);debt+=1000*q*dt/vol;
        if(stepNo%emitStep==0){int n=int(debt);debt-=n;pour(n,t,q,emitStep*dt);}
        step(t);
        ps.erase(remove_if(ps.begin(),ps.end(),[&](P &p){
            V u=p.p;float r=sqrtf(u.x*u.x+u.y*u.y);
            if(u.z<plane&&p.old.z>=plane){
                float t0=t-(plane-u.z)/(max(1.f,-p.v.z)*pace);
                fprintf(impacts,"%.6f,%.3f,%.3f,%.3f,%.3f,%.3f,%u\n",t0,u.x,u.y,-p.v.z,p.v.x,p.v.y,p.id);landed++;return true;
            }
            if(u.z<-8||u.z>586||abs(u.x)>221||abs(u.y)>221){escaped++;return true;}
            if(u.z<p.old.z){
                for(int k=0;k<3;k++){
                    float a=157+140*k;
                    if(p.old.z>=a+65.f&&u.z<a+65.f&&r<67){
                        if((p.id%6)==1)fprintf(metal,"%.6f,%d,%.3f,%.3f,%.3f,%d,%u\n",t,k,u.x,u.y,-p.v.z,r>43,p.id);
                    }
                    if(p.old.z>=a-4.5f&&u.z<a-4.5f){
                       if(r>19)side[k]++;else down[k]++;
                    }
                }
            }
            return false;
        }),ps.end());
        if(stepNo%sub==0){
            int f=first+stepNo/sub,inner[3]={},outer[3]={};
            char name[64];snprintf(name,sizeof(name),"points%03d.bin",f);auto fi=file(name,"wb");
            for(auto &p:ps){
                V v=p.p;fwrite(&v,sizeof(V),1,fi);fwrite(&p.v,sizeof(V),1,fi);
                int k=int(floorf((v.z-157)/140));
                float h=v.z-(157+140*k);
                if(k>=0&&k<3&&h>=0&&h<=65){
                    float r=hypotf(v.x,v.y);
                    if(r>sqrtf(20.6f*20.6f+72*h-.68f*h*h))outer[k]++;else inner[k]++;
                }
            }fclose(fi);
            int count=int(ps.size());if(ninput!=count+landed+escaped)abort();
            fprintf(ledger,"%d,%.6f,%.3f,%u,%d,%d,%d",f,t,q,ninput,landed,escaped,count);
            for(int *array:{inner,outer,down,side})for(int k=2;k>=0;k--)fprintf(ledger,",%d",array[k]);
            fprintf(ledger,",%.5f\n",plane);fflush(ledger);
            if(f%6==1||f==last){
                printf("%d %.2f s | %.0f mL/s | %d active | cups %.0f %.0f %.0f mL | external %d %d %d | loss %d | %.1fs\n",f,t,q,count,inner[2]*vol/1000,inner[1]*vol/1000,inner[0]*vol/1000,outer[2],outer[1],outer[0],escaped,chrono::duration<float>(chrono::steady_clock::now()-tic).count());fflush(stdout);
            }
        }
    }
    fclose(ledger);fclose(impacts);fclose(metal);
}
