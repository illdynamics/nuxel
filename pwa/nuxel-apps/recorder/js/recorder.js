/* Nuxel Recorder — native-style voice recorder (Nuxel daily-driver polish).
 *
 * Capture uses the real session audio path (host mic authorization +
 * getUserMedia + Web Audio) and the shared 16-bit PCM WAV encoder.  Nothing is
 * faked: the level meter and waveform are computed from actual captured PCM,
 * and the microphone badge reports the global preference from the bridge.
 *
 * Recordings are written as real files under the chosen folder (default set in
 * settings below), indexed in localStorage by PATH, and reconciled with the
 * filesystem on every launch so recordings survive app and system restarts.
 * Existing recordings are never deleted or overwritten by this app.
 */
(function () {
  'use strict';
  var REC_KEY = 'nuxel-recorder-recordings';
  var SET_KEY = 'nuxel-recorder-settings';

  var el = {};
  ['rec','stop','timer','meter','monitor','capability','list','count','export','clear',
   'io-report','path-report','mic-badge','save-loc','save-loc-save',
   'recordings','empty','mic-status','mic-detail','level','rec-label','pause'
  ].forEach(function (id) {
    var node = document.getElementById(id);
    el[id] = node;
    el[id.replace(/-([a-z])/g, function (_m, c) { return c.toUpperCase(); })] = node;
  });

  function load(key, dflt) {
    try { var raw = localStorage.getItem(key); return raw ? JSON.parse(raw) : dflt; }
    catch (e) { return dflt; }
  }
  function save(key, v) { try { localStorage.setItem(key, JSON.stringify(v)); } catch (e) {} }

  var settings = load(SET_KEY, { saveLocation: '/VoiceRecordings', maxSeconds: 3600 });
  var recordings = load(REC_KEY, []);
  var stream = null, ctx = null, node = null, gain = null, startedAt = 0, timerId = null;
  var recording = false, paused = false, pausedAt = 0, pausedTotal = 0;
  var chunks = [];
  var livePeaks = [];
  var liveRms = [];
  var WAVE_BUCKETS = 240;
  var homePath = '/home/nuxel';
  var playing = null;   // { rec, audio, button, wave, raf }
  var micState = 'unknown';

  function bridgeCall(ns, verb, params) {
    if (window.NuxelBridge && typeof window.NuxelBridge.call === 'function') {
      return window.NuxelBridge.call(ns, verb, params).catch(function (e) { return { success: false, error: e && e.message }; });
    }
    var host = window.NuxelHost || (window.parent && window.parent.NuxelHost);
    if (host && typeof host.call === 'function') {
      return host.call(ns + '.' + verb, params || {}).then(function (r) {
        if (r && r.ok === false) return { success: false, error: r.error || 'host unavailable' };
        var text = r && r.text;
        if (typeof text === 'string') {
          try { var parsed = JSON.parse(text); if (parsed && typeof parsed === 'object') return parsed; }
          catch (e) { return { success: false, error: 'invalid host response' }; }
        }
        return r || { success: false, error: 'empty host response' };
      });
    }
    return Promise.resolve({ success: false, offline: true });
  }

  function hostMicAuthorize() {
    var host = window.NuxelHost || (window.parent && window.parent.NuxelHost);
    if (host && typeof host.micAuthorize === 'function') return host.micAuthorize();
    return Promise.resolve({ ok: false, offline: true });
  }

  var toastTimer = null;
  function toast(msg) {
    var t = document.getElementById('toast');
    if (!t) { if (el.ioReport) el.ioReport.textContent = msg; return; }
    t.textContent = msg;
    t.classList.remove('hidden');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { t.classList.add('hidden'); }, 3200);
    if (el.ioReport) el.ioReport.textContent = msg;
  }
  function status(lines) { if (el.pathReport) el.pathReport.textContent = lines.join('\n'); }

  function logicalLocation(value) {
    var v = String(value || '').trim();
    if (!v) return '/VoiceRecordings';
    if (homePath && (v === homePath || v.indexOf(homePath + '/') === 0)) {
      v = v.slice(homePath.length) || '/';
    }
    if (v.charAt(0) !== '/') v = '/' + v;
    return v.replace(/\/+$/, '') || '/';
  }
  function absoluteLocation() {
    var rel = logicalLocation(settings.saveLocation);
    return rel === '/' ? homePath : homePath.replace(/\/$/, '') + rel;
  }
  function showLocation() {
    if (el.saveLoc) el.saveLoc.value = absoluteLocation();
    var resolved = document.getElementById('resolved-path');
    if (resolved) resolved.textContent = 'Saving to ' + absoluteLocation();
  }
  async function resolveHome() {
    var info = await bridgeCall('storage', 'home', {});
    if (info && info.success !== false && info.home) homePath = info.home;
    showLocation();
  }

  function withTimeout(promise, ms, label) {
    return Promise.race([
      promise,
      new Promise(function (_resolve, reject) {
        setTimeout(function () {
          var e = new Error(label || 'operation timed out');
          e.name = 'TimeoutError';
          reject(e);
        }, ms);
      })
    ]);
  }

  // ---- microphone preference (global) ------------------------------------
  async function refreshMicPreference() {
    var st = await bridgeCall('privacy', 'microphone-status', {});
    if (!st || st.success === false) {
      setMicBadge('unknown', 'Microphone state unavailable', 'The bridge did not report the global microphone preference.');
      return st || { success: false };
    }
    var enabled = st.enabled === true || (st.enabled === undefined && st.muted === false);
    if (!st.supported) {
      setMicBadge('bad', 'No capture source', 'The session audio server exposes no microphone source.');
    } else if (!enabled) {
      setMicBadge('bad', 'Microphone disabled', 'Global microphone privacy is off. Enable it in Quick Settings or Settings to record.');
    } else if (st.capture_active) {
      setMicBadge('ok', 'Microphone in use', 'An application is capturing audio right now.');
    } else {
      setMicBadge('ok', 'Microphone enabled', 'Authorized applications may capture audio.');
    }
    return st;
  }
  function setMicBadge(kind, label, detail) {
    micState = kind;
    if (el.micBadge) {
      el.micBadge.textContent = label;
      el.micBadge.className = 'badge ' + (kind === 'ok' ? 'ok' : (kind === 'bad' ? 'bad' : 'warn'));
    }
    if (el.micStatus) {
      el.micStatus.textContent = label;
      el.micStatus.dataset.state = kind;
    }
    if (el.micDetail && detail) el.micDetail.textContent = detail;
  }

  async function probeMicDevices() {
    if (!navigator.mediaDevices || !navigator.mediaDevices.enumerateDevices) return [];
    try {
      var devices = await navigator.mediaDevices.enumerateDevices();
      return devices.filter(function (d) { return d.kind === 'audioinput'; });
    } catch (e) {
      return [];
    }
  }

  async function probeMic(interactive) {
    var lines = [];
    if (el.capability) el.capability.textContent = 'Checking the capture path…';
    var pref = await refreshMicPreference();
    if (pref && pref.uuid && pref.enabled === false && pref.supported) {
      if (el.capability) el.capability.textContent = 'Microphone is disabled by the global privacy preference.';
      return { supported: false, error: 'microphone-disabled' };
    }
    var route = await bridgeCall('audio', 'capture-route', {});
    if (!route || route.success === false || route.available !== true) {
      setMicBadge('bad', 'No capture route', 'The session audio server has not routed a capture source.');
      if (el.capability) el.capability.textContent = 'Recording unavailable: no capture source is routed.';
      if (route && route.reason) lines.push('Reason: ' + route.reason);
      status(lines);
      return { supported: false, error: 'no capture route', route: route || null };
    }
    var inputs = await probeMicDevices();
    if (!inputs.length) {
      setMicBadge('bad', 'No input device', 'No audio input device is exposed to this app.');
      if (el.capability) el.capability.textContent = 'Recording unavailable: no audio input device is exposed.';
      return { supported: false, error: 'no audio input device' };
    }
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setMicBadge('bad', 'Unsupported', 'This webview has no microphone capture API.');
      if (el.capability) el.capability.textContent = 'This webview does not expose a microphone capture API.';
      return { supported: false, error: 'getUserMedia unavailable' };
    }
    try {
      var grant = await hostMicAuthorize();
      if (grant && grant.ok === false && !grant.offline) {
        lines.push('Native microphone authorization failed: ' + (grant.error || 'unknown'));
      }
      stream = await withTimeout(navigator.mediaDevices.getUserMedia({ audio: true }), 8000, 'microphone request timed out');
      setMicBadge('ok', 'Microphone ready', 'The microphone capture stream is open.');
      if (el.capability) el.capability.textContent = 'Microphone ready. Press record to capture audio.';
      lines.push('getUserMedia returned an audio stream.');
      lines.push('Track: ' + (stream.getAudioTracks()[0] && stream.getAudioTracks()[0].label || 'unnamed'));
    } catch (e) {
      setMicBadge('bad', 'Unavailable', 'The microphone could not be opened.');
      if (el.capability) el.capability.textContent = 'Recording unavailable: ' + (e.name || e.message);
      lines.push('getUserMedia failed: ' + (e.name || e.message));
      stream = null;
    }
    status(lines);
    return { supported: !!stream, error: stream ? null : 'no audio stream' };
  }

  function fmt(ms) {
    if (!isFinite(ms) || ms < 0) ms = 0;
    var s = Math.floor(ms / 1000);
    var tenths = Math.floor((ms % 1000) / 100);
    return String(Math.floor(s / 60)).padStart(2, '0') + ':' + String(s % 60).padStart(2, '0') + '.' + tenths;
  }
  function fmtClock(ms) {
    if (!isFinite(ms) || ms < 0) ms = 0;
    var s = Math.round(ms / 1000);
    return String(Math.floor(s / 60)).padStart(2, '0') + ':' + String(s % 60).padStart(2, '0');
  }
  function fmtBytes(n) {
    n = Number(n) || 0;
    if (n < 1024) return n + ' B';
    if (n < 1024 * 1024) return (n / 1024).toFixed(1) + ' KiB';
    return (n / (1024 * 1024)).toFixed(1) + ' MiB';
  }
  function fmtDate(ms) {
    try {
      return new Date(ms).toLocaleString(undefined, {
        day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit'
      });
    } catch (e) { return new Date(ms).toLocaleString(); }
  }

  // ---- waveform / level ---------------------------------------------------
  function downsampleWave(peak, rms) {
    if (peak.length <= WAVE_BUCKETS) return { peak: peak, rms: rms };
    var np = [], nr = [];
    for (var i = 0; i < peak.length; i += 2) {
      np.push(Math.max(peak[i], peak[i + 1] || 0));
      nr.push(Math.sqrt(((rms[i] || 0) * (rms[i] || 0) + (rms[i + 1] || 0) * (rms[i + 1] || 0)) / 2));
    }
    return downsampleWave(np, nr);
  }
  function addWaveBlock(input) {
    var peak = 0, sum = 0;
    for (var i = 0; i < input.length; i++) {
      var v = input[i] || 0, a = v < 0 ? -v : v;
      if (a > peak) peak = a;
      sum += v * v;
    }
    livePeaks.push(Math.min(1, peak));
    liveRms.push(Math.min(1, Math.sqrt(sum / Math.max(1, input.length))));
    var d = downsampleWave(livePeaks, liveRms);
    livePeaks = d.peak; liveRms = d.rms;
  }
  function cssColour(name, fallback) {
    try {
      var v = getComputedStyle(document.documentElement).getPropertyValue(name);
      return (v && v.trim()) || fallback;
    } catch (e) { return fallback; }
  }
  function drawWave(canvas, peak, rms, progress) {
    if (!canvas || !canvas.getContext) return;
    var c = canvas.getContext('2d');
    var w = canvas.width || 600, h = canvas.height || 90;
    var bg = cssColour('--nx-bg-2', '#0c1f18');
    var dim = cssColour('--nx-text-dim', '#8fb3a0');
    var pri = cssColour('--nx-primary', '#3beaa1');
    var acc = cssColour('--nx-accent', '#63f0bd');
    c.clearRect(0, 0, w, h);
    c.fillStyle = bg; c.fillRect(0, 0, w, h);
    // centre line
    c.fillStyle = 'rgba(255,255,255,0.06)';
    c.fillRect(0, Math.floor(h / 2), w, 1);
    var n = Math.max(1, peak.length);
    var bw = Math.max(1, w / n);
    for (var i = 0; i < n; i++) {
      var a = Math.max(0, Math.min(1, peak[i] || 0));
      var r = Math.max(0, Math.min(1, (rms || [])[i] || 0));
      var bh = Math.max(1, a * (h - 10));
      var y = (h - bh) / 2;
      var played = progress != null && (i / n) <= progress;
      c.fillStyle = played ? pri : dim;
      c.globalAlpha = played ? 1 : 0.55;
      c.fillRect(i * bw, y, Math.max(1, bw - 1), bh);
      var rh = Math.max(1, r * (h - 10));
      c.fillStyle = played ? acc : dim;
      c.globalAlpha = played ? 0.9 : 0.30;
      c.fillRect(i * bw, (h - rh) / 2, Math.max(1, bw - 1), rh);
    }
    c.globalAlpha = 1;
    if (progress != null && progress > 0) {
      c.fillStyle = 'rgba(255,255,255,0.85)';
      c.fillRect(Math.min(w - 1, progress * w), 0, 1, h);
    }
  }
  function rebuildLiveMeter() {
    drawWave(el.meter, livePeaks.slice(-WAVE_BUCKETS), liveRms.slice(-WAVE_BUCKETS), null);
  }
  function levelFromInput(input) {
    var sum = 0, peak = 0;
    for (var i = 0; i < input.length; i++) { var v = input[i] || 0; sum += v * v; peak = Math.max(peak, Math.abs(v)); }
    var rms = Math.sqrt(sum / Math.max(1, input.length));
    var db = 20 * Math.log10(Math.max(1e-6, rms));
    var pct = Math.max(0, Math.min(100, Math.round((db + 60) / 60 * 100)));
    return { pct: pct, peak: peak, rms: rms };
  }
  function drawLevel(pct) {
    if (!el.level) return;
    el.level.style.setProperty('--level', pct + '%');
    el.level.dataset.state = pct > 92 ? 'clip' : (pct > 4 ? (recording ? 'active' : 'idle') : 'quiet');
  }

  // ---- record / pause / stop ---------------------------------------------
  function setRecordUI(state) {
    document.body.dataset.recorderState = state;
    if (el.rec) {
      el.rec.textContent = state === 'recording' ? 'Stop' : 'Record';
      el.rec.disabled = (state === 'saving');
      el.rec.setAttribute('aria-pressed', state === 'recording' ? 'true' : 'false');
      el.rec.classList.toggle('recording', state === 'recording');
    }
    if (el.pause) el.pause.disabled = (state !== 'recording' && state !== 'paused');
    if (el.stop) el.stop.disabled = (state !== 'recording' && state !== 'paused');
    if (el.recLabel) el.recLabel.textContent = state === 'recording' ? 'Recording — tap the square to stop'
      : state === 'paused' ? 'Paused' : 'Ready';
  }

  function startRecording() {
    if (!stream) return;
    var AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) { toast('Web Audio is unavailable — recording did not start.'); return; }
    try {
      ctx = new AC();
      if (ctx.state === 'suspended' && ctx.resume) ctx.resume();
      var source = ctx.createMediaStreamSource(stream);
      node = ctx.createScriptProcessor(4096, 1, 1);
      gain = ctx.createGain();
      gain.gain.value = el.monitor && el.monitor.checked ? 1 : 0;
      chunks = [];
      livePeaks = []; liveRms = [];
      rebuildLiveMeter();
      node.onaudioprocess = function (ev) {
        if (paused) return;
        var input = ev.inputBuffer.getChannelData(0);
        chunks.push(new Float32Array(input));
        addWaveBlock(input);
        rebuildLiveMeter();
        drawLevel(levelFromInput(input).pct);
      };
      source.connect(node);
      node.connect(gain);
      gain.connect(ctx.destination);
      recording = true;
      paused = false;
      pausedTotal = 0;
      startedAt = Date.now();
      clearInterval(timerId);
      timerId = setInterval(function () {
        if (paused) return;
        var ms = Date.now() - startedAt - pausedTotal;
        if (el.timer) el.timer.textContent = fmt(ms);
        if (settings.maxSeconds && ms > settings.maxSeconds * 1000) stopRecording();
      }, 100);
      setRecordUI('recording');
      if (el.capability) el.capability.textContent = 'Recording…';
      toast('Recording');
    } catch (e) {
      recording = false;
      toast('Recording failed to start: ' + e.message);
      stopStream();
      setRecordUI('idle');
    }
  }

  function togglePause() {
    if (!recording) return;
    paused = !paused;
    if (paused) {
      pausedAt = Date.now();
      setRecordUI('paused');
      if (el.pause) el.pause.textContent = 'Resume';
    } else {
      pausedTotal += Date.now() - pausedAt;
      setRecordUI('recording');
      if (el.pause) el.pause.textContent = 'Pause';
    }
  }

  async function stopRecording() {
    if (!recording) return;
    recording = false;
    paused = false;
    clearInterval(timerId);
    var durationMs = Date.now() - startedAt - pausedTotal;
    var sampleRate = ctx ? ctx.sampleRate : 48000;
    try { if (node) { node.disconnect(); node.onaudioprocess = null; node = null; } } catch (e) {}
    try { if (gain) { gain.disconnect(); gain = null; } } catch (e) {}
    stopStream();
    setRecordUI('saving');
    if (el.timer) el.timer.textContent = '00:00.0';
    drawLevel(0);
    if (el.pause) el.pause.textContent = 'Pause';
    if (!chunks.length) { toast('No audio captured.'); setRecordUI('idle'); return; }
    var total = chunks.reduce(function (n, c) { return n + c.length; }, 0);
    var flat = new Float32Array(total);
    var off = 0;
    chunks.forEach(function (c) { flat.set(c, off); off += c.length; });
    if (!window.NuxelWav) { toast('WAV encoder did not load — recording was not written.'); setRecordUI('idle'); return; }
    var wav;
    try { wav = window.NuxelWav.encodeWav([flat], sampleRate, [flat]); }
    catch (e) { toast('WAV encoding failed: ' + (e && e.message || e)); setRecordUI('idle'); return; }
    var name = 'Recording ' + new Date().toLocaleDateString(undefined, { day: '2-digit', month: 'short' }) + ' ' +
      new Date().toTimeString().slice(0, 5);
    var fileName = 'recording-' + new Date().toISOString().replace(/[:.]/g, '-') + '.wav';
    var logical = logicalLocation(settings.saveLocation);
    var path = (logical === '/' ? '' : logical) + '/' + fileName;
    var actual = homePath.replace(/\/$/, '') + path;
    var b64 = bytesToB64(wav);
    var peakMax = livePeaks.reduce(function (m, v) { return Math.max(m, v || 0); }, 0);
    var rmsMax = liveRms.reduce(function (m, v) { return Math.max(m, v || 0); }, 0);
    var saved = { id: 'rec-' + Date.now(), name: name, fileName: fileName, path: actual, logicalPath: path,
                  durationMs: durationMs, size: wav.length, at: Date.now(),
                  samples: flat.length, sampleRate: sampleRate,
                  signal: { peak: peakMax, rms: rmsMax, silent: peakMax <= 0.0005 },
                  waveform: { peak: livePeaks, rms: liveRms, buckets: livePeaks.length } };
    var res = await bridgeCall('storage', 'write-file', { path: path, data_b64: b64, overwrite: false });
    if (res && res.success !== false) {
      saved.stored = 'bridge';
      if (res.absolute_path) saved.path = res.absolute_path;
      toast('Saved ' + name + ' (' + fmtBytes(wav.length) + ')');
      try { document.dispatchEvent(new CustomEvent('nuxel:media-changed', { detail: { path: saved.path } })); } catch (e) {}
    } else {
      saved.stored = 'local';
      saved.error = (res && res.error) || 'filesystem write failed';
      save(REC_KEY + ':data:' + saved.id, b64);
      toast('Could not write ' + path + ': ' + saved.error + ' — kept in this session only.');
    }
    recordings.unshift(saved);
    save(REC_KEY, recordings);
    setRecordUI('idle');
    if (el.capability) el.capability.textContent = saved.stored === 'bridge'
      ? 'Saved. Tap the recording to play it.'
      : 'Recording kept in this session only (write failed).';
    renderList();
    refreshMicPreference();
  }

  function stopStream() {
    try { if (stream) { stream.getTracks().forEach(function (t) { t.stop(); }); } } catch (e) {}
    stream = null;
    try { if (ctx) ctx.close(); } catch (e) {}
    ctx = null;
    gain = null;
  }

  // ---- list / playback ----------------------------------------------------
  function wavDuration(rec) {
    if (rec.durationMs) return rec.durationMs / 1000;
    if (rec.size && rec.sampleRate) {
      // 16-bit mono PCM: data bytes / (rate * 2)
      return Math.max(0, (rec.size - 44) / (rec.sampleRate * 2));
    }
    return 0;
  }
  /* The endpoint serves WAV as audio/vnd.wave (RFC 2361).  Some WebKit builds
   * refuse audio/vnd.wave for an <audio> element and report a generic
   * "format not supported" (code 4) even for a valid RIFF/WAVE file; the
   * widely accepted alias is audio/wav, which the recorder now requests
   * explicitly.  (Owner: recordings "unable to play that format".) */
  function mediaUrl(rec) {
    var logical = rec.logicalPath || logicalLocation(rec.path || '');
    // bridgeFetch() prefixes the API base (/api/v1); a leading /api/v1 here
    // would double the version segment and 404 on the live bridge.
    return '/recorder/file?path=' + encodeURIComponent(logical) + '&mime=audio%2Fwav';
  }

  function resolveMediaUrl(rec, options) {
    var bridge = window.NuxelBridge;
    if (!bridge || typeof bridge.bridgeFetch !== 'function') {
      return Promise.reject(new Error('Recorder authorization unavailable'));
    }
    var opts = Object.assign({ cache: 'no-store' }, options || {});
    return bridge.bridgeFetch(mediaUrl(rec), opts).then(function (r) {
      if (!r || !r.ok) throw new Error('HTTP ' + ((r && r.status) || 'error'));
      return r.blob();
    }).then(function (blob) {
      if (!blob || blob.size <= 44) throw new Error('empty audio response');
      return blob;
    });
  }
  function recordingFormat(rec) {
    var path = String((rec && (rec.logicalPath || rec.path || rec.fileName)) || '').toLowerCase();
    var ext = (path.match(/\.([a-z0-9]+)(?:$|\?)/) || [])[1] || '';
    if (ext === 'wav' || ext === 'wave') return 'wav';
    if (ext === 'webm') return 'webm';
    if (ext === 'ogg' || ext === 'oga' || ext === 'opus') return 'ogg';
    if (ext === 'm4a' || ext === 'mp4' || ext === 'aac') return 'mp4';
    if (ext === 'mp3') return 'mp3';
    return rec && rec.mime ? String(rec.mime).split('/').pop().split(';')[0] : 'unknown';
  }

  function waveformFor(rec, canvas) {
    if (rec.waveform && Array.isArray(rec.waveform.peak) && rec.waveform.peak.length) {
      drawWave(canvas, rec.waveform.peak, rec.waveform.rms || [], null);
      return;
    }
    var logical = rec.logicalPath || logicalLocation(rec.path || '');
    bridgeCall('storage', 'waveform', { path: logical, buckets: WAVE_BUCKETS }).then(function (res) {
      if (!res || res.success === false || !Array.isArray(res.peak)) {
        canvas.title = 'Waveform unavailable: ' + ((res && (res.error || res.detail)) || 'unknown');
        return;
      }
      rec.waveform = { peak: res.peak, rms: res.rms || [], buckets: res.buckets || res.peak.length };
      save(REC_KEY, recordings);
      drawWave(canvas, res.peak, res.rms || [], null);
    });
  }

  function stopPlayback() {
    if (!playing) return;
    var old = playing;
    playing = null; // invalidate asynchronous callbacks before unloading
    try { old.audio.__cleanup(); } catch (e) {}
    try {
      old.audio.pause();
      old.audio.removeAttribute('src');
      old.audio.load();
    } catch (e) {}
    drawWave(old.wave, old.rec.waveform && old.rec.waveform.peak || [], old.rec.waveform && old.rec.waveform.rms || [], null);
    old.button.textContent = 'Play';
    old.button.classList.remove('playing');
  }

  /* A recording that failed the disk write keeps its bytes under
   * localStorage[REC_KEY + ':data:' + id] as base64 WAV.  Render it to an
   * object URL so it is STILL playable (owner: recordings must play). */
  function sessionAudioUrl(rec) {
    try {
      var b64 = localStorage.getItem(REC_KEY + ':data:' + rec.id);
      if (!b64) return null;
      var bin = atob(b64);
      var bytes = new Uint8Array(bin.length);
      for (var i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
      var blob = new Blob([bytes], { type: 'audio/wav' });
      return URL.createObjectURL(blob);
    } catch (e) { return null; }
  }

  function playRecording(rec, card, wave, button, progressEl) {
    if (playing && playing.rec === rec) {
      if (playing.audio.paused) { playing.audio.play(); button.textContent = 'Pause'; }
      else { playing.audio.pause(); button.textContent = 'Play'; }
      return;
    }
    stopPlayback();
    var audio = new Audio();
    audio.preload = 'auto';
    var sessionUrl = sessionAudioUrl(rec);
    var raf = null;
    var ownedUrl = sessionUrl;
    var retriedBlob = false;
    var initialFetch = true;
    var recovery = null;
    var active = function () { return playing && playing.audio === audio; };
    var cancelTick = function () {
      if (raf !== null) cancelAnimationFrame(raf);
      raf = null;
    };
    var tick = function () {
      raf = null;
      if (!active()) return;
      var dur = audio.duration || wavDuration(rec) || 1;
      var p = dur ? (audio.currentTime / dur) : 0;
      drawWave(wave, (rec.waveform && rec.waveform.peak) || [], (rec.waveform && rec.waveform.rms) || [], p);
      if (progressEl) progressEl.textContent = fmtClock(audio.currentTime * 1000) + ' / ' + fmtClock(dur * 1000);
      if (!audio.paused && !audio.ended) raf = requestAnimationFrame(tick);
    };
    var onErr = function () {
      if (!active()) return;
      var code = audio.error && audio.error.code;
      var why = code === 1 ? 'playback aborted' : code === 2 ? 'network error' : code === 3 ? 'decode error' : code === 4 ? 'format not supported' : 'unknown error';
      var fmt = recordingFormat(rec);
      /* One bounded recovery: if the object-URL/session copy was tried and a
       * valid on-disk file exists, retry the exact served WAV once by
       * re-fetching it as a Blob (this also covers a transient stream
       * error).  Otherwise report the real reason and the format. */
      if (code !== 1 && !retriedBlob && !sessionUrl && !initialFetch) {
        retriedBlob = true;
        recovery = typeof AbortController === 'function' ? new AbortController() : null;
        resolveMediaUrl(rec, recovery ? { signal: recovery.signal } : undefined)
          .then(function (blob) {
            if (!active()) return;
            ownedUrl = URL.createObjectURL(new Blob([blob], { type: 'audio/wav' }));
            audio.src = ownedUrl;
            audio.load();
            audio.play().catch(function () {});
          })
          .catch(function (e) {
            if (!active()) return;
            toast('Cannot play "' + (rec.name || 'recording') + '": ' + (e && e.message || why) +
                  ' (' + fmt + '). The file is kept untouched.');
            stopPlayback();
          });
        return;
      }
      toast('Cannot play "' + (rec.name || 'recording') + '": ' + why +
            ' (' + fmt + '). The file is kept untouched.');
      if (code === 4 && fmt === 'webm') {
        toast('This is a legacy WebM/Opus recording; WebKit on this device has no Opus decoder. Re-record it as WAV.');
      }
      stopPlayback();
    };
    var onEnd = function () {
      if (!active()) return;
      drawWave(wave, (rec.waveform && rec.waveform.peak) || [], (rec.waveform && rec.waveform.rms) || [], 1);
      if (progressEl) progressEl.textContent = fmtClock(wavDuration(rec) * 1000) + ' / ' + fmtClock(wavDuration(rec) * 1000);
      button.textContent = 'Play';
      button.classList.remove('playing');
      cancelTick();
    };
    var onTime = function () {
      if (!active()) return;
      var dur = audio.duration || wavDuration(rec) || 1;
      if (progressEl) progressEl.textContent = fmtClock(audio.currentTime * 1000) + ' / ' + fmtClock(dur * 1000);
    };
    var onPlay = function () {
      if (!active()) return;
      button.textContent = 'Pause';
      button.classList.add('playing');
      if (raf === null) tick();
    };
    var onPause = function () {
      if (!active()) return;
      button.textContent = 'Play';
      cancelTick();
    };
    var onSeek = function (ev) {
      if (!active()) return;
      var rect = wave.getBoundingClientRect();
      var pct = rect.width ? Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width)) : 0;
      var dur = audio.duration || wavDuration(rec);
      if (dur > 0 && isFinite(dur)) { try { audio.currentTime = pct * dur; } catch (e) {} }
    };
    audio.__cleanup = function () {
      cancelTick();
      if (recovery) { try { recovery.abort(); } catch (e) {} recovery = null; }
      wave.removeEventListener('click', onSeek);
      audio.removeEventListener('timeupdate', onTime);
      audio.removeEventListener('ended', onEnd);
      audio.removeEventListener('error', onErr);
      audio.removeEventListener('play', onPlay);
      audio.removeEventListener('pause', onPause);
      if (ownedUrl) { URL.revokeObjectURL(ownedUrl); ownedUrl = null; }
    };
    audio.addEventListener('timeupdate', onTime);
    audio.addEventListener('ended', onEnd);
    audio.addEventListener('error', onErr);
    audio.addEventListener('play', onPlay);
    audio.addEventListener('pause', onPause);
    wave.addEventListener('click', onSeek);
    playing = { rec: rec, audio: audio, button: button, wave: wave };
    if (sessionUrl) {
      audio.src = sessionUrl;
    } else {
      recoverMedia().catch(function (e) {
        if (!active()) return;
        toast('Cannot play "' + (rec.name || 'recording') + '": ' + (e && e.message || 'unknown error') +
              ' (' + recordingFormat(rec) + '). The file is kept untouched.');
        stopPlayback();
      });
    }
    function recoverMedia() {
      var controller = typeof AbortController === 'function' ? new AbortController() : null;
      recovery = controller;
      var pending = resolveMediaUrl(rec, controller ? { signal: controller.signal } : undefined);
      return pending.then(function (blob) {
        if (!active()) return;
        var nextUrl = URL.createObjectURL(new Blob([blob], { type: 'audio/wav' }));
        if (ownedUrl) { URL.revokeObjectURL(ownedUrl); }
        ownedUrl = nextUrl;
        audio.src = ownedUrl;
        audio.load();
        var pr = audio.play();
        if (pr && pr.catch) pr.catch(function () { /* error event also fires */ });
      }).finally(function () {
        if (initialFetch) initialFetch = false;
      });
    }
    if (sessionUrl) {
      var pr = audio.play();
      if (pr && pr.catch) pr.catch(function () { /* error event also fires */ });
    }
  }

  window.addEventListener('pagehide', stopPlayback);

  function renderList() {
    if (!el.list) return;
    var items = recordings.slice();
    if (el.count) el.count.textContent = String(items.length);
    if (el.empty) el.empty.hidden = items.length > 0;
    if (el.list) el.list.hidden = items.length === 0;
    el.list.innerHTML = '';
    items.forEach(function (r, i) {
      var li = document.createElement('li');
      li.className = 'rec-item';
      var head = document.createElement('div');
      head.className = 'rec-head';
      var meta = document.createElement('div');
      meta.className = 'rec-meta';
      var n = document.createElement('div');
      n.className = 'rec-name';
      n.textContent = r.name || r.fileName || 'Recording';
      var d = document.createElement('div');
      d.className = 'rec-sub';
      d.textContent = fmtDate(r.at || Date.now()) + ' · ' + fmtClock(wavDuration(r) * 1000) + ' · ' + fmtBytes(r.size);
      meta.appendChild(n); meta.appendChild(d);
      head.appendChild(meta);

      var wave = document.createElement('canvas');
      wave.className = 'waveform';
      wave.width = 600; wave.height = 76;
      wave.setAttribute('role', 'slider');
      wave.setAttribute('aria-label', 'Seek within ' + (r.name || 'recording'));

      var controls = document.createElement('div');
      controls.className = 'rec-controls';
      var play = document.createElement('button');
      play.type = 'button';
      play.className = 'nx-btn rec-play';
      play.textContent = 'Play';
      var progress = document.createElement('span');
      progress.className = 'rec-progress mono';
      progress.textContent = '00:00 / ' + fmtClock(wavDuration(r) * 1000);
      var rename = document.createElement('button');
      rename.type = 'button';
      rename.className = 'nx-btn ghost rec-icon';
      rename.textContent = 'Rename';
      rename.title = 'Rename this recording';
      var del = document.createElement('button');
      del.type = 'button';
      del.className = 'nx-btn ghost rec-icon rec-delete';
      del.textContent = 'Delete';
      del.title = 'Delete this recording';
      controls.appendChild(play);
      controls.appendChild(progress);
      controls.appendChild(rename);
      controls.appendChild(del);

      var rfmt = recordingFormat(r);
      if (rfmt === 'webm') {
        play.disabled = true;
        play.title = 'Legacy WebM/Opus recording - this device cannot decode it. Re-record as WAV.';
        play.textContent = 'Unsupported';
      }
      play.addEventListener('click', function () { playRecording(r, li, wave, play, progress); });
      rename.addEventListener('click', function () {
        var next = window.prompt('Rename recording', r.name || r.fileName || 'Recording');
        if (next == null) return;
        next = String(next).trim();
        if (!next) { toast('A recording name cannot be empty.'); return; }
        r.name = next;
        save(REC_KEY, recordings);
        n.textContent = next;
        toast('Renamed to "' + next + '"');
      });
      del.addEventListener('click', function () {
        if (!window.confirm('Delete "' + (r.name || 'this recording') + '"? This cannot be undone.')) return;
        var rec = r;
        var logical = rec.logicalPath || logicalLocation(rec.path || '');
        if (playing && playing.rec === rec) stopPlayback();
        if (rec.stored === 'local') {
          recordings.splice(recordings.indexOf(rec), 1); save(REC_KEY, recordings); renderList();
          toast('Removed ' + (rec.name || 'recording')); return;
        }
        bridgeCall('storage', 'delete', { path: logical }).then(function (res) {
          if (res && res.success !== false) {
            recordings.splice(recordings.indexOf(rec), 1); save(REC_KEY, recordings); renderList();
            toast('Deleted ' + (rec.name || rec.fileName));
            try { document.dispatchEvent(new CustomEvent('nuxel:media-changed', { detail: { path: logical } })); } catch (e) {}
          } else {
            toast('Delete failed: ' + ((res && res.error) || 'unknown error'));
          }
        });
      });

      li.appendChild(head);
      li.appendChild(wave);
      li.appendChild(controls);
      el.list.appendChild(li);
      waveformFor(r, wave);
    });
  }

  // Reconcile the index with what is actually on disk: real files in the save
  // folder that are not indexed yet become playable entries (existing audio is
  // never lost just because the webview's storage was cleared).
  async function reconcileFilesystem() {
    // Default storage is the user's real VoiceRecordings directory.  Never
    // let an empty/placeholder setting hide valid on-disk recordings after
    // a reload or reboot.
    var logical = logicalLocation(settings.saveLocation);
    if (!logical || logical === '/') logical = '/VoiceRecordings';
    var res = await bridgeCall('storage', 'list-dir', { path: logical });
    if (!res || res.success === false) return;
    var entries = res.entries || res.items || res.files || [];
    // A clean index is normal after the WebKit store is reset.  Do not keep
    // a stale `stored: local` metadata row when the real file vanished.
    var diskNames = {};
    entries.forEach(function (e) {
      var n = String(e.name || '').toLowerCase();
      if (n) diskNames[n] = true;
    });
    var before = recordings.length;
    recordings = recordings.filter(function (r) {
      var l = r.logicalPath || logicalLocation(r.path || '');
      if (!l || l.indexOf(logical + '/') !== 0) return true;
      var n = l.slice(logical.length + 1).toLowerCase();
      return diskNames[n] || r.stored === 'local';
    });
    if (recordings.length !== before) save(REC_KEY, recordings);
    var known = {};
    recordings.forEach(function (r) { known[(r.logicalPath || logicalLocation(r.path || '')).toLowerCase()] = true; });
    var added = 0;
    entries.forEach(function (e) {
      var name = e.name || '';
      if (!/\.wav$/i.test(name)) return;
      if (e.is_dir || e.is_directory || e.type === 'directory') return;
      var p = (logical === '/' ? '' : logical) + '/' + name;
      if (known[p.toLowerCase()]) return;
      var size = Number(e.size) || 0;
      if (size <= 44) return;
      recordings.push({
        id: 'fs-' + p, name: name.replace(/\.wav$/i, ''), fileName: name,
        logicalPath: p, path: homePath.replace(/\/$/, '') + p,
        size: size, at: (Number(e.mtime || e.modified) || 0) * 1000 || Date.now(),
        sampleRate: 48000, stored: 'bridge', recovered: 'filesystem'
      });
      known[p.toLowerCase()] = true;
      added++;
    });
    if (added) { save(REC_KEY, recordings); renderList(); }
  }

  // ---- wiring -------------------------------------------------------------
  if (el.rec) el.rec.addEventListener('click', async function () {
    if (recording) { stopRecording(); return; }
    if (!stream) await probeMic(true);
    if (!stream) { toast('Microphone unavailable — recording did not start.'); return; }
    startRecording();
  });
  if (el.pause) el.pause.addEventListener('click', togglePause);
  if (el.stop) el.stop.addEventListener('click', function () { stopRecording(); });

  if (el.saveLoc) {
    if (el.saveLocSave) el.saveLocSave.addEventListener('click', function () {
      settings.saveLocation = logicalLocation(el.saveLoc.value);
      save(SET_KEY, settings);
      showLocation();
      toast('Saving recordings to ' + absoluteLocation());
      reconcileFilesystem();
    });
  }

  if (el.export) el.export.addEventListener('click', function () {
    var text = JSON.stringify({ schema_version: 1, recordings: recordings }, null, 2);
    try {
      var blob = new Blob([text], { type: 'application/json' });
      var a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = 'nuxel-recordings.json';
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(function () { URL.revokeObjectURL(a.href); }, 2000);
      toast('Exported ' + recordings.length + ' recording record(s)');
    } catch (e) { toast('Export unavailable in this view'); }
  });

  function bytesToB64(bytes) {
    var out = '';
    var step = 0x8000;
    for (var i = 0; i < bytes.length; i += step) {
      out += String.fromCharCode.apply(null, bytes.subarray(i, i + step));
    }
    return btoa(out);
  }

  function bootRecorder() {
    setRecordUI('idle');
    renderList();
    resolveHome().then(function () { reconcileFilesystem(); });
    refreshMicPreference();
    if (el.capability) el.capability.textContent = 'Press record to capture audio.';
    if (el.micBadge) el.micBadge.textContent = 'Checking microphone…';
    try { document.body.classList.add('recorder-ready'); } catch (e) {}
    document.addEventListener('nuxel:visibility', function () { if (!recording) refreshMicPreference(); });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', bootRecorder, { once: true });
  else bootRecorder();
  window.nuxelRecorder = { probeMic: probeMic, probeMicDevices: probeMicDevices, recordings: recordings, settings: settings, fmt: fmt,
                           home: function () { return homePath; }, absoluteLocation: absoluteLocation,
                           mediaUrl: mediaUrl, reconcileFilesystem: reconcileFilesystem };
})();
