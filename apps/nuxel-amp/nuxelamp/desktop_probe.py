"""Native desktop smoke probe; exercises real GTK/GStreamer with a fake sink.

No hardware is touched: audio goes to a clocked fakesink. Production UI state must advance from real decoded PCM.
"""
import math
import struct
import time
import wave
from pathlib import Path


def run(progress=lambda stage: None):
    progress('Importing GTK/GStreamer')
    from .app import Amp, GLib, Gst, HOME, LINUX, Gdk, Gio
    from .studio import PRESETS
    assert not LINUX, 'Use tests/runtime_smoke.py for Linux'
    tone=Path(HOME)/'tone test é.wav'
    tone.parent.mkdir(parents=True,exist_ok=True)
    with wave.open(str(tone),'wb') as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(16000)
        f.writeframes(b''.join(struct.pack('<h',int(12000*math.sin(2*math.pi*440*i/16000))) for i in range(16000*90)))
    app=Amp(); errors=[]; completed=[]; spectrum=[]; gst_errors=[]; ctx=GLib.MainContext.default()
    def until(pred,label,timeout=30):
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            if pred():return
            if ctx.pending():
                ctx.iteration(False)
            else:
                time.sleep(.01)
        pos,dur=(app.engine.timing() if app.engine else (0,0))
        raise AssertionError(f'Timeout: {label} status={app.status} pos={pos:.2f} dur={dur:.2f} gst_errors={gst_errors[-3:]}')
    def exercise():
        try:
            assert app.engine and app.win.get_decorated()
            assert app.mpris is None and app.session_lock is None
            assert len(PRESETS)==14
            progress('Native bridge registration')
            until(lambda:app.native_media is not None,'native media bridge')
            sink=Gst.ElementFactory.make('fakesink'); assert sink
            sink.set_property('sync',True); app.engine.player.set_property('audio-sink',sink)
            original=app.engine.callback
            def event(kind,value):
                if kind=='spectrum':spectrum.append(value)
                if kind=='error':gst_errors.append(value)
                original(kind,value)
            app.engine.callback=event
            progress('Clocked WAV playback')
            files=Gdk.FileList.new_from_array([Gio.File.new_for_path(str(tone))])
            assert app.file_drop.emit('drop',files,0.,0.), 'native file drop rejected'
            assert len(app.q.items)==1
            until(lambda:app.status=='Playing','WAV decode')
            progress('Live compact spectrum from production visual timer')
            until(lambda:app.visual_timer and max(app.visual_state.levels)>.1,'live spectrum')
            progress('Studio render and transport controls')
            app.toggle_studio(); assert app.studio.opened
            phase=app.studio_state.phase
            until(lambda:app.studio_state.phase!=phase and max(map(abs,app.studio_state.wave))>.02,'live Studio PCM/phase')
            waves=[list(app.studio_state.wave)]
            visual_frames=len(app.visual_state.history)
            assert visual_frames>=1
            assert app.visual_active
            progress('Native metadata publication')
            until(lambda:app.native_media.last is not None and app.native_media.last[0]==1,'native metadata publication')
            from .studio import draw as draw_preset
            import cairo
            surface=cairo.ImageSurface(cairo.FORMAT_ARGB32,320,200)
            cr=cairo.Context(surface)
            images=set()
            import hashlib
            for name in PRESETS:
                app.studio_preset=name
                draw_preset(cr,320,200,app.studio_state,app.visual_state.levels,name)
                surface.flush()
                images.add(hashlib.sha256(bytes(surface.get_data())).hexdigest())
            assert len(images)==len(PRESETS), 'Studio presets produced identical rendered frames'
            app.studio.hide(); assert not app.studio.bottom.get_visible()
            app.studio.reveal(); app.exit_studio()
            app.toggle_fullscreen();app.escape_view()
            from .native_media import dispatch
            dispatch(app,2);until(lambda:app.status=='Paused','pause')
            until(lambda:app.native_media.last[0]==2,'native paused state')
            app.play();until(lambda:app.status=='Playing','resume')
            app.stop();assert app.status=='Stopped'
            completed.append((len(waves),visual_frames))
        except BaseException as e:errors.append(e)
        finally:app.quit()
        return False
    app.connect('activate',lambda *_:GLib.idle_add(exercise))
    app.run(['nuxel-amp-probe'])
    if errors:raise errors[0]
    assert completed,'Probe did not run'
    waves,visual_frames=completed[0]
    return {'pcm_frames':waves,'visual_frames':visual_frames}


if __name__ == '__main__':
    import json,sys
    print(json.dumps(run()))
    sys.exit(0)
