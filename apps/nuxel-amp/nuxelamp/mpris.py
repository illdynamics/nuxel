import json
import os
from gi.repository import Gio, GLib
ROOT="org.mpris.MediaPlayer2"
PLAYER=ROOT+".Player"
PATH="/org/mpris/MediaPlayer2"
VISUAL="org.nuxel.Amp.Visualizer1"
MEDIA="org.nuxel.Amp.Media1"
VOLUME="org.nuxel.Amp.Volume1"
HOOKS="org.nuxel.Amp.Hooks1"
XML="""<node>
<interface name="org.mpris.MediaPlayer2">
<method name="Raise"/><method name="Quit"/>
<property name="CanQuit" type="b" access="read"/><property name="CanRaise" type="b" access="read"/>
<property name="HasTrackList" type="b" access="read"/><property name="Identity" type="s" access="read"/>
<property name="DesktopEntry" type="s" access="read"/><property name="SupportedUriSchemes" type="as" access="read"/>
<property name="SupportedMimeTypes" type="as" access="read"/>
</interface>
<interface name="org.mpris.MediaPlayer2.Player">
<method name="Next"/><method name="Previous"/><method name="Pause"/><method name="PlayPause"/><method name="Stop"/><method name="Play"/>
<method name="Seek"><arg type="x" direction="in"/></method>
<method name="SetPosition"><arg type="o" direction="in"/><arg type="x" direction="in"/></method>
<method name="OpenUri"><arg type="s" direction="in"/></method>
<signal name="Seeked"><arg type="x"/></signal>
<property name="PlaybackStatus" type="s" access="read"/><property name="LoopStatus" type="s" access="readwrite"/>
<property name="Rate" type="d" access="readwrite"/><property name="Shuffle" type="b" access="readwrite"/>
<property name="Metadata" type="a{sv}" access="read"/><property name="Volume" type="d" access="readwrite"/>
<property name="Position" type="x" access="read"/><property name="MinimumRate" type="d" access="read"/>
<property name="MaximumRate" type="d" access="read"/><property name="CanGoNext" type="b" access="read"/>
<property name="CanGoPrevious" type="b" access="read"/><property name="CanPlay" type="b" access="read"/>
<property name="CanPause" type="b" access="read"/><property name="CanSeek" type="b" access="read"/>
<property name="CanControl" type="b" access="read"/>
</interface><interface name="org.nuxel.Amp.Visualizer1">
<method name="GetFrame"><arg type="b" direction="out"/><arg type="s" direction="out"/><arg type="ay" direction="out"/><arg type="ay" direction="out"/></method>
</interface><interface name="org.nuxel.Amp.Media1">
<property name="ShowQuickSettingsPlayer" type="b" access="read"/>
<property name="ExtendedVolumeEnabled" type="b" access="read"/>
<property name="ExtendedVolume" type="d" access="read"/>
</interface><interface name="org.nuxel.Amp.Volume1">
<method name="Step"><arg type="i" direction="in"/><arg type="a{sv}" direction="out"/></method>
<method name="Request"><arg type="d" direction="in"/><arg type="a{sv}" direction="out"/></method>
<property name="VolumePercent" type="i" access="read"/>
<property name="EffectivePercent" type="i" access="read"/>
<property name="ExtendedVolumeAuthorized" type="b" access="read"/>
<property name="ConsentRequired" type="b" access="read"/>
<property name="MaxMediaVolume" type="i" access="read"/>
</interface><interface name="org.nuxel.Amp.Hooks1">
<method name="PlayFile"><arg type="s" direction="in"/><arg type="b" direction="out"/></method>
<method name="ShowVisualizations"><arg type="b" direction="out"/></method>
<property name="PlayerPid" type="i" access="read"/>
<property name="HeadphonesPlugged" type="b" access="read"/>
<property name="LockVisualizationEnabled" type="b" access="read"/>
<property name="LockVisualizationActive" type="b" access="read"/>
<property name="GainBudget" type="s" access="read"/>
<property name="PlaybackInfo" type="s" access="read"/>
<property name="RecordState" type="s" access="read"/>
</interface></node>"""
V=GLib.Variant
def _vt(v):
    if isinstance(v,bool):return "b"
    if isinstance(v,int):return "i"
    if isinstance(v,float):return "d"
    return "s"


