"""Fullscreen overlay within the existing undecorated player window."""
from gi.repository import Gtk, GLib, Pango
from .studio import PRESETS, draw

class StudioView:
    def __init__(self,a):
        self.a=a;self.timeout=0;self.opened=False;self.was_fullscreen=False
        self.stack=Gtk.Stack();self.stack.set_hhomogeneous(False);self.stack.set_vhomogeneous(False);self.stack.add_named(a.root,'player')
        self.overlay=Gtk.Overlay();self.stack.add_named(self.overlay,'studio');a.win.set_child(self.stack)
        self.canvas=Gtk.DrawingArea(hexpand=True,vexpand=True);self.canvas.set_draw_func(self.render);self.overlay.set_child(self.canvas)
        self.top=Gtk.Box(spacing=6,halign=Gtk.Align.FILL,valign=Gtk.Align.START);self.top.add_css_class('studio-controls');self.top.set_margin_top(12);self.top.set_margin_start(10);self.top.set_margin_end(10)
        self.top.append(self.button('Back',self.close));self.top.append(self.button('Fullscreen',a.toggle_fullscreen));self.picker=Gtk.DropDown.new_from_strings(list(PRESETS));self.picker.set_hexpand(True);self.picker.set_selected(PRESETS.index(a.studio_preset));self.picker.connect('notify::selected',self.select);self.top.append(self.picker);self.overlay.add_overlay(self.top)
        self.bottom=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=6,halign=Gtk.Align.FILL,valign=Gtk.Align.END);self.bottom.add_css_class('studio-controls');self.bottom.set_margin_bottom(32);self.bottom.set_margin_start(10);self.bottom.set_margin_end(10)
        self.title=Gtk.Label();self.title.set_ellipsize(Pango.EllipsizeMode.END);self.bottom.append(self.title)
        self.seek=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,0,1,.1);self.seek.set_draw_value(False);self.seek.set_hexpand(True);self.seek.connect('change-value',a.user_seek);self.bottom.append(self.seek)
        volrow=Gtk.Box(spacing=6);volrow.append(Gtk.Label(label='VOL'));self.volume=Gtk.Scale.new(Gtk.Orientation.HORIZONTAL,a.vol.get_adjustment());self.volume.set_draw_value(False);self.volume.set_hexpand(True);volrow.append(self.volume);self.bottom.append(volrow)
        row=Gtk.Box(spacing=4,homogeneous=True);self.bottom.append(row)
        for name,fn in [('Prev',a.previous),('Play / Pause',a.toggle),('Next',a.next),('Stop',a.stop)]:row.append(self.button(name,fn))
        self.overlay.add_overlay(self.bottom)
        tap=Gtk.GestureClick.new();tap.connect('released',lambda *_:self.reveal());self.canvas.add_controller(tap)
        motion=Gtk.EventControllerMotion.new();motion.connect('motion',lambda *_:self.reveal());self.canvas.add_controller(motion)
        for control in (self.top,self.bottom):
            c=Gtk.EventControllerMotion.new();c.connect('enter',lambda *_:self.cancel());c.connect('leave',lambda *_:self.reveal());control.add_controller(c)
        self.stack.set_visible_child_name('player')
    def button(self,name,fn):
        b=Gtk.Button(label=name);b.connect('clicked',lambda *_:(fn(),self.reveal() if self.opened else None));return b
    def select(self,w,*_):
        i=w.get_selected()
        if i<len(PRESETS):self.a.studio_preset=PRESETS[i];self.a.studio_state.reset();self.canvas.queue_draw();self.a.save()
        if self.opened:self.reveal()
    def show(self):
        if self.opened:return
        self.opened=True;self.was_fullscreen=self.a.win.is_fullscreen();self.stack.set_visible_child_name('studio');self.a.win.fullscreen();self.reveal();self.update();self.a.visibility();self.canvas.queue_draw()
    def close(self):
        if not self.opened:return
        self.opened=False;self.cancel();self.stack.set_visible_child_name('player')
        if self.was_fullscreen:self.a.win.fullscreen()
        else:self.a.win.unfullscreen()
        self.a.visibility()
    def cancel(self):
        if self.timeout:GLib.source_remove(self.timeout);self.timeout=0
    def reveal(self):
        if not self.opened:return
        self.top.set_visible(True);self.bottom.set_visible(True);self.cancel()
        if self.a.studio_autohide:self.timeout=GLib.timeout_add_seconds(4,self.hide)
    def hide(self):
        self.timeout=0
        if self.opened and self.a.studio_autohide:
            self.top.set_visible(False);self.bottom.set_visible(False)
        return False
    def update(self,p=None,d=None):
        if not self.opened:return
        self.title.set_text(' – '.join(x for x in (self.a.artist,self.a.title) if x)+'  •  '+self.a.status)
        if p is not None:
            self.seek.set_range(0,max(1,d));self.seek.set_value(p)
            self.seek.set_tooltip_text(f'{int(p)//60:02}:{int(p)%60:02} / {int(d)//60:02}:{int(d)%60:02}')
    def render(self,w,cr,width,height):draw(cr,width,height,self.a.studio_state,self.a.visual_state.levels,self.a.studio_preset)
