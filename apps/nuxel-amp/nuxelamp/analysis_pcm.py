"""Bounded PCM analysis independent of GStreamer boxed spectrum values."""
import math
RATE=48000
N=2048
BANDS=24
WINDOW=tuple(.5-.5*math.cos(math.tau*i/(N-1)) for i in range(N))
BITS=N.bit_length()-1
REVERSE=tuple(int(f'{i:0{BITS}b}'[::-1],2) for i in range(N))
TWIDDLES=tuple(complex(math.cos(-math.tau*i/N),math.sin(-math.tau*i/N)) for i in range(N//2))
EDGES=tuple(30*(20000/30)**(i/BANDS) for i in range(BANDS+1))
RANGES=tuple((max(1,int(EDGES[i]*N/RATE)),min(N//2,max(int(EDGES[i]*N/RATE)+1,math.ceil(EDGES[i+1]*N/RATE)))) for i in range(BANDS))
class PCMAnalyzer:
    def __init__(self):self.reset()
    def reset(self):self.samples=[]
    def feed(self,samples):
        if not samples:return None
        self.samples=(self.samples+[max(-1.,min(1.,x)) if math.isfinite(x) else 0. for x in samples[-4096:]])[-N:]
        if len(self.samples)<N:return None
        x=self.samples
        z=[complex(x[i]*WINDOW[i],0) for i in REVERSE]
        step=2
        while step<=N:
            half=step//2; stride=N//step
            for k in range(0,N,step):
                for j in range(half):
                    u=z[k+j];v=z[k+j+half]*TWIDDLES[j*stride]
                    z[k+j]=u+v;z[k+j+half]=u-v
            step*=2
        mags=[abs(v)*4/N for v in z[:N//2]]
        levels=[max(-60.,min(0.,20*math.log10(max(1e-8,max(mags[lo:hi],default=0.))))) for lo,hi in RANGES]
        return levels,x[-256::2]