class Mpris:
    def __init__(self,a):
        self.a=a; self.bus=None; self.ids=[]; self.owned=False; self.last={}; self.closed=False
        self.node=Gio.DBusNodeInfo.new_for_xml(XML)
        self.owner=Gio.bus_own_name(Gio.BusType.SESSION,ROOT+".NuxelAmp",Gio.BusNameOwnerFlags.NONE,self.acquired,self.name_acquired,self.name_lost)
    def acquired(self,bus,name):
        if self.closed:return
        if self.bus==bus and self.ids:return
        if self.bus:
            for i in self.ids:self.bus.unregister_object(i)
        self.ids=[]; self.bus=bus
        for iface in self.node.interfaces:
            self.ids.append(bus.register_object(PATH,iface,self.method,self.get,self.set))
    def name_acquired(self,bus,name):
        if self.closed:return
        self.owned=True;self.last={};self.last_media={};self.last_vol={};self.changed()
    def name_lost(self,bus,name):
        self.owned=False;self.last={}
    def close(self):
        self.closed=True;self.owned=False
        if self.bus:
            for i in self.ids: self.bus.unregister_object(i)
        Gio.bus_unown_name(self.owner);self.ids=[];self.bus=None
    def trackid(self):
        return PATH+"/track/t"+str(self.a.generation) if self.a.q.current else PATH+"/TrackList/NoTrack"
    def props(self,iface):
        a=self.a; q=a.q
        if iface==HOOKS:
            try: budget=json.dumps(a.engine.gains(),sort_keys=True) if a.engine else "{}"
            except Exception: budget="{}"
            return {k:V(t,v) for k,t,v in [
                ("PlayerPid","i",int(os.getpid())),
                ("HeadphonesPlugged","b",bool(a.headphones_plugged())),
                ("LockVisualizationEnabled","b",bool(getattr(a,"lock_visual_enabled",False))),
                ("LockVisualizationActive","b",bool(a.lock_visual.active(a.lock_visual_enabled,a.status=="Playing" and a.wants_play))),
                ("GainBudget","s",budget),
                ("PlaybackInfo","s",json.dumps(a.playback_info(),sort_keys=True)),
                ("RecordState","s",json.dumps({"run":getattr(a,"_record_run",""),"inst":getattr(a,"_record_inst","")},sort_keys=True))]}
        if iface==MEDIA:
            return {k:V(t,v) for k,t,v in [
                ("ShowQuickSettingsPlayer","b",bool(getattr(a,"show_quick_settings_player",True))),
                ("ExtendedVolumeEnabled","b",bool(getattr(a,"extended_volume_enabled",False))),
                ("ExtendedVolume","d",float(getattr(a,"extended_volume",0.0)))]}
        if iface==VOLUME:
            snap=a.media_volume_snapshot() if hasattr(a,"media_volume_snapshot") else {}
            return {k:V(t,v) for k,t,v in [
                ("VolumePercent","i",int(snap.get("volume_percent",80))),
                ("EffectivePercent","i",int(snap.get("effective_percent",80))),
                ("ExtendedVolumeAuthorized","b",bool(snap.get("extended_volume_authorized",False))),
                ("ConsentRequired","b",bool(snap.get("consent_required",False))),
                ("MaxMediaVolume","i",int(snap.get("max_media_volume",100)))]}
        if iface==ROOT:
            return {k:V(t,v) for k,t,v in [
                ("CanQuit","b",True),("CanRaise","b",True),("HasTrackList","b",False),
                ("Identity","s","Nuxel Amp"),("DesktopEntry","s","org.nuxel.Amp"),
                ("SupportedUriSchemes","as",["file"]),("SupportedMimeTypes","as",["audio/mpeg","audio/flac","audio/ogg","audio/x-wav"])]}
        meta={"mpris:trackid":V("o",self.trackid())}
        if q.current:
            meta.update({"xesam:title":V("s",a.title),"xesam:artist":V("as",[a.artist] if a.artist else []),"xesam:album":V("s",a.album),"xesam:url":V("s",q.current),"mpris:length":V("x",int(a.duration*1e6))})
            art=(a.artwork_uri() if callable(getattr(a,"artwork_uri",None)) else None)
            if art: meta["mpris:artUrl"]=V("s",str(art))
        return {k:V(t,v) for k,t,v in [
            ("PlaybackStatus","s",a.status),("LoopStatus","s",q.repeat),("Rate","d",1.0),("Shuffle","b",q.shuffle),
            ("Metadata","a{sv}",meta),("Volume","d",a.volume),("Position","x",int(a.engine.timing()[0]*1e6) if a.status!="Stopped" and a.engine else 0),
            ("MinimumRate","d",1.0),("MaximumRate","d",1.0),("CanGoNext","b",bool(q.items and (q.index+1<len(q.items) or q.repeat=="Playlist" or q.shuffle))),
            ("CanGoPrevious","b",bool(q.items)),("CanPlay","b",bool(q.items) and not a.interruption.active),("CanPause","b",a.loaded and a.status in ("Playing","Paused")),
            ("CanSeek","b",a.duration>0 and a.status!="Stopped"),("CanControl","b",True)]}
    def get(self,c,s,p,i,n): return self.props(i).get(n)
    def set(self,c,s,p,i,n,v):
        x=v.unpack(); a=self.a
        if n=="Volume": a.vol.set_value(max(0,min(1,x))); a.change_volume(a.vol)
        elif n=="Shuffle": a.shuffle.set_active(x)
        elif n=="LoopStatus" and x in ("None","Track","Playlist"): a.set_repeat(x)
        elif n=="Rate" and x==1.0: pass
        else: return False
        return True
    def method(self,c,s,p,i,n,args,inv):
        a=self.a; args=args.unpack()
        try:
            if i==VISUAL and n=="GetFrame":
                inv.return_value(V("(bsayay)",a.lock_frame()));return
            if i==HOOKS and n=="PlayFile":
                # Local audio only; the file must exist and be a regular file.
                from .model import local_path
                p=local_path(str(args[0])) if args else None
                if not p or not p.is_file(): inv.return_value(V("(b)",(False,)));return
                a.add_paths([str(args[0])],True); inv.return_value(V("(b)",(True,)));return
            if i==HOOKS and n=="ShowVisualizations":
                a.lock_visual_enabled=True; a.save(); a.visibility(); a.changed()
                inv.return_value(V("(b)",(True,)));return
            if i==VOLUME and n in ("Step","Request"):
                if n=="Step":
                    snap=a.media_volume_step(int(args[0]) if args else 1)
                else:
                    snap=a.media_volume_request(float(args[0]) if args else 0.0)
                out={k:V(_vt(v),v) for k,v in snap.items() if not isinstance(v,(dict,list))}
                inv.return_value(V("(a{sv})",(out,)));return
            if i==ROOT:
                if n=="Raise": a.activate()
                elif n=="Quit": a.quit()
            elif n=="Seek": a.seek(a.engine.timing()[0]+args[0]/1e6)
            elif n=="SetPosition":
                if args[0]==self.trackid(): a.seek(args[1]/1e6)
            elif n=="OpenUri":
                from .model import local_path
                if not local_path(args[0]).is_file():raise ValueError("Only readable local audio is supported")
                a.add_paths([args[0]],True)
            else:
                {"Next":a.next,"Previous":a.previous,"Pause":a.pause,"PlayPause":a.toggle,"Stop":a.stop,"Play":a.play}[n]()
            inv.return_value(None)
        except Exception as e: inv.return_dbus_error(ROOT+".Error.Failed",str(e))
    def changed(self):
        if self.bus and self.owned:
            props=self.props(PLAYER); props.pop("Position",None)
            delta={k:v for k,v in props.items() if k not in self.last or not v.equal(self.last[k])}
            self.last=props
            if delta:self.bus.emit_signal(None,PATH,"org.freedesktop.DBus.Properties","PropertiesChanged",V("(sa{sv}as)",(PLAYER,delta,[])))
        if self.bus and self.owned:
            m=self.props(MEDIA)
            mdelta={k:v for k,v in m.items() if k not in getattr(self,"last_media",{}) or not v.equal(getattr(self,"last_media",{})[k])}
            self.last_media=m
            if mdelta:self.bus.emit_signal(None,PATH,"org.freedesktop.DBus.Properties","PropertiesChanged",V("(sa{sv}as)",(MEDIA,mdelta,[])))
        if self.bus and self.owned:
            try:
                v=self.props(VOLUME)
                vd={k:x for k,x in v.items() if k not in getattr(self,"last_vol",{}) or not x.equal(getattr(self,"last_vol",{})[k])}
                self.last_vol=v
                if vd:self.bus.emit_signal(None,PATH,"org.freedesktop.DBus.Properties","PropertiesChanged",V("(sa{sv}as)",(VOLUME,vd,[])))
            except Exception: pass
    def seeked(self,seconds):
        if self.bus and self.owned: self.bus.emit_signal(None,PATH,PLAYER,"Seeked",V("(x)",(int(seconds*1e6),)))
