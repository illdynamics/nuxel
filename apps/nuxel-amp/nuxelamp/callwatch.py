"""Optional, read-only D-Bus call-state provider; no hardware control.
Configure a verified boolean property on an existing service. No invented ABI.
"""
from gi.repository import Gio, GLib

class CallWatch:
    def __init__(self, config, callback):
        self.callback=callback; self.proxy=None; self.closed=False
        self.property=config["property"]
        bus_type=Gio.BusType.SESSION if config.get("bus")=="session" else Gio.BusType.SYSTEM
        Gio.DBusProxy.new_for_bus(bus_type,
            Gio.DBusProxyFlags.DO_NOT_AUTO_START,
            None,config["name"],config["path"],config["interface"],None,self.ready)
    def ready(self, source, result, *unused):
        if self.closed:return
        try:self.proxy=Gio.DBusProxy.new_for_bus_finish(result)
        except GLib.Error:self.callback(None);return
        self.proxy.connect("g-properties-changed",self.update)
        self.proxy.connect("notify::g-name-owner",self.update)
        self.update()
    def update(self,*unused):
        if self.closed:return
        v=self.proxy.get_cached_property(self.property) if self.proxy.get_name_owner() else None
        self.callback(v.unpack() if v is not None and v.get_type_string()=="b" else None)
    def close(self):
        self.closed=True
