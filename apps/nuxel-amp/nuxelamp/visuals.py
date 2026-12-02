"""Bounded, real-spectrum-driven classic visualizer modes (no GTK dependency)."""
import math
from collections import deque

MODES = ('Classic bars', 'Peak hold', 'Mirror', 'Waterfall', 'Radial', 'Off')
BANDS = 24
HISTORY = 48

class VisualState:
    def __init__(self):
        self.reset()

    def reset(self):
        self.levels = [0.0] * BANDS
        self.peaks = [0.0] * BANDS
        self.hold = [0.0] * BANDS
        self.history = deque(maxlen=HISTORY)

    def update(self, values, dt=.05):
        if len(values) != BANDS:
            return False
        try:
            data = [float(v) for v in values]
        except (ValueError, TypeError):
            return False
        if not all(math.isfinite(v) for v in data):
            return False
        self.levels = [max(0., min(1., (v + 60.) / 60.)) for v in data]
        for i, level in enumerate(self.levels):
            if level >= self.peaks[i]:
                self.peaks[i], self.hold[i] = level, .30
            elif self.hold[i] > 0:
                self.hold[i] -= dt
            else:
                self.peaks[i] = max(level, self.peaks[i] - dt * .20)
        self.history.append(tuple(self.levels))
        return True


def draw(cr, w, h, state, mode):
    cr.set_source_rgb(.025,.055,.07); cr.paint()
    if w < 2 or h < 2 or mode == 'Off': return
    cr.set_source_rgb(.055,.15,.18); cr.set_line_width(1)
    for i in range(1,4):
        y=h*i/4; cr.move_to(0,y); cr.line_to(w,y)
    cr.stroke()
    levels=state.levels; dx=w/BANDS
    if mode == 'Waterfall':
        dy=h/HISTORY
        for row, vals in enumerate(reversed(state.history)):
            for i,v in enumerate(vals):
                if v <= .015: continue
                cr.set_source_rgb(.08*v, .85*v, .98*v)
                cr.rectangle(i*dx,row*dy,dx+.1,dy+.1); cr.fill()
    elif mode == 'Radial':
        radius=min(w,h)*.47; base=radius*.26
        cr.set_line_width(max(1.,radius*.075)); cr.set_source_rgb(0,.88,.95)
        for i,v in enumerate(levels):
            a=i*math.tau/BANDS-math.pi/2
            x,y=math.cos(a),math.sin(a); r=base+v*(radius-base)
            cr.move_to(w/2+x*base,h/2+y*base); cr.line_to(w/2+x*r,h/2+y*r)
        cr.stroke()
    elif mode == 'Mirror':
        cr.set_source_rgb(0,.88,.95)
        for i,v in enumerate(levels):
            hh=v*h*.48
            cr.rectangle(i*dx+dx*.13,h/2-hh,dx*.74,hh*2)
        cr.fill()
    else:
        steps=12 if h<80 else 24; dy=h/steps
        for i,v in enumerate(levels):
            for k in range(int(v*steps)):
                cr.set_source_rgb(0,.60+.35*k/steps,.80+.18*k/steps)
                cr.rectangle(i*dx+dx*.13,h-(k+1)*dy,dx*.74,max(.5,dy-1))
                cr.fill()
            if mode=='Peak hold' and state.peaks[i]>.01:
                cr.set_source_rgb(.62,.98,1.)
                cr.rectangle(i*dx+dx*.13,max(0,h-state.peaks[i]*h-1),dx*.74,min(2.,dy)); cr.fill()
