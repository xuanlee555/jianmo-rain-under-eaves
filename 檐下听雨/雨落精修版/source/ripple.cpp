// Damped gravity / capillary wave equation with a circular, partially reflecting boundary.
// Coordinates are mm; the impulse table uses screen time in seconds.
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <algorithm>
using namespace std;
struct Hit {float time,x,y,strength,width,ratio;};
int main(int argc,char **argv){
    if(argc<4)return 2;
    FILE *input=fopen(argv[1],"rb");if(!input)return 2;
    fseek(input,0,SEEK_END);vector<Hit> events(ftell(input)/sizeof(Hit));rewind(input);
    if(fread(events.data(),sizeof(Hit),events.size(),input)!=events.size())return 3;
    fclose(input);sort(events.begin(),events.end(),[](const Hit& a,const Hit &b){return a.time<b.time;});
    FILE *res=fopen(argv[2],"wb");if(!res)return 2;
    const int N=atoi(argv[3]),n=N*N;
    const int frames=argc>=5?atoi(argv[4]):504;
    const int SUB=16;const float dt=1.f/(24*SUB),dx=496.f/(N-1),ds=1/(dx*dx);
    const float g=104*104,capillary=4530.f;
    // Stability limit for the explicit high-frequency modes.
    if((g*8*ds+capillary*64*ds*ds)*dt*dt>=3.74)return 4;
    vector<float> h(n),v(n),vn(n),lap(n),damp(n);
    vector<int> begin(N),end(N);
    struct Pair{int out,in;};vector<Pair> ghost;
    for(int y=0;y<N;y++){
        begin[y]=N;end[y]=0;
        for(int x=0;x<N;x++){
            int i=y*N+x;float X=x*dx-248,Y=y*dx-248,r=hypotf(X,Y);
            if(r>243.5f){
                // Radial reflection of the first two ghost rings.
                float scale=(487.f-r)/r;
                int ix=clamp(int(roundf((X*scale+248)/dx)),1,N-2);
                int iy=clamp(int(roundf((Y*scale+248)/dx)),1,N-2);
                if(r<243.5f+2.2f*dx)ghost.push_back({i,iy*N+ix});
                continue;
            }
            begin[y]=min(begin[y],x);end[y]=x+1;
            float w=clamp((r-223)/20.f,0.f,1.f);
            damp[i]=1.45f+w*w*16.f;
        }
    }
    auto edge=[&](){for(auto q:ghost){h[q.out]=h[q.in];v[q.out]=v[q.in];}};
    auto dif=[&](const vector<float>& x,int i){return ds*(x[i+1]+x[i-1]+x[i+N]+x[i-N]-4*x[i]);};
    int tick=0,m=0;float maxH=0;
    for(int frame=0;frame<frames;frame++){
        if(frame>0)for(int step=0;step<SUB;step++){
            float now=(++tick)*dt;
            while(m<(int)events.size()&&events[m].time<=now+dt*.5f){
                auto q=events[m++];
                float x0=(q.x+63+248)/dx,y0=(q.y+248)/dx;
                float width=q.width/dx;
                float factor=q.ratio,cut=2.48f*width*factor;
                float d=1.f/(width*width);float d2=1/(factor*factor);
                for(int y=max(1,int(y0-cut));y<=min(N-2,int(y0+cut));y++){
                    float dy=(y-y0)*(y-y0);
                    int stop=min(end[y],int(x0+cut+1));
                    for(int x=max(begin[y],int(x0-cut));x<stop;x++){
                        float f=(dy+(x-x0)*(x-x0))*d;
                        if(f*d2>6.22f)continue;
                        v[y*N+x]+=q.strength*(d2*expf(-f*d2)-expf(-f));
                    }
                }
            }
            edge();
            for(int y=1;y<N-1;y++){
                int stop=y*N+end[y];
                for(int i=y*N+begin[y];i<stop;i++)lap[i]=dif(h,i);
            }
            for(auto q:ghost)lap[q.out]=lap[q.in];
            // Use a second velocity buffer so viscosity is isotropic between opposite neighbors.
            for(int y=1;y<N-1;y++){
                int stop=y*N+end[y];
                for(int i=y*N+begin[y];i<stop;i++){
                    float a=g*lap[i]-capillary*dif(lap,i)+4.72f*dif(v,i)-damp[i]*v[i];
                    vn[i]=v[i]+dt*a;
                    h[i]+=dt*vn[i];
                }
            }
            v.swap(vn);
        }
        edge();fwrite(h.data(),sizeof(float),n,res);
        float low=*min_element(h.begin(),h.end()),high=*max_element(h.begin(),h.end());
        maxH=max(maxH,max(-low,high));
        if(frame%12==0||frame==frames-1){printf("%03d hits %d %.3f %.3f mm\n",frame+1,m,low,high);fflush(stdout);}
        if(!isfinite(maxH)||maxH>135){fprintf(stderr,"unstable field at %d\n",frame+1);return 5;}
    }
    fclose(res);return 0;
}
