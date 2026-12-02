"""CPU-bounded vector presets, driven by live PCM, spectrum and envelope.
No external assets, GPU, random flashes or unbounded feedback surfaces.
The geometry is also mirrored in the optional Nuxel lock-screen companion.
"""
import math

EXTRA_PRESETS = ('Event Horizon', 'Cyber Grid', 'Quantum Bloom', 'Gravity Well',
                 'Acid Kaleidoscope', 'Pulse Nebula')
PALETTE = ((.10,.95,1.),(.37,.32,1.),(.98,.15,.65),(.98,.56,.14),(.48,1.,.34),(.68,.24,1.))

def geometry(w,h,phase,bass,energy,lv,wave,preset):
    """Yield (points, color index, opacity, stroke width). Bounded by fixed loops."""
    cx,cy=w/2,h/2; r=min(w,h)*.47; tau=math.tau
    def polar(a,d,x=cx,y=cy):return (x+math.cos(a)*d,y+math.sin(a)*d)
    if preset=='Event Horizon':
        # A tilted accretion disk around a dark central void.
        for k in range(26):
            pts=[]; base=.27+.70*k/25
            for i in range(97):
                a=i*tau/96+phase*.32
                d=r*base*(1+.11*lv[(i//4+k)%24]+.055*wave[(i+k*3)%128])
                x=d*math.cos(a);y=d*math.sin(a)*(.34+.11*bass)
                tilt=-.36+.10*math.sin(phase)
                pts.append((cx+x*math.cos(tilt)-y*math.sin(tilt),cy+x*math.sin(tilt)+y*math.cos(tilt)))
            yield pts,(k//5)%6,.14+.65*(1-k/30)*(.4+.6*energy),max(1,r*.009)
        for k in range(12):
            a=k*tau/12+phase; v=lv[k*2];d=r*(.37+.49*v)
            yield [polar(a,r*.31),polar(a+.15,d),polar(a+.27,d+r*.055)],k%6,.16+.65*v,max(1,r*.012)
    elif preset=='Cyber Grid':
        horizon=h*.40
        for k in range(13):
            z=((k+phase/tau)/13)%1; depth=z*z
            y=horizon+(h-horizon)*depth
            yield [(0,y),(w,y)],1 if k%3 else 0,.15+.48*depth,max(1,r*.006)
        for k in range(-10,11):
            yield [(cx+k*w*.017,horizon),(cx+k*w*.13,h)],0,.24,max(1,r*.006)
        # Oscillating skyline/terrain lines with vanishing perspective.
        for k in reversed(range(12)):
            z=(k+1)/12; span=w*(.12+.8*z); y=horizon+(h-horizon)*z*z
            pts=[(cx+span*(i/47-.5),y-h*(.055+.16*z)*lv[(i//2+k)%24]*(.82+.18*math.sin(i*.65+phase))) for i in range(48)]
            yield pts,(k//3+2)%6,.22+.65*z,max(1,r*.009)
        for k in range(8):
            y=horizon-h*.035-k*h*.021; rr=r*(.33-.025*k)*(1+.12*bass)
            yield [(cx-rr,y),(cx+rr,y)],3,.20+.05*k,max(1,r*.015)
    elif preset=='Quantum Bloom':
        for k in range(15):
            pts=[]; base=r*(.18+.045*k)
            for i in range(145):
                a=i*tau/144; v=lv[(i//6+k)%24]
                d=base*(.70+.26*math.cos((5+k%3)*a+phase*(1 if k%2 else -1))+.15*v+.08*wave[(i+k)%128])
                pts.append(polar(a+phase*.18+k*.075,d))
            yield pts,k%6,.18+.57*(.35+.65*energy),max(1,r*.010)
        for k in range(12):
            a=k*tau/12+phase*.18;d=r*(.59+.27*lv[k*2])
            yield [polar(a,d*.90),polar(a,d),polar(a+.035,d*.96)],k%6,.65,max(1,r*.014)
    elif preset=='Gravity Well':
        for k in range(12):
            pts=[]
            for i in range(100):
                t=i/99; a=k*tau/12+t*7.7+phase*.48;v=lv[(int(t*23)+k)%24]
                d=r*(.10+.86*t)*(1+.08*v+.07*wave[(i+k*5)%128]);pts.append(polar(a,d))
            yield pts,k%6,.20+.56*(.3+.7*energy),max(1,r*.009)
            # moving particle streak along each spiral arm
            t=(phase/tau+k*.17)%1;a=k*tau/12+t*7.7+phase*.48;d=r*(.10+.86*t)
            yield [polar(a-.09,d*.98),polar(a,d),polar(a+.09,d*1.02)],(k+3)%6,.8,max(1,r*.022)
    elif preset=='Acid Kaleidoscope':
        for sector in range(8):
            center=sector*tau/8+phase*.24
            for k in range(5):
                pts=[]
                for i in range(41):
                    t=i/40;a=center+(t-.5)*.70;d=r*(.12+k*.145+.19*abs(wave[(i*3+k*7)%128])+.09*lv[(i+k*3)%24]);pts.append(polar(a,d))
                # Reflected around the sector axis, closes a crystal-like petal.
                pts+=list(reversed([polar(2*center-(center+(i/40-.5)*.70),r*(.12+k*.145+.19*abs(wave[(i*3+k*7)%128])+.09*lv[(i+k*3)%24])) for i in range(41)]))
                pts.append(pts[0]);yield pts,(sector+k)%6,.25+.48*energy,max(1,r*.008)
        for k in range(3):
            pts=[polar(i*tau/8+phase*.24,r*(.13+k*.065+.05*bass)) for i in range(9)]
            yield pts,k,.8,max(1,r*.012)
    elif preset=='Pulse Nebula':
        for k in range(22):
            pts=[]
            for i in range(89):
                t=i/88; a=t*tau*1.25+k*.37+phase*.27;v=lv[(i//4+k)%24]
                d=r*(.12+.70*t)*(.73+.20*math.sin(a*3+k*.8)+.20*v)
                x=cx+math.cos(a)*d; y=cy+math.sin(a)*d*.82+wave[(i+k*5)%128]*r*.12
                pts.append((x,y))
            yield pts,k%6,.11+.40*(.35+.65*energy),max(1,r*.012)
        for i in range(72):
            a=i*2.399963+phase*.14;v=lv[i%24];d=r*(.20+.73*((i*37%73)/73));p=polar(a,d);q=polar(a+.022+.025*v,d+r*(.015+.05*v))
            yield [p,q],i%6,.19+.60*v,max(1,r*(.006+.012*v))

def draw_extra(cr,w,h,state,levels,preset):
    for points,k,alpha,width in geometry(w,h,state.phase,state.bass,state.energy,levels,state.wave,preset):
        # A subdued halo plus crisp inner stroke, without expensive blur/GL.
        for glow in (True,False):
            cr.set_source_rgba(*PALETTE[k],alpha*(.17 if glow else 1))
            cr.set_line_width(width*(3 if glow else 1))
            cr.move_to(*points[0])
            for p in points[1:]:cr.line_to(*p)
            cr.stroke()
