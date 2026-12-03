"""Native desktop smoke probe; exercises real GTK/GStreamer with a fake sink."""
import math
import struct
import time
import wave
from pathlib import Path


def run():
    from .app import Amp, GLib, Gst, HOME, LINUX
    from .studio import PRESETS
    assert not LINUX, 'Use tests/runtime_smoke.py for Linux'
    tone=Path(HOME)/'tone test é.wav'
    tone.parent.mkdir(parents=True,exist_ok=True)
    with wave.open(str(tone),'wb') as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(16000)
        f.writeframes(b''.join(struct.pack('<h',int(12000*math.sin(2*math.pi*440*i/16000))) for i in range(16000*12)))
    app=Amp(); errors=[]; completed=[]; ctx=GLib.MainContext.default()
    def until(pred,label,timeout=8):
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            while ctx.pending():ctx.iteration(False)
            if pred():return
            time.sleep(.01)
        raise AssertionError('Timeout: '+label)
    def exercise():
        try:
            assert app.engine and app.win.get_decorated()
            assert app.mpris is None and app.session_lock is None
            assert len(PRESETS)==14
            until(lambda:app.native_media is not None,'native media bridge')
            sink=Gst.ElementFactory.make('fakesink'); assert sink
            sink.set_property('sync',True); app.engine.player.set_property('audio-sink',sink)
            frames=[]; original=app.engine.callback
            def event(kind,value):
                if kind=='spectrum':frames.append(value)
                original(kind,value)
            app.engine.callback=event
            app.add_paths([str(tone)],True)
            until(lambda:app.status=='Playing','WAV decode')
            until(lambda:app.native_media.last is not None and app.native_media.last[0]==1,'native metadata publication')
            app.engine.visual(True);app.visual_active=True
            until(lambda:any(len(v)==24 and max(v)>-60 for v in frames),'spectrum')
            app.toggle_studio(); assert app.studio.opened
            app.studio.hide(); assert not app.studio.bottom.get_visible()
            app.studio.reveal();
            # Enable the real waveform tap explicitly: a CI GUI may not have focus.
            app.engine.visual(True,True); app.pcm_active=True
            until(lambda:app.engine.waveform() is not None or any(abs(v)>.04 for v in app.studio_state.wave),'PCM tap')
            app.exit_studio()
            from .native_media import dispatch
            dispatch(app,2);until(lambda:app.status=='Paused','pause')
            until(lambda:app.native_media.last[0]==2,'native paused state')
            app.play();until(lambda:app.status=='Playing','resume')
            app.stop();assert app.status=='Stopped'
            completed.append(True)
        except BaseException as e:errors.append(e)
        finally:app.quit()
        return False
    app.connect('activate',lambda *_:GLib.idle_add(exercise))
    app.run(['nuxel-amp-probe'])
    if errors:raise errors[0]
    assert completed,'Probe did not run'
