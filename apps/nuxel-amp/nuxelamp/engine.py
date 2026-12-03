import gi
import struct
gi.require_version("Gst","1.0")
from gi.repository import Gst
Gst.init(None)
# The custom stereo-linked look-ahead peak limiter ("amp_limiter") keeps
# boosted (>100%) playback from clipping.  It is a pure-Python GStreamer
# element registered by limiter.py and is the preferred stage; if it cannot
# load for any reason we fall back to the native `audiodynamic` LIMITER.
try:
    from .limiter import Limiter  # noqa: F401  (registers "amp_limiter")
    LIMITER_ELEMENT = "amp_limiter"
except Exception:  # pragma: no cover - the stage is mandatory for boost
    LIMITER_ELEMENT = "audiodynamic"
FREQS=(60,170,310,600,1000,3000,6000,12000,14000,16000)
class Engine:
    def __init__(self, callback):
        self.callback=callback
        self.player=Gst.ElementFactory.make("playbin3")
        if not self.player: raise RuntimeError("Missing GStreamer playbin3")
        self.player.set_property("flags", 2) # audio only; no video/text
        self.filter=Gst.Bin.new("amp-dsp")
        self.convert=self.make("audioconvert")
        self.pre=self.make("volume")
        self.eq=self.make("equalizer-nbands"); self.eq.set_property("num-bands",10)
        for i,f in enumerate(FREQS):
            band=Gst.ChildProxy.get_child_by_index(self.eq,i); band.set_property("freq",float(f))
            band.set_property("bandwidth",float(max(60,f*.7)))
        self.pan=self.make("audiopanorama")
        # Software gain stage kept at unity (the sink carries the 0..250% level).  `volume-transition`
        # smoothers click-free step changes; at <=100% it is exactly 1.0 so
        # normal listening stays bit-transparent.
        self.boost=self.make("volume")
        try: self.boost.set_property("volume-transition", True)
        except (TypeError, AttributeError): pass
        # Stereo-linked look-ahead peak limiter (or audiodynamic fallback) with
        # a ~-1 dBFS ceiling.  This is what makes >100% safe instead of a
        # clipped square-wave.
        self.limiter=self.make(LIMITER_ELEMENT)
        if LIMITER_ELEMENT=="audiodynamic":
            self.limiter.set_property("mode", 1)             # limiter
            self.limiter.set_property("characteristics", 0)  # hard knee
            self.limiter.set_property("ratio", 20.0)
            self.limiter.set_property("threshold", 0.89)     # ~-1 dBFS
        self._normal=0.8
        self._boost=1.0
        self._logical=80
        self.spec=self.make("spectrum")
        self.spec.set_property("bands",24); self.spec.set_property("threshold",-60)
        self.spec.set_property("interval",50*Gst.MSECOND); self.spec.set_property("post-messages",False)
        self.tee=self.make("tee")
        self.mainq=self.make("queue")
        self.tapq=self.make("queue"); self.tapq.set_property("leaky",2); self.tapq.set_property("max-size-buffers",2); self.tapq.set_property("max-size-bytes",0); self.tapq.set_property("max-size-time",0)
        self.valve=self.make("valve"); self.valve.set_property("drop",True); self.valve.set_property("drop-mode",2)
        tapconvert=self.make("audioconvert"); tapresample=self.make("audioresample"); caps=self.make("capsfilter")
        caps.set_property("caps",Gst.Caps.from_string("audio/x-raw,format=F32LE,channels=1,rate=8000,layout=interleaved"))
        self.pcm=self.make("appsink"); self.pcm.set_property("max-buffers",1); self.pcm.set_property("drop",True); self.pcm.set_property("sync",False); self.pcm.set_property("async",False); self.pcm.set_property("wait-on-eos",False)
        self.pcm_enabled=False
        elements=[self.convert,self.pre,self.eq,self.pan,self.boost,self.limiter,self.spec,self.tee,self.mainq]
        branch=[self.tapq,self.valve,tapconvert,tapresample,caps,self.pcm]
        for x in elements+branch: self.filter.add(x)
        for a,b in list(zip(elements,elements[1:]))+list(zip(branch,branch[1:]))+[(self.tee,self.tapq)]:
            if not a.link(b): raise RuntimeError("Could not link DSP")
        for name,e,pad in [("sink",elements[0],"sink"),("src",elements[-1],"src")]:
            ghost=Gst.GhostPad.new(name,e.get_static_pad(pad)); ghost.set_active(True); self.filter.add_pad(ghost)
        self.player.set_property("audio-filter",self.filter)
        self.player.set_property("volume",self._normal)
        self.boost.set_property("volume",self._boost)
        self.bus=self.player.get_bus(); self.bus.add_signal_watch(); self.bus.connect("message",self.message)
    def make(self,name):
        e=Gst.ElementFactory.make(name)
        if not e: raise RuntimeError("Missing GStreamer plugin: "+name)
        return e
    def load(self,uri):
        self.player.set_state(Gst.State.NULL)
        self.bus.set_flushing(True); self.bus.set_flushing(False)
        self.player.set_property("uri",uri)
        self.play()
    def play(self): self.player.set_state(Gst.State.PLAYING)
    def pause(self): self.player.set_state(Gst.State.PAUSED)
    def stop(self):
        self.player.set_state(Gst.State.NULL)
        self.bus.set_flushing(True); self.bus.set_flushing(False)
    def close(self): self.stop(); self.bus.remove_signal_watch()
    def seek(self,seconds):
        return self.player.seek_simple(Gst.Format.TIME,Gst.SeekFlags.FLUSH|Gst.SeekFlags.KEY_UNIT,int(max(0,seconds)*Gst.SECOND))
    def timing(self):
        a,p=self.player.query_position(Gst.Format.TIME); b,d=self.player.query_duration(Gst.Format.TIME)
        return (max(0,p)/Gst.SECOND if a else 0,max(0,d)/Gst.SECOND if b else 0)
    @staticmethod
    def split(percent):
        """Logical 0..250 -> (playbin volume 0..1, software gain always 1.0).

        The PipeWire default sink is the single gain element for the whole
        0..250% range (see nuxel-media-volume), so the player never double
        amplifies: it saturates playbin at 100% and leaves the software
        `boost` stage at unity.  The limiter stays in the chain as best-effort
        clipping protection for material that is already near 0 dBFS.
        """
        v=float(max(0.0,min(250.0,float(percent))))
        return min(v,100.0)/100.0, 1.0
    def logical_volume(self,percent):
        """Apply a logical media volume 0..250 ONCE (no double amplification).

        <=100%: playbin volume only (bit-transparent normal listening).
        >100% : playbin volume saturates at 1.0; the sink carries the boost,
                so the player gain stays exactly 1.0 (no stack with the sink).
        """
        try: pct=int(round(float(percent)))
        except (TypeError,ValueError): pct=80
        pct=max(0,min(250,pct))
        normal,boost=self.split(pct)
        self._logical=pct
        if abs(normal-self._normal)>1e-6:
            self._normal=normal; self.player.set_property("volume",normal)
        if abs(boost-self._boost)>1e-6:
            self._boost=boost; self.boost.set_property("volume",boost)
        return pct
    # 0..1 compatibility wrapper used by older call sites
    def volume(self,value):
        v=float(value)
        return self.logical_volume(v*100.0 if v<=1.0 else v)
    def gains(self):
        return {"logical_percent":self._logical,"playbin_volume":self._normal,
                "software_gain":self._boost,"limiter_element":LIMITER_ELEMENT}
    def balance(self,value): self.pan.set_property("panorama",float(value))
    def eq_update(self, enabled, gains, preamp):
        self.pre.set_property("volume",10**(preamp/20) if enabled else 1.0)
        for i,g in enumerate(gains): Gst.ChildProxy.get_child_by_index(self.eq,i).set_property("gain",float(g if enabled else 0))
    def visual(self,on,pcm=False):
        self.spec.set_property("post-messages",bool(on))
        pcm=bool(on and pcm)
        if pcm!=self.pcm_enabled:
            self.pcm_enabled=pcm; self.valve.set_property("drop",not pcm)
            if not pcm:self.pcm.emit("try-pull-sample",0)
    def waveform(self):
        if not self.pcm_enabled:return None
        sample=self.pcm.emit("try-pull-sample",0)
        if not sample:return None
        buf=sample.get_buffer(); size=buf.get_size()//4
        if not size:return None
        n=min(size,128); raw=buf.extract_dup((size-n)*4,n*4); vals=struct.unpack("<%df"%n,raw)
        return [vals[min(n-1,i*n//128)] for i in range(128)]
    def message(self,bus,msg):
        t=msg.type
        if t==Gst.MessageType.ERROR:
            err,debug=msg.parse_error(); self.callback("error",err.message)
        elif t==Gst.MessageType.EOS: self.callback("eos",None)
        elif t==Gst.MessageType.TAG:
            tags=msg.parse_tag(); data={}
            for key in ("title","artist","album","bitrate","audio-codec"):
                if tags.get_tag_size(key): data[key]=tags.get_value_index(key,0)
            self.callback("tags",data)
        elif t==Gst.MessageType.STATE_CHANGED and msg.src==self.player:
            old,new,pending=msg.parse_state_changed(); self.callback("state",new)
        elif t==Gst.MessageType.ELEMENT:
            s=msg.get_structure()
            if s and s.get_name()=="spectrum":
                try:
                    v=s.get_value("magnitude"); self.callback("spectrum",[float(x) for x in v])
                except (TypeError,ValueError,AttributeError):
                    try:
                        v=s.get_value("magnitude"); self.callback("spectrum",[float(Gst.ValueList.get_value(v,i)) for i in range(Gst.ValueList.get_size(v))])
                    except (TypeError,ValueError,AttributeError): pass
