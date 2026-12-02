"""Optional native desktop media transport; GTK state stays on its main thread."""
import ctypes as C
import math
import sys
from pathlib import Path
from .platforms import PLATFORM


def dispatch(app, command, value=0):
    if command == 7:
        if math.isfinite(value) and app.duration > 0 and app.status != 'Stopped':
            app.seek(max(0, min(app.duration, value)))
    elif command in (1, 2, 3, 4, 5, 6):
        getattr(app, ('play','pause','toggle','stop','next','previous')[command-1])()


def snapshot(app):
    q=app.q
    duration=max(0., float(app.duration)) if math.isfinite(app.duration) else 0.
    position=app.engine.timing()[0] if app.loaded and app.engine else 0.
    position=max(0., min(duration, position)) if math.isfinite(position) else 0.
    state={'Playing':1,'Paused':2}.get(app.status,0)
    flags=(1 if q.items else 0) | (2 if app.loaded else 0) | (4 if q.items and (q.index+1<len(q.items) or q.repeat=='Playlist' or q.shuffle) else 0) | (8 if q.items else 0) | (16 if duration and app.loaded else 0)
    return (state, *(str(s).replace('\0','').encode('utf-8','replace') for s in (app.title,app.artist,app.album)),duration,position,flags)


class NativeMedia:
    def __init__(self, app, library=None, glib=None):
        self.app=app;self.timer=0;self.awake=False;self.last=None;self.closed=False
        if glib is None:
            from gi.repository import GLib as glib
        self.glib=glib
        if library is None:
            root=Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parents[1]))
            name={'windows':'amp-media.dll','macos':'libamp-media.dylib'}[PLATFORM]
            library=C.CDLL(str(root/'native'/name))
        self.lib=library
        for name,args,ret in [('amp_init',[],C.c_int),('amp_update',[C.c_int,C.c_char_p,C.c_char_p,C.c_char_p,C.c_double,C.c_double,C.c_int],C.c_int),('amp_poll',[C.POINTER(C.c_double)],C.c_int),('amp_inhibit',[C.c_int],C.c_int),('amp_close',[],None)]:
            f=getattr(self.lib,name);f.argtypes=args;f.restype=ret
        if not self.lib.amp_init():
            self.lib.amp_close();raise RuntimeError('Native media transport unavailable')
        self.timer=glib.timeout_add(500,self.poll)
        self.changed()
    def changed(self):
        if self.closed:return
        state=snapshot(self.app)
        if state!=self.last and self.lib.amp_update(*state):self.last=state
    def poll(self):
        if self.closed:return False
        value=C.c_double()
        for _ in range(64):
            command=self.lib.amp_poll(C.byref(value))
            if not command:break
            dispatch(self.app,command,value.value)
        self.changed();return True
    def inhibit(self,on):
        if self.closed:return False
        on=bool(on)
        if on!=self.awake:
            if not self.lib.amp_inhibit(int(on)):return False
            self.awake=on
        return True
    def close(self):
        if self.closed:return
        self.closed=True
        if self.timer:self.glib.source_remove(self.timer);self.timer=0
        self.lib.amp_close()
