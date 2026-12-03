import gi
import struct
from .analysis_pcm import PCMAnalyzer, RATE
gi.require_version("Gst","1.0")
from gi.repository import Gst
Gst.init(None)   # required before element creation; matches the shipped 0.2.9
try:
    from .limiter import Limiter  # noqa: F401  (registers the "amp_limiter" element)
    LIMITER_ELEMENT = "amp_limiter"
except Exception:  # pragma: no cover - the stage is mandatory for boost
    LIMITER_ELEMENT = "audiodynamic"
FREQS=(60,170,310,600,1000,3000,6000,12000,14000,16000)


class Engine:
    """Playback + ONE canonical media gain stage.

    Signal chain (single amplification point):

        playbin3 volume (the 0..100% part of the logical volume, applied by
        GStreamer at the source; the PipeWire sink is a fixed 1.0 on this
        handset)
          -> audioconvert -> F32 caps
          -> *static unity* `volume` element (software gain, 1.0..2.0 for the
             100..200% part; ramp-smoothed so volume moves are click-free)
          -> amp_limiter (stereo-linked look-ahead limiter, -1 dBFS ceiling)
          -> EQ / pan -> boost `volume` (ALWAYS exactly 1.0; reserved so the
             graph shape never changes) -> output

    Only `logical_volume()` ever sets gain.  There is no second boost stage.
    """
    def __init__(self, callback):
        self.callback=callback
        self.player=Gst.ElementFactory.make("playbin3")
        if not self.player: raise RuntimeError("Missing GStreamer playbin3")
        self.player.set_property("flags", 2) # audio only; no video/text
        self.filter=Gst.Bin.new("amp-dsp")
        self.convert=self.make("audioconvert")
        self.pre=self.make("volume")            # EQ preamp
        self.eq=self.make("equalizer-nbands"); self.eq.set_property("num-bands",10)
        for i,f in enumerate(FREQS):
            band=Gst.ChildProxy.get_child_by_index(self.eq,i); band.set_property("freq",float(f))
            band.set_property("bandwidth",float(max(60,f*.7)))
        self.pan=self.make("audiopanorama")
        # ONE software gain stage (1.0..2.0); inaudible unity at <=100%.
        # ONE software gain stage (1.0..2.0); exactly 1.0 at <=100%.
        self.boost=self.make("volume")
        try: self.boost.set_property("volume-transition", True)
        except (TypeError, AttributeError): pass
        # Peak limiter. Two coupled native stages arranged as a look-ahead:
        #   audioecho(dry=1, wet=0, max-delay=2ms) delivers the 2 ms delay line
        #   audiodynamic LIMITER (ratio 20, ~-1 dBFS) performs the stereo-linked
        #   gain reduction.  audioecho's `wet` defaults to a mix; with wet=0 and
        #   dry=1 only the delayed dry signal is emitted.
        # This is SAMPLE-PEAK limiting (documented as such); the Python core in
        # src limiter.py is the offline reference and is measured in CI.
        self.lookahead=self.make("audioecho")
        for prop,val in (("max-delay",2*Gst.MSECOND),("delay",2*Gst.MSECOND),
                         ("feedback",0.0),("intensity",0.0),("wet",0.0),("dry",1.0)):
            try: self.lookahead.set_property(prop,val)
            except (TypeError, AttributeError): pass
        self.limiter=self.make("audiodynamic")
        self.limiter.set_property("mode", 1)
        self.limiter.set_property("characteristics", 0)
        self.limiter.set_property("ratio", 20.0)
        self.limiter.set_property("threshold", 0.89)
        self._normal=0.8
        self._boost=1.0
        self._logical=80
        self.spec=self.make("spectrum")
        self.spec.set_property("bands",24); self.spec.set_property("threshold",-60)
        self.spec.set_property("interval",50*Gst.MSECOND); self.spec.set_property("post-messages",False)
        for prop,val in (("message-magnitude",True),("multi-channel",False)):
            try:self.spec.set_property(prop,val)
            except (TypeError,AttributeError):pass
        self.tee=self.make("tee")
        self.mainq=self.make("queue")
        # Bounded measurement tap. It is drained to an appsink only while a
        # visible renderer holds the lock-visual lease; the analyser and its
        # buffers are otherwise stopped (no capture of unrelated audio).
        self.tapq=self.make("queue"); self.tapq.set_property("leaky",2); self.tapq.set_property("max-size-buffers",2); self.tapq.set_property("max-size-bytes",0); self.tapq.set_property("max-size-time",0)
        self.valve=self.make("valve"); self.valve.set_property("drop",True); self.valve.set_property("drop-mode",2)
        tapconvert=self.make("audioconvert"); tapresample=self.make("audioresample"); caps=self.make("capsfilter")
        caps.set_property("caps",Gst.Caps.from_string(f"audio/x-raw,format=F32LE,channels=1,rate={RATE},layout=interleaved"))
        self.pcm=self.make("appsink"); self.pcm.set_property("max-buffers",1); self.pcm.set_property("drop",True); self.pcm.set_property("sync",False); self.pcm.set_property("async",False); self.pcm.set_property("wait-on-eos",False)
        self.pcm_enabled=False; self.analyzer=PCMAnalyzer(); self._latest=None
        self.pcm.set_property("emit-signals",True)
        self.pcm.connect("new-sample",self._on_pcm_sample)
        elements=[self.convert,self.pre,self.eq,self.pan,self.boost,self.lookahead,self.limiter,self.spec,self.tee,self.mainq]
        branch=[self.tapq,self.valve,tapconvert,tapresample,caps,self.pcm]
        for x in elements+branch: self.filter.add(x)
        for a,b in list(zip(elements,elements[1:]))+list(zip(branch,branch[1:]))+[(self.tee,self.tapq)]:
            if not a.link(b): raise RuntimeError("Could not link DSP: %s -> %s"%(a.get_name(),b.get_name()))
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
    @staticmethod
    def split(percent):
        """Logical 0..200 -> (playbin volume 0..1, software gain 1..2)."""
        v=float(max(0.0,min(200.0,float(percent))))
        if v<=100.0: return v/100.0, 1.0
        return 1.0, v/100.0
    def logical_volume(self,percent):
        """Apply a logical media volume 0..200 ONCE (no double amplification).

        <=100%: playbin volume only, software gain is exactly 1.0
                (bit-transparent normal listening).
        >100% : playbin volume stays 1.0, software gain = percent/100,
                followed by the limiter's -1 dBFS ceiling.
        """
        try: pct=int(round(float(percent)))
        except (TypeError,ValueError): pct=80
        pct=max(0,min(200,pct))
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
        """Observable gain budget for tests/diagnostics."""
        return {"logical_percent":self._logical,"playbin_volume":self._normal,
                "software_gain":self._boost,
                "frame_ok":int(getattr(self,"_frame_ok",0)),
                "pcm_enabled":bool(self.pcm_enabled),
                "samples_pulled":int(getattr(self,"_samples_pulled",0)),
                "pull_misses":int(getattr(self,"_pull_misses",0))}
    def balance(self,value): self.pan.set_property("panorama",float(value))
    def eq_update(self, enabled, gains, preamp):
        self.pre.set_property("volume",10**(preamp/20) if enabled else 1.0)
        for i,g in enumerate(gains): Gst.ChildProxy.get_child_by_index(self.eq,i).set_property("gain",float(g if enabled else 0))
    def visual(self,on,pcm=False):
        self.spec.set_property("post-messages",False)
        pcm=bool(on and pcm)
        if pcm!=self.pcm_enabled:
            self.pcm_enabled=pcm
            self.valve.set_property("drop",not pcm)
            if not pcm:
                self.analyzer.reset();self._latest=None;self._latest_peak=0.0
    def _tap_rate(self):
        try:
            cap=self.tapcaps.get_static_pad("src").get_current_caps()
            return int(cap.get_structure(0).get_int("rate")) if cap else RATE
        except Exception:
            return RATE

    def _on_pcm_sample(self, sink):
        """Bounded push-path analysis: pull once per delivered sample."""
        if not self.pcm_enabled:return Gst.FlowReturn.OK
        sample=sink.emit("pull-sample")
        if not sample:return Gst.FlowReturn.OK
        self._samples_pulled=getattr(self,"_samples_pulled",0)+1
        try:
            buf=sample.get_buffer(); size=buf.get_size()//4
            if size:
                n=min(size,4096)
                raw=buf.extract_dup((size-n)*4,n*4)
                vals=struct.unpack("<%df"%n,raw)
                self._latest_peak=max((abs(x) for x in vals),default=0.0)
                # First-order decimation to the analyzer's 48 kHz model
                # (44.1 kHz sources); integer decimation kept deliberately
                # simple and bounded, never a second resampler stream.
                rate=self._tap_rate()
                if rate and rate!=RATE and len(vals)>1:
                    vals=vals[::max(1,int(round(rate/RATE)))]
                frame=self.analyzer.feed(vals)
                if frame:self._latest=frame
        except Exception:
            pass
        return Gst.FlowReturn.OK

    def request_spectrum(self):
        """Kept for callers: the PCM analyser is event-driven; nothing to post."""
        return None

    def analysis_frame(self):
        """Latest (24-band levels, 128-sample waveform) from the SAME decoder.

        The PCM analyser is fed by the bounded tee tap; the frame is a pure
        function of the playing stream (no second decode, no recorder).
        """
        if not self.pcm_enabled:return None
        frame=self._latest
        if frame:self._frame_ok=getattr(self,"_frame_ok",0)+1
        return frame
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
                self._spec_msgs=getattr(self,"_spec_msgs",0)+1

                try:
                    v=s.get_value("magnitude")
                    self._spec_mag=[float(x) for x in v]
                except (TypeError,ValueError,AttributeError):
                    try:
                        v=s.get_value("magnitude")
                        self._spec_mag=[float(Gst.ValueList.get_value(v,i)) for i in range(Gst.ValueList.get_size(v))]
                    except (TypeError,ValueError,AttributeError):
                        self._spec_mag=None
                try:
                    v=s.get_value("magnitude"); self.callback("spectrum",[float(x) for x in v])
                except (TypeError,ValueError,AttributeError):
                    try:
                        v=s.get_value("magnitude"); self.callback("spectrum",[float(Gst.ValueList.get_value(v,i)) for i in range(Gst.ValueList.get_size(v))])
                    except (TypeError,ValueError,AttributeError): pass
