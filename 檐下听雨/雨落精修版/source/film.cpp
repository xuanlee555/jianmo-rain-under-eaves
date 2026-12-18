// Conservative finite-volume runoff across the broken stone lip.
// The advancing wetting front exchanges water laterally with adjacent one-millimetre channels.
#include <vector>
#include <cmath>
#include <algorithm>
#include <cstdint>
using namespace std;
extern "C" void transport(float* shape,float* drive,float* out,int H,int W,int frames,int substeps,float ds,float dx){
    vector<float> h(H*W),next(H*W),wet(H*W);
    float dt=1.f/(24*substeps);
    for(int f=0;f<frames;f++){
        for(int k=1;k<=substeps;k++){
            float v=k/float(substeps);
            fill(next.begin(),next.end(),0.f);
            for(int x=1;x<W-1;x++)next[x]+=dt/ds*((1-v)*drive[max(0,f-1)*W+x]+v*drive[f*W+x]);
            for(int y=0;y<H-1;y++){
                for(int x=1;x<W-1;x++){
                    int i=y*W+x;
                    if(h[i]<.00001f)continue;
                    float* p=&shape[3*i];
                    float m=h[i];
                    float axial=p[0]*(.86f+.20f*min(m,1.15f))*(1.f+.045f*wet[i]);
                    float sink=(.31f+.16f*p[2])*(1.f-wet[i])*min(1.f,m*6.5f);
                    float spread=clamp(12.f*(h[i-1]-h[i+1])/dx,-18.f,18.f);
                    float lateral=p[1]+spread;
                    float available=max(0.f,m-sink*dt);
                    float cross=min(.16f,dt*fabsf(lateral)/dx);
                    float through=min(.815f,dt*axial/ds);
                    next[i]+=available*(1-through-cross);
                    next[i+W]+=available*through;
                    next[lateral>0?i+1:i-1]+=available*cross;
                }
            }
            h.swap(next);
        }
        for(int i=0;i<H*W;i++){
            wet[i]=max(wet[i]*.953f,min(1.f,h[i]*5.8f));
            out[2*(f*H*W+i)]=h[i];
            out[2*(f*H*W+i)+1]=wet[i];
        }
    }
}
