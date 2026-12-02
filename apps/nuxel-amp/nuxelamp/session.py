"""Listen to standard session screensaver state without acquiring lock authority."""
from gi.repository import Gio, GLib

class SessionLock:
    def __init__(self, callback):
        self.callback=callback; self.bus=None; self.subs=[]; self.closed=False
        self.cancel=Gio.Cancellable()
        Gio.bus_get(Gio.BusType.SESSION,self.cancel,self.ready)
    def ready(self,source,result,*unused):
        if self.closed:return
        try:self.bus=Gio.bus_get_finish(result)
        except GLib.Error:return
        self.subs.append(self.bus.signal_subscribe('org.gnome.ScreenSaver','org.gnome.ScreenSaver','ActiveChanged','/org/gnome/ScreenSaver',None,Gio.DBusSignalFlags.NONE,self.signal))
        self.bus.call('org.gnome.ScreenSaver','/org/gnome/ScreenSaver','org.gnome.ScreenSaver','GetActive',None,GLib.VariantType.new('(b)'),Gio.DBusCallFlags.NO_AUTO_START,1000,self.cancel,self.initial)
    def initial(self,bus,res,*unused):
        if self.closed:return
        try:self.callback(bool(bus.call_finish(res).unpack()[0]))
        except GLib.Error:pass
    def signal(self,bus,sender,path,iface,signal,args,*unused):
        if not self.closed:self.callback(bool(args.unpack()[0]))
    def close(self):
        self.closed=True;self.cancel.cancel()
        if self.bus:
            for sub in self.subs:self.bus.signal_unsubscribe(sub)
