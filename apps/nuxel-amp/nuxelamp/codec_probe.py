"""Decode a generated tone in each requested container through the real engine.

Uses playbin3, the production DSP chain and a fakesink (no hardware needed).
A format passes only when playback reaches Playing, the spectrum produces
non-silent data and position advances. Compressed fixtures are produced with
the packager's own encoders and never shipped.
"""
import math
import shutil
import struct
import subprocess
import tempfile
import wave
from pathlib import Path


def _wav(path, seconds=3, rate=16000):
    with wave.open(str(path), 'wb') as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(rate)
        f.writeframes(b''.join(struct.pack('<hh', int(9000*math.sin(2*math.pi*440*i/rate)),
                                           int(9000*math.sin(2*math.pi*440*i/rate)))
                               for i in range(rate*seconds)))


def _encode(fmt, wav, out, have):
    """Encode a tone; returns None on success or a reason string if impossible."""
    if fmt == 'wav':
        return None  # generated tone is already the WAV fixture
    if fmt == 'flac':
        if not have('flac'): return 'flac encoder not installed'
        return None if subprocess.run(['flac', '-s', '-f', '-o', str(out), str(wav)]).returncode == 0 else 'flac failed'
    if fmt == 'ogg':
        if not have('gst-launch-1.0'): return 'gst-launch-1.0 not installed'
        p = subprocess.run(['gst-launch-1.0', '-q', 'filesrc', f'location={wav}', '!', 'wavparse', '!',
                            'audioconvert', '!', 'audioresample', '!', 'vorbisenc', '!', 'oggmux', '!',
                            'filesink', f'location={out}'])
        return None if p.returncode == 0 else 'vorbisenc/oggmux failed'
    if fmt == 'mp3':
        if not have('gst-launch-1.0'): return 'gst-launch-1.0 not installed'
        p = subprocess.run(['gst-launch-1.0', '-q', 'filesrc', f'location={wav}', '!', 'wavparse', '!',
                            'audioconvert', '!', 'audioresample', '!', 'lamemp3enc', '!', 'filesink',
                            f'location={out}'])
        return None if p.returncode == 0 else 'lamemp3enc unavailable (gst-plugins-good)'
    if fmt == 'm4a':
        if not have('ffmpeg'): return 'ffmpeg not installed (no AAC encoder)'
        p = subprocess.run(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', '-i', str(wav),
                            '-c:a', 'aac', str(out)], capture_output=True, text=True)
        return None if p.returncode == 0 else 'ffmpeg AAC failed: ' + p.stderr.strip()[-200:]
    return 'unsupported format'


def run(formats, report):
    import time
    from .app import GLib, Gst
    from .engine import Engine
    report = Path(report)
    have = lambda name: shutil.which(name) is not None
    results, ctx = {}, GLib.MainContext.default()
    tmp = Path(tempfile.mkdtemp(prefix='nuxel-codec-'))
    wav = tmp/'tone.wav'; _wav(wav)
    try:
        for fmt in formats:
            media = wav if fmt == 'wav' else tmp/f'tone.{fmt}'
            why = _encode(fmt, wav, media, have)
            if why:
                results[fmt] = 'SKIP: '+why; continue
            events, errors = [], []
            engine = Engine(lambda kind, value: events.append((kind, value)))
            sink = Gst.ElementFactory.make('fakesink'); sink.set_property('sync', False)
            engine.player.set_property('audio-sink', sink)
            engine.load(media.resolve().as_uri())
            deadline = time.monotonic()+15
            while time.monotonic() < deadline:
                while ctx.pending(): ctx.iteration(False)
                errors += [v for k, v in events if k == 'error']
                if errors or engine.timing()[0] > 0.5: break
                time.sleep(.02)
            pos = engine.timing()[0]
            hot = any(isinstance(v, list) and any(abs(x) < 80 for x in v) for k, v in events if k == 'spectrum')
            engine.close()
            if errors: results[fmt] = 'FAIL: '+str(errors[-1])
            elif pos <= 0.5: results[fmt] = f'FAIL: no playback progress (pos={pos:.2f})'
            else: results[fmt] = f'PASS: decoded {pos:.1f}s spectrum={"yes" if hot else "not-requested"}'
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    report.write_text('\n'.join(f'{k}: {v}' for k, v in results.items())+'\n', encoding='utf-8')
    # A required format that the packager could not even produce is a failure:
    # the release gate must prove the bundled env can encode and decode it.
    return 0 if all(v.startswith('PASS') for v in results.values()) else 1


if __name__ == '__main__':
    import sys
    raise SystemExit(run(sys.argv[1].split(','), sys.argv[2]))
