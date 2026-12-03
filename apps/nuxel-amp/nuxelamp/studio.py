"""Original, bounded CPU-rendered presets. No shaders, assets or third-party presets.
Waveform is decoded PCM; levels are the live GStreamer FFT. Time only moves on frames.
"""
import math
from collections import deque
from .studio_extra import EXTRA_PRESETS, draw_extra

PRESETS = ('Neon Vortex', 'Plasma Tunnel', 'Electric Oscilloscope', 'Spectrum City',
           'Bass Reactor', 'Laser Lissajous', 'Aurora Trails', 'Retro Waterfall') + EXTRA_PRESETS
COLORS = ((0.05,0.95,1.),(0.95,0.12,0.85),(0.32,0.35,1.),(0.42,1.,0.24))
SAMPLES=128

def clamp(v): return max(-1.,min(1.,v))
class StudioState:
    def __init__(self): self.reset()
    def reset(self):
        self.wave=[0.]*SAMPLES; self.phase=0.; self.energy=0.; self.bass=0.; self.history=deque(maxlen=32)
    def update(self, levels, wave):
        if len(levels)!=24 or len(wave)!=SAMPLES or not all(math.isfinite(x) for x in (*levels,*wave)):return False
        self.wave=[clamp(x) for x in wave]; self.energy=.72*self.energy+.28*sum(levels)/24
        self.bass=.60*self.bass+.40*sum(levels[:3])/3
        self.phase=(self.phase+.045+.11*self.bass) % math.tau
        self.history.append(tuple(self.wave));return True

def color(cr, i, alpha=1.):cr.set_source_rgba(*COLORS[i%len(COLORS)],alpha)
def line(cr, points):
    if not points:return
    cr.move_to(*points[0]);
    for p in points[1:]:cr.line_to(*p)
    cr.stroke()
def draw(cr,w,h,state,levels,preset):
    cr.set_source_rgb(.008,.012,.035);cr.paint()
    if w<2 or h<2:return
    cx,cy=w/2,h/2; r=min(w,h)*.47; phase=state.phase; e=state.energy; b=state.bass; wave=state.wave
    cr.set_line_width(max(1.,r*.008))
    if preset=='Neon Vortex':
        for k in range(10):
            points=[]
            for i in range(97):
                a=i*math.tau/96+phase*(1 if k%2 else -1)+k*.13
                d=r*(.08+k*.078)*(1+.20*levels[(i//4)%24]+.14*wave[i%128])
                points.append((cx+math.cos(a)*d,cy+math.sin(a)*d))
            color(cr,k,.3+.6*e);line(cr,points)
        for i,v in enumerate(levels):
            a=i*math.tau/24-phase;d=r*(.65+.32*v);color(cr,i//6,.8);cr.move_to(cx+math.cos(a)*r*.58,cy+math.sin(a)*r*.58);cr.line_to(cx+math.cos(a)*d,cy+math.sin(a)*d);cr.stroke()
    elif preset=='Plasma Tunnel':
        for k in reversed(range(16)):
            z=((k+phase/math.tau)/16)%1; d=r*(.04+z*z)*(1+.12*b); points=[]
            for i in range(49):
                a=i*math.tau/48+phase+k*.13; rr=d*(1+.18*levels[(i//2)%24]);points.append((cx+math.cos(a)*rr,cy+math.sin(a)*rr))
            color(cr,k,.25+.65*z);line(cr,points)
    elif preset=='Electric Oscilloscope':
        for k,amp in enumerate((.27,.20,.13)):
            color(cr,k,.25 if k else .95);cr.set_line_width(3 if k else 2)
            line(cr,[(i*w/127,cy+v*h*amp) for i,v in enumerate(wave)])
        color(cr,0,.2);line(cr,[(0,cy),(w,cy)])
    elif preset=='Spectrum City':
        dx=w/24
        for i,v in enumerate(levels):
            color(cr,i//6,.85);height=v*h*.72;cr.rectangle(i*dx+dx*.09,h*.82-height,dx*.82,height);cr.fill()
            color(cr,i//6,.18);cr.rectangle(i*dx+dx*.09,h*.82,dx*.82,height*.22);cr.fill()
    elif preset=='Bass Reactor':
        for i in range(24):
            a=i*math.tau/24+phase*.6;d=r*(.25+.68*levels[i]);color(cr,i//6,.8);cr.set_line_width(max(2,r*.018));line(cr,[(cx+math.cos(a)*r*.18,cy+math.sin(a)*r*.18),(cx+math.cos(a)*d,cy+math.sin(a)*d)])
        for k in range(4):
            color(cr,k,.6);cr.arc(cx,cy,r*(.06+k*.065+.13*b),0,math.tau);cr.stroke()
    elif preset=='Laser Lissajous':
        # Delay embedding of the real mono PCM signal (not stereo phase).
        for k,delay in enumerate((9,17,31)):
            color(cr,k,.75);line(cr,[(cx+wave[i]*r*.92,cy+wave[(i+delay)%128]*r*.92) for i in range(128)])
    elif preset=='Aurora Trails':
        for k,frame in enumerate(state.history):
            alpha=(k+1)/max(1,len(state.history));color(cr,k//8,.12+.5*alpha)
            line(cr,[(i*w/127,cy+v*h*.27+(1-alpha)*h*.24+math.sin(i*.05+phase)*h*.035*e) for i,v in enumerate(frame)])
    elif preset=='Retro Waterfall':
        for k,frame in enumerate(reversed(state.history)):
            y=h*(.1+k*.8/32);color(cr,k//8,.7*(1-k/40));line(cr,[(i*w/127,y-v*h*.12) for i,v in enumerate(frame)])
    elif preset in EXTRA_PRESETS:
        draw_extra(cr,w,h,state,levels,preset)
