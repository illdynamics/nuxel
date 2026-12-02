import gi
import struct
from .analysis_pcm import PCMAnalyzer, RATE
gi.require_version("Gst","1.0")
from gi.repository import Gst
Gst.init(None)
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
        # Extended-volume gain (1.0..2.0) + F32 soft-knee limiter (clipping
        # prevention).  playbin3 volume carries 0..100%; boost carries the
        # 100..200% portion.  F32 processing preserves intermediate headroom.
        self.preboostconv=self.make("audioconvert")
        self.preboostcaps=self.make("capsfilter")
        self.preboostcaps.set_property("caps",Gst.Caps.from_string("audio/x-raw,format=F32LE,layout=interleaved"))
        self.boost=self.make("volume")
        self.limiter=self.make("audiodynamic")
        self.limiter.set_property("mode", 0)
        self.limiter.set_property("characteristics", 1)
        self.limiter.set_property("ratio", 20.0)
        self.limiter.set_property("threshold", 0.85)
        self.postboostconv=self.make("audioconvert")
        self._normal=0.8
        self._boost=1.0
        self.spec=self.make("spectrum")
        self.spec.set_property("bands",24); self.spec.set_property("threshold",-60)
        self.spec.set_property("interval",50*Gst.MSECOND); self.spec.set_property("post-messages",False)
        self.tee=self.make("tee")
        self.mainq=self.make("queue")
        self.tapq=self.make("queue"); self.tapq.set_property("leaky",2); self.tapq.set_property("max-size-buffers",2); self.tapq.set_property("max-size-bytes",0); self.tapq.set_property("max-size-time",0)
        self.valve=self.make("valve"); self.valve.set_property("drop",True); self.valve.set_property("drop-mode",2)
        tapconvert=self.make("audioconvert"); tapresample=self.make("audioresample"); caps=self.make("capsfilter")
        caps.set_property("caps",Gst.Caps.from_string(f"audio/x-raw,format=F32LE,channels=1,rate={RATE},layout=interleaved"))
        self.pcm=self.make("appsink"); self.pcm.set_property("max-buffers",1); self.pcm.set_property("drop",True); self.pcm.set_property("sync",False); self.pcm.set_property("async",False); self.pcm.set_property("wait-on-eos",False)
        self.pcm_enabled=False; self.analyzer=PCMAnalyzer()
        elements=[self.convert,self.pre,self.eq,self.pan,self.preboostconv,self.preboostcaps,self.boost,self.limiter,self.postboostconv,self.spec,self.tee,self.mainq]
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
        self.analyzer.reset()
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
    def volume(self,value):
        """Logical 0..2.0 -> playbin3 normal (0..1) + boost (1..2), once each."""
        v=float(max(0.0,min(2.0,value)))
        if v<=1.0:
            self._normal=v; self._boost=1.0
        else:
            self._normal=1.0; self._boost=v
        self.player.set_property("volume",self._normal)
        self.boost.set_property("volume",self._boost)
    def balance(self,value): self.pan.set_property("panorama",float(value))
    def eq_update(self, enabled, gains, preamp):
        self.pre.set_property("volume",10**(preamp/20) if enabled else 1.0)
        for i,g in enumerate(gains): Gst.ChildProxy.get_child_by_index(self.eq,i).set_property("gain",float(g if enabled else 0))
    def visual(self,on,pcm=False):
        self.spec.set_property("post-messages",False)
        pcm=bool(on and pcm)
        if pcm!=self.pcm_enabled:
            self.pcm_enabled=pcm; self.valve.set_property("drop",not pcm)
            if not pcm:self.pcm.emit("try-pull-sample",0);self.analyzer.reset()
    def analysis_frame(self):
        if not self.pcm_enabled:return None
        sample=self.pcm.emit("try-pull-sample",0)
        if not sample:return None
        buf=sample.get_buffer(); size=buf.get_size()//4
        if not size:return None
        n=min(size,4096);raw=buf.extract_dup((size-n)*4,n*4)
        return self.analyzer.feed(struct.unpack("<%df"%n,raw))
    def waveform(self):
        frame=self.analysis_frame()
        return frame[1] if frame else None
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
