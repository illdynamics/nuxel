"""MPRIS2 for the graphical session; all callbacks run on GLib main context."""
from gi.repository import Gio, GLib

PATH="/org/mpris/MediaPlayer2"
NAME="org.mpris.MediaPlayer2.NuxelBookPlayer"
ROOT="org.mpris.MediaPlayer2"
PLAYER=ROOT+".Player"
XML="""<node>
<interface name="org.mpris.MediaPlayer2">
<method name="Raise"/><method name="Quit"/>
<property name="CanQuit" type="b" access="read"/>
<property name="CanRaise" type="b" access="read"/>
<property name="HasTrackList" type="b" access="read"/>
<property name="Identity" type="s" access="read"/>
<property name="DesktopEntry" type="s" access="read"/>
<property name="SupportedUriSchemes" type="as" access="read"/>
<property name="SupportedMimeTypes" type="as" access="read"/>
</interface>
<interface name="org.mpris.MediaPlayer2.Player">
<method name="Next"/><method name="Previous"/><method name="Pause"/>
<method name="PlayPause"/><method name="Stop"/><method name="Play"/>
<method name="Seek"><arg type="x" direction="in"/></method>
<method name="SetPosition"><arg type="o" direction="in"/><arg type="x" direction="in"/></method>
<method name="OpenUri"><arg type="s" direction="in"/></method>
<signal name="Seeked"><arg type="x"/></signal>
<property name="PlaybackStatus" type="s" access="read"/>
<property name="LoopStatus" type="s" access="readwrite"/>
<property name="Rate" type="d" access="readwrite"/>
<property name="Shuffle" type="b" access="readwrite"/>
<property name="Metadata" type="a{sv}" access="read"/>
<property name="Volume" type="d" access="readwrite"/>
<property name="Position" type="x" access="read"/>
<property name="MinimumRate" type="d" access="read"/>
<property name="MaximumRate" type="d" access="read"/>
<property name="CanGoNext" type="b" access="read"/>
<property name="CanGoPrevious" type="b" access="read"/>
<property name="CanPlay" type="b" access="read"/>
<property name="CanPause" type="b" access="read"/>
<property name="CanSeek" type="b" access="read"/>
<property name="CanControl" type="b" access="read"/>
</interface></node>"""
V=GLib.Variant

class MediaSession:
    def __init__(self, app):
        self.app=app
        self.conn=None
        self.owner=0
        self.reg=[]
        self.node=Gio.DBusNodeInfo.new_for_xml(XML)

    def start(self):
        self.owner=Gio.bus_own_name(Gio.BusType.SESSION,NAME,Gio.BusNameOwnerFlags.NONE,
                                    self.acquired,None,None)

    def acquired(self,conn,_):
        self.conn=conn
        for interface in self.node.interfaces:
            self.reg.append(conn.register_object(PATH,interface,self.method,self.get,self.set))
        self.publish()

    def stop(self):
        if self.conn:
            for reg in self.reg:self.conn.unregister_object(reg)
        if self.owner:Gio.bus_unown_name(self.owner)
        self.conn=None

    def track_id(self):
        a=self.app
        return f"/org/nuxel/BookPlayer/book{a.book}/file{a.index}" if a.pipeline and a.book is not None else "/org/mpris/MediaPlayer2/TrackList/NoTrack"

    def properties(self,interface):
        a=self.app
        if interface==ROOT:
            return {k:V(t,v) for k,t,v in [
                ("CanQuit","b",True),("CanRaise","b",True),("HasTrackList","b",False),
                ("Identity","s","Nuxel Book Player"),("DesktopEntry","s","org.nuxel.BookPlayer"),
                ("SupportedUriSchemes","as",[]),("SupportedMimeTypes","as",[])]}
        active=a.pipeline is not None
        ready=active and a.confirmed and not a.pending
        metadata={"mpris:trackid":V("o",self.track_id())}
        if active:
            metadata.update({"xesam:title":V("s",a.title.get_text()),
                             "xesam:album":V("s",a.title.get_text()),
                             "mpris:length":V("x",max(0,a.duration()//1000))})
            cover=a.art.get_file()
            if cover:metadata["mpris:artUrl"]=V("s",cover.get_uri())
        rate_support=active and a.can_rate
        return {k:V(t,v) for k,t,v in [
            ("PlaybackStatus","s","Playing" if a.playing else "Paused" if active else "Stopped"),
            ("LoopStatus","s","None"),("Shuffle","b",False),
            ("Rate","d",float(a.speed if active else 1)),
            ("Volume","d",float(a.pipeline.get_property("volume") if active else 1)),
            ("Metadata","a{sv}",metadata),("Position","x",(a.position() or 0)//1000),
            ("MinimumRate","d",.5 if rate_support else 1.),("MaximumRate","d",3. if rate_support else 1.),
            ("CanGoNext","b",bool(ready and a.index+1<len(a.tracks))),
            ("CanGoPrevious","b",bool(ready and a.index>0)),
            ("CanPlay","b",bool(ready)),("CanPause","b",bool(ready)),("CanSeek","b",bool(ready)),
            ("CanControl","b",True)]}

    def get(self,conn,sender,path,interface,name):
        return self.properties(interface).get(name)

    def set(self,conn,sender,path,interface,name,value):
        a=self.app
        value=value.unpack()
        if interface!=PLAYER:return False
        if name=="LoopStatus":return value=="None"
        if name=="Shuffle":return not value
        if name=="Volume" and a.pipeline and 0<=value<=1:
            a.pipeline.set_property("volume",value)
        elif name=="Rate" and a.pipeline and a.can_rate and .5<=value<=3:
            pos=a.position()
            if pos is None or not a.rate_seek(pos,value):return False
            import time
            a.speed=value
            a.pending=("seek",pos,a.playing)
            a.pending_since=time.monotonic()
            if not a.timer:a.timer=GLib.timeout_add(500,a.tick)
        else:return False
        self.publish()
        return True

    def method(self,conn,sender,path,interface,name,params,invocation):
        a=self.app
        args=params.unpack()
        if interface==ROOT:
            if name=="Raise":a.activate()
            elif name=="Quit":
                invocation.return_value(None)
                a.quit_clean()
                return
            else:
                invocation.return_dbus_error("org.freedesktop.DBus.Error.NotSupported",name)
                return
        elif name=="PlayPause":a.toggle()
        elif name=="Play":
            if not a.playing:a.toggle()
        elif name=="Pause":
            if a.playing:a.toggle()
        elif name=="Stop":a.stop()
        elif name=="Next":a.move(1)
        elif name=="Previous":a.move(-1)
        elif name=="Seek":a.relative(args[0]*1000)
        elif name=="SetPosition":
            if args[0]==self.track_id() and args[1]>=0:a.seek(args[1]*1000)
        else:
            invocation.return_dbus_error("org.freedesktop.DBus.Error.NotSupported",name)
            return
        invocation.return_value(None)
        self.publish()

    def publish(self):
        if not self.conn:return
        props=self.properties(PLAYER)
        props.pop("Position",None)
        self.conn.emit_signal(None,PATH,"org.freedesktop.DBus.Properties","PropertiesChanged",
                              V("(sa{sv}as)",(PLAYER,props,[])))

    def seeked(self):
        if self.conn:
            self.conn.emit_signal(None,PATH,PLAYER,"Seeked",V("(x)",((self.app.position() or 0)//1000,)))
