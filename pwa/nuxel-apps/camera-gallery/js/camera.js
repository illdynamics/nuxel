// Nuxel Camera — completed frontend (A52).
//
// Correctness fixes vs the historical v0.6.3 app:
//   * selected camera device persists independently of stream lifetime
//     (front/rear toggle no longer loses `facingMode` before teardown);
//   * captures are saved as real files through the bridge `camera.capture`
//     verb (never localStorage-as-a-photo-database, never a growing data-URL
//     array, never silently discarding old photos on quota errors);
//   * Photo/Video are distinct behaviours (MediaRecorder for video);
//   * no 1440x3120 hard-coded "ideal" (screen vs sensor resolution);
//   * honest hardware states: NO_CAMERA / PERMISSION_DENIED / hardware
//     present-but-unverified are surfaced, never a synthetic "working" preview.
'use strict';

(function () {
  'use strict';

  var APP_ID = (document.querySelector('meta[name="nuxel-app-id"]') || {}).content
    || 'nuxel-camera';

  var els = {};
  var state = {
    stream: null,
    recorder: null,
    mode: 'photo',           // 'photo' | 'video'
    role: null,
    runtimeGeneration: null,
    expectedFrameNs: 0,
    lastMonotonicNs: 0,   // Mission 14 MJPEG liveness: provider verified-frame clock
    timer: 0,                // capture timer seconds (0/3/10)
    recording: false,
    recordStart: 0,
    recordTimerId: null,
    permission: 'unknown',   // 'unknown' | 'granted' | 'denied'
    hardware: 'unknown',     // 'unknown' | 'present' | 'absent'
    captureVerified: false,  // authoritative: bridge never claims a frame
    busy: false,
    lastCapture: null,
    mjpeg: null,           // Mission 14 live preview stream handle
    recordingId: null,     // Mission 15 bridge-owned native recording
    recordState: 'idle',
    policyMisses: 0,       // consecutive non-authoritative policy poll misses
    bridgeOffline: false,
    // Mission 24A §16: the shared capability model and per-camera preference
    // contract. The PWA has no gate arming (no privileged console), so gated
    // rows stay hidden and profiles fall back through the shared resolver
    // exactly like GTK Camera — one authoritative document, no separate JS
    // hardware inventory.
    model: null,
    prefs: null,
  };

  function $(id) { return document.getElementById(id); }
  function toast(msg) {
    var t = $('camera-toast');
    if (!t) return;
    t.textContent = msg;
    t.classList.remove('hidden');
    clearTimeout(toast._t);
    toast._t = setTimeout(function () { t.classList.add('hidden'); }, 2600);
  }
  function setStatus(msg, kind) {
    var el = $('camera-status');
    if (!el) return;
    el.textContent = msg;
    el.className = 'camera-status ' + (kind || 'info');
    el.classList.toggle('hidden', !msg);
  }

  function bridge() {
    return (typeof window !== 'undefined' && window.NuxelBridge)
      ? window.NuxelBridge : null;
  }
  function bridgeCall(ns, verb, params, fallback) {
    var b = bridge();
    if (!b || typeof b.call !== 'function') {
      return Promise.resolve(fallback && typeof fallback === 'object'
        ? Object.assign({ __offline: true }, fallback) : fallback);
    }
    return b.call(ns, verb, params).catch(function () {
      return fallback && typeof fallback === 'object'
        ? Object.assign({ __offline: true }, fallback) : fallback;
    });
  }

  // ---- Mission 24A §16: shared capability model + preference contract -----
  // One authoritative schema v2 document (configs/nuxel/camera/
  // capability-model.json) serves GTK Camera, this PWA and the trusted bridge.
  // The bundled js/capability-model.json is a byte-identical copy used only as
  // an offline fallback when the bridge RPC camera.capabilities is unavailable;
  // the live model always comes from the bridge verb so surfaces cannot drift.
  var GATES = { rear_main_60: false, maximum_modes: false };

  var PROFILE_LABELS = {
    balanced: 'Balanced', performance: 'Performance',
    maximum_quality: 'Maximum Quality', high_resolution_video: 'High-resolution Video',
    slow_motion: 'Slow Motion', low_power: 'Low Power', pro_custom: 'Pro / Custom',
  };

  function capabilityModel() {
    return (typeof window !== 'undefined' && window.NuxelCapabilityModel) || null;
  }

  async function loadConfig() {
    var cm = capabilityModel();
    if (!cm) return;
    try {
      var caps = await bridgeCall('camera', 'capabilities', {}, null);
      if (caps && caps.success && caps.model) {
        state.model = new cm.CapabilityModel(caps.model);
      } else if (!state.model) {
        state.model = await cm.loadModel('js/capability-model.json');
      }
    } catch (e) { /* honest degradation: config controls stay at defaults */ }
    try {
      var prefRes = await bridgeCall('camera', 'get-preferences', {}, null);
      if (prefRes && prefRes.success && prefRes.cameras) state.prefs = prefRes.cameras;
    } catch (e) { /* client-side model-derived defaults remain */ }
    renderConfig();
  }

  function currentEntry() {
    var role = state.role;
    if (!role) return null;
    var entry = (state.prefs || {})[role];
    if (!entry && state.model) {
      try {
        var d = state.model.mirrorDefaults(role);
        entry = { profile: 'balanced', preview_mode: null, photo_mode: null,
                  video_mode: null, mirror_preview: !!d.preview,
                  mirror_photo: !!d.photo, mirror_video: !!d.video };
      } catch (e) { return null; }
    }
    return entry || null;
  }

  function modeOptionLabel(opt) {
    var label = opt.resolution;
    if (opt.fps) label += ' \u00b7 ' + (Math.round(opt.fps * 10) / 10) + ' fps';
    if (opt.gated_by) label += ' \u00b7 gated (' + opt.gated_by + ')';
    return label;
  }

  function fillModeSelect(sel, role, kind, currentValue) {
    if (!sel) return;
    sel.innerHTML = '';
    var auto = document.createElement('option');
    auto.value = '';
    auto.textContent = 'From profile (auto)';
    sel.appendChild(auto);
    if (!state.model || !role) { sel.disabled = true; return; }
    var opts;
    try { opts = state.model.streamOptions(role, kind, GATES); }
    catch (e) { sel.disabled = true; return; }
    for (var i = 0; i < opts.length; i++) {
      var o = document.createElement('option');
      o.value = opts[i].id;
      o.textContent = modeOptionLabel(opts[i]);
      sel.appendChild(o);
    }
    sel.disabled = false;
    // Obsolete persisted ids fall back to profile resolution, never fabricated.
    sel.value = currentValue || '';
    if (sel.value !== (currentValue || '')) sel.value = '';
  }

  function renderConfig() {
    var entry = currentEntry();
    var role = state.role;
    var profSel = $('profile-select');
    if (profSel) {
      profSel.innerHTML = '';
      var cm = capabilityModel();
      var names = (cm && cm.PROFILE_NAMES) || [];
      var avail = {};
      if (state.model && role) {
        try { avail = state.model.profileAvailability(role, GATES); } catch (e) { avail = {}; }
      }
      for (var i = 0; i < names.length; i++) {
        var name = names[i];
        var o = document.createElement('option');
        o.value = name;
        var a = avail[name];
        o.textContent = PROFILE_LABELS[name] || name;
        if (a && !a.available) o.textContent += ' \u2014 unavailable';
        o.disabled = Boolean(a && !a.available);
        profSel.appendChild(o);
      }
      profSel.value = (entry && entry.profile) || 'balanced';
      if (profSel.selectedOptions.length && profSel.selectedOptions[0].disabled) {
        // Stored profile unavailable for this role: show the honest fallback.
        profSel.value = 'balanced';
      }
    }
    fillModeSelect($('preview-mode'), role, 'preview', entry && entry.preview_mode);
    fillModeSelect($('photo-mode'), role, 'photo', entry && entry.photo_mode);
    fillModeSelect($('video-mode'), role, 'video', entry && entry.video_mode);
    var configDetails = $('camera-config');
    if (configDetails && (state.busy || state.recording)) configDetails.open = false;
    var pairs = [['mirror-preview', 'mirror_preview'], ['mirror-photo', 'mirror_photo'],
                 ['mirror-video', 'mirror_video']];
    for (var j = 0; j < pairs.length; j++) {
      var cb = $(pairs[j][0]);
      if (cb) { cb.checked = Boolean(entry && entry[pairs[j][1]]); cb.disabled = !role; }
    }
    applyPreviewMirror();
  }

  function previewMirrorFlip() {
    return mirrorFlip('mirror_preview');
  }

  function mirrorFlip(preference) {
    // Both transports deliver the provider's upright, pre-mirrored front
    // image. Compute each output independently from that same source.
    var entry = currentEntry();
    var canonicalMirrored = !!state.role && state.role.indexOf('front') === 0;
    var want = entry && typeof entry[preference] === 'boolean'
      ? entry[preference] : canonicalMirrored && preference === 'mirror_preview';
    return want !== canonicalMirrored;
  }

  function applyPreviewMirror() {
    var flip = previewMirrorFlip();
    ['video-preview', 'preview-stream'].forEach(function (id) {
      var el = $(id);
      if (el) el.classList.toggle('mirrored', flip);
    });
  }

  async function savePrefPatch(patch) {
    if (!state.role) { toast('Select a physical lens first'); return; }
    if (state.recording) {
      toast('Stop recording before changing the camera configuration');
      renderConfig();
      return;
    }
    var res = await bridgeCall('camera', 'set-preferences',
                               { role: state.role, patch: patch }, null);
    if (res && res.success && res.entry) {
      var prefs = Object.assign({}, state.prefs || {});
      prefs[state.role] = res.entry;
      state.prefs = prefs;
      applyPreviewMirror();
      toast('Saved camera settings for ' + state.role.replace(/_/g, ' '));
    } else {
      var code = (res && (res.error_code || res.error)) || 'preference store unavailable';
      toast('Settings not saved: ' + code);
      renderConfig(); // revert UI to stored truth; never fabricate success
    }
  }

  // ---- lifecycle / state --------------------------------------------------
  function updateModeUI() {
    var sel = $('switch-mode');
    if (sel) sel.textContent = state.mode === 'photo' ? '\u{1F3A5}' : '\u{1F4F7}';
    var rec = $('record-indicator');
    if (rec) rec.classList.toggle('hidden', !state.recording);
  }

  function updateIndicator() {
    var ind = $('camera-active-indicator');
    var live = !!(state.mjpeg && state.mjpeg.frames > 0);
    if (ind) ind.classList.toggle('hidden', !(state.stream || state.recording || live));
  }

  async function requestPermission() {
    // Real, revocable permission flow through the Nuxel portal/bridge.
    var res = await bridgeCall('permissions', 'request', {
      capability: 'camera:capture',
    }, { state: 'denied' });
    state.permission = (res && res.state === 'granted') ? 'granted' : 'denied';
    return state.permission;
  }

  async function checkHardware() {
    var res = await bridgeCall('camera', 'status', {}, { camera_present: false, capture_verified: false });
    state.bridgeOffline = !!(res && res.__offline);
    state.hardware = (res && res.camera_present) ? 'present' : 'absent';
    state.captureVerified = !!(res && res.capture_verified === true && res.privacy_blocked === false
      && res.role === state.role
      && (!state.runtimeGeneration || res.runtime_generation === state.runtimeGeneration)
      && Number(res.verified_frame_monotonic_ns || 0) > state.expectedFrameNs);
    state.diagnostics = res || {};
    // A65-12: concise top-level truth. The raw V4L2/FIMC-IS audit is moved to
    // the collapsible "Technical diagnostics" panel so the viewfinder never
    // opens onto a debug wall by default.
    if (res && res.privacy_blocked !== false) {
      setStatus('Camera privacy is blocking access.', 'error');
    } else if (state.hardware === 'absent') {
      setStatus('Camera hardware not detected.', 'error');
    } else if (!state.captureVerified) {
      setStatus('Camera ready to wake for preview.', 'info');
    } else {
      setStatus('Camera ready.', 'ok');
    }
    renderDiagnostics();
    return res;
  }

  function renderDiagnostics() {
    var panel = $('camera-diagnostics-body');
    if (!panel) return;
    var d = state.diagnostics || {};
    var lines = [];
    if (d.camera_present !== undefined) lines.push('camera_present=' + (d.camera_present ? 'true' : 'false'));
    if (d.capture_verified !== undefined) lines.push('capture_verified=' + (d.capture_verified ? 'true' : 'false'));
    if (d.source) lines.push('source=' + d.source);
    if (Number.isFinite(d.video_node_count)) lines.push('video_node_count=' + d.video_node_count);
    if (d.detail) lines.push('detail=' + d.detail);
    if (d.error) lines.push('error=' + d.error);
    panel.textContent = lines.length ? lines.join('\n') : 'No camera diagnostics received from the bridge.';
  }

  async function retryCamera() {
    // Bounded retry: stop any hung stream, re-check permission + hardware, then
    // attempt a fresh preview. Never leaves the shutter busy or a stale stream.
    if (state.busy) return;
    state.busy = true;
    var retryBtn = $('camera-retry');
    if (retryBtn) { retryBtn.disabled = true; retryBtn.classList.add('busy'); }
    setStatus('Retrying camera…', 'info');
    stopStream();
    try {
      if (state.permission !== 'granted') {
        await requestPermission();
        if (state.permission === 'denied') {
          setStatus('Camera permission denied — no camera is activated. Grant access in Settings \u2192 Privacy \u2192 Camera.', 'error');
          return;
        }
      }
      if (!await loadRoles()) return;
      await checkHardware();
      if (state.hardware === 'absent') {
        setStatus('Camera hardware unavailable (NO_CAMERA).', 'error');
        return;
      }
      var ok = await startCamera();
      // startCamera reports the specific portal, provider or privacy error.
      // Keep that evidence visible instead of replacing it with a generic one.
      if (!ok) setCaptureDisabled(true);
    } finally {
      state.busy = false;
      if (retryBtn) { retryBtn.disabled = false; retryBtn.classList.remove('busy'); }
    }
  }

  // The target publishes one PipeWire source. Browser device enumeration and
  // facingMode cannot choose its physical sensor; the guarded bridge owns that.
  async function loadRoles() {
    var reply = await bridgeCall('camera', 'roles', {}, null);
    var picker = $('physical-lens');
    if (!reply || !reply.success || !Array.isArray(reply.roles) || !picker) {
      setStatus('Physical lens selection unavailable', 'error'); return false;
    }
    picker.innerHTML = '';
    reply.roles.forEach(function (item) {
      var option = document.createElement('option');
      option.value = item.id;
      var label = item.name;
      if (state.model && typeof state.model.roleLabel === 'function') {
        try { label = state.model.roleLabel(item.id); } catch (e) {}
      }
      option.textContent = label + ' · ' + item.sensor;
      picker.appendChild(option);
    });
    state.role = reply.role || 'rear_main';
    state.runtimeGeneration = reply.runtime_generation || null;
    picker.value = state.role;
    picker.disabled = false;
    return true;
  }

  async function selectRole(role) {
    var picker = $('physical-lens');
    var previous = state.role;
    if (!role || role === previous || state.busy || state.recording) {
      if (picker) picker.value = previous || '';
      if (state.recording) setStatus('Stop recording before changing the physical lens', 'error');
      return;
    }
    state.busy = true;
    if (picker) picker.disabled = true;
    stopStream();
    setCaptureDisabled(true);
    setStatus('Switching physical lens…', 'info');
    // Mission 14: give the just-released MJPEG consumer a beat to detach from
    // the provider node before asking for the guarded role switch. The bridge
    // retries too; this keeps the common case fast and honest.
    await new Promise(function (resolve) { setTimeout(resolve, 1200); });
    try {
      var reply = await bridgeCall('camera', 'select-role', { role: role }, null);
      if (!reply || !reply.success || reply.role !== role) {
        throw new Error((reply && (reply.error || reply.error_code)) || 'role switch refused');
      }
      state.role = role;
      state.runtimeGeneration = reply.runtime_generation;
      state.expectedFrameNs = Number(reply.requested_at_ns || 0);
      if (!await startCamera()) throw new Error('new lens did not deliver verified frames');
      state.expectedFrameNs = 0;
    } catch (e) {
      setStatus('Lens switch failed: ' + (e && e.message ? e.message : e), 'error');
      if (previous && state.role !== previous) {
        var restored = await bridgeCall('camera', 'select-role', { role: previous }, null);
        if (restored && restored.success && restored.role === previous) {
          state.role = previous;
          state.runtimeGeneration = restored.runtime_generation;
          state.expectedFrameNs = Number(restored.requested_at_ns || 0);
          await startCamera();
          state.expectedFrameNs = 0;
        }
      }
    } finally {
      state.busy = false;
      if (picker) { picker.value = state.role || previous || ''; picker.disabled = false; }
      setCaptureDisabled(!state.captureVerified);
      // Mission 24A §13/§16: per-camera independence — reload this role's
      // preferences and re-render the config controls after a lens switch.
      await loadConfig();
    }
  }

  // ---- Mission 14: authenticated MJPEG live preview ----------------------
  // WebKitGTK 2.54 resolves getUserMedia against the PipeWire camera node but
  // its internal pipewiresrc client never activates (readyState stays 0 and no
  // frame ever reaches the <video>).  The bridge exposes the SAME real
  // processed source as an authenticated MJPEG stream consumed by a genuine
  // GStreamer pipewiresrc client; these frames are what the viewfinder shows.
  function bridgeToken() {
    var b = bridge();
    return (b && typeof b.token === 'string' && b.token) ? b.token : '';
  }

  // The app-bound bearer that RPC traffic actually uses lives in the client's
  // page-bound slot (minted through the launcher relay, refreshed on 401).
  // b.token can hold a stale cached value from localStorage, so prefer the
  // live page-bound token and fall back to b.token for VM/desktop.
  function effectiveBridgeToken() {
    var b = bridge();
    return (b && b._pageBoundToken) || bridgeToken() || '';
  }

  function invalidatePageBoundToken() {
    var b = bridge();
    if (b) b._pageBoundToken = '';
  }

  function mjpegApiUrl() {
    // Mission 14: the PWA host (:8000) reverse-proxies /api/v1/* to the bridge
    // (:8080), so the preview stream is same-origin for this document — no
    // CORS mode (this WebKit build fails multipart <img> loads once crossOrigin
    // is set), untainted canvas, and capturePhoto/toBlob works directly from
    // the viewfinder image.  RPC traffic keeps using b.apiUrl (:8080) with its
    // Bearer header; only the stream rides the same-origin proxy.
    return '/api/v1';
  }

  function stopMjpegPreview() {
    state.mjpeg = null;
    var img = $('preview-stream');
    if (img) {
      img.onload = null;
      img.onerror = null;
      try { img.removeAttribute('src'); } catch (e) {}
      img.classList.add('hidden');
    }
  }

  // Mission 14: the preview is WebKit's NATIVE multipart/x-mixed-replace image
  // renderer.  fetch() cannot stream this HTTP/1.0 close-delimited response on
  // WebKitGTK (it rejects with "Load failed" and zero body bytes even when the
  // server answers 200), while an <img> consuming the same authenticated MJPEG
  // URL replaces its frame natively — every delivered JPEG becomes a new real
  // viewfinder frame.  The token is minted/refreshed through one cheap bridge
  // RPC first (bridge.js re-mints on 401), so the stream URL never carries an
  // expired bearer; auth stays app-bound and privacy fails closed at connect.
  function startMjpegPreview(recordingId) {
    stopMjpegPreview();
    var img = $('preview-stream');
    if (!img) return false;
    var m = { frames: 0, alive: true, url: null, lastFrameMs: 0 };
    state.mjpeg = m;
    globalThis.__nuxelMjpegFrames = 0;
    globalThis.__nuxelMjpegErr = '';
    globalThis.__nuxelMjpegDone = 0;
    (async function () {
      var b = bridge();
      var token = '';
      try {
        await (b && typeof b.call === 'function'
          ? b.call('camera', 'status', {}) : Promise.resolve(null));
        token = effectiveBridgeToken();
      } catch (e) {
        globalThis.__nuxelMjpegErr = 'token:' + String((e && e.message) || e);
      }
      if (state.mjpeg !== m || suspended || document.hidden) return;
      if (!token) { m.alive = false; return; }
      img.onload = function () {
        if (state.mjpeg !== m) return;
        m.frames += 1;
        m.lastFrameMs = Date.now();
        globalThis.__nuxelMjpegFrames = m.frames;
        img.classList.remove('hidden');
        applyPreviewMirror(); // Mission 24A §13: user preview mirror on MJPEG path too
        var ph = $('viewfinder-placeholder');
        if (ph) ph.classList.add('hidden');
        updateIndicator();
      };
      img.onerror = function () {
        if (state.mjpeg !== m) return;
        globalThis.__nuxelMjpegErr = 'img-error';
        // Force a fresh mint on the next reconnect: this token was refused.
        invalidatePageBoundToken();
        m.alive = false;
      };
      // Mission 14: same-origin stream via the PWA host proxy — plain load,
      // untainted canvas for capturePhoto/toBlob (see mjpegApiUrl).
      var path = recordingId
        ? '/camera/record/stream?recording_id=' + encodeURIComponent(recordingId) + '&t='
        : '/camera/live?t=';
      img.src = mjpegApiUrl() + path + encodeURIComponent(token);
    })();
    return true;
  }

  var generation = 0;
  var suspended = false;
  var policyTimer = null;
  async function startCamera() {
    if (document.hidden || suspended || state.permission !== 'granted'
        || state.hardware !== 'present' || !state.diagnostics
        || state.diagnostics.privacy_blocked !== false) return false;
    var request = ++generation;
    // Mission 14: on the handset the preview is the authenticated MJPEG feed of
    // the provider's real processed PipeWire source.  WebKitGTK's getUserMedia
    // resolves against the camera node but its internal pipewiresrc client
    // never activates (readyState stays 0, zero frames) and can even refuse
    // the constraints outright ("Invalid constraint"), so on the handset the
    // portal grant is proven by the host one-shot authorization and the
    // getUserMedia path is skipped entirely.  VM/desktop keeps real gUM.
    var useMjpeg = Boolean(effectiveBridgeToken());
    try {
      var stream = null;
      if (useMjpeg) {
        var host = window.NuxelHost;
        if (!host || typeof host.cameraAuthorize !== 'function')
          throw new Error('Camera permission host unavailable');
        var ready0 = await checkHardware();
        if (!ready0 || ready0.privacy_blocked !== false || ready0.role !== state.role ||
            (state.runtimeGeneration && ready0.runtime_generation !== state.runtimeGeneration)) {
          throw new Error('Physical provider role or privacy changed');
        }
        var hostGrant = await host.cameraAuthorize();
        if (request !== generation || suspended || document.hidden) return false;
        if (!hostGrant || !hostGrant.ok)
          throw new Error((hostGrant && hostGrant.error) || 'Camera permission host denied access');
      } else {
        var constraints = { video: {}, audio: state.mode === 'video' };
        if (constraints.audio) {
          var permission = await bridgeCall('permissions', 'request', { capability: 'microphone' }, null);
          if (request !== generation) return false;
          if (!permission || permission.state !== 'granted') throw new Error('Microphone permission denied');
        }
        constraints.video = { width: { ideal: 1280 }, height: { ideal: 720 } };
        // Portal enumeration can lag the provider's new node publication. Each
        // retry checks the authoritative role/privacy state, within 6 seconds.
        for (var openAttempt = 0; openAttempt < 20; openAttempt++) {
          var ready = await checkHardware();
          if (!ready || ready.privacy_blocked !== false || ready.role !== state.role ||
              (state.runtimeGeneration && ready.runtime_generation !== state.runtimeGeneration)) {
            throw new Error('Physical provider role or privacy changed');
          }
          try { stream = await navigator.mediaDevices.getUserMedia(constraints); break; }
          catch (openError) {
            if (openAttempt === 19 || !/not found|notfound|device|source/i.test(String(openError))) throw openError;
            await new Promise(function (resolve) { setTimeout(resolve, 300); });
          }
        }
        if (request !== generation || document.hidden || suspended) {
          stream.getTracks().forEach(function (t) { t.stop(); });
          return false;
        }
        // Stop any previous stream only after the new one is ready.
        stopStream();
        request = generation;
        state.stream = stream;
        if (!stream.getVideoTracks().length || (constraints.audio && !stream.getAudioTracks().length)) {
          throw new Error('Missing camera or microphone track');
        }
        stream.getTracks().forEach(function (t) {
          t.addEventListener('ended', function () {
            if (state.stream !== stream) return;
            stopRecording(true); stopStream();
            setStatus('Camera or microphone disconnected', 'error');
          });
        });
        var video = $('video-preview');
        if (video) {
          video.srcObject = stream;
          video.muted = true;
          // Mission 12/24A §13: canonical mounting correction happens at the
          // provider boundary (front arrives pre-mirrored); user preview
          // mirroring applies on top via the shared preference contract.
          applyPreviewMirror();
          await video.play();
          if (state.stream !== stream) return false;
          video.classList.remove('hidden');
        }
      }
      stopStream();
      request = generation;
      if (useMjpeg) await startMjpegPreview();
      // The provider may have been idle with an expired marker. A real
      // consumer wakes it; accept the preview only after fresh attestation.
      var verified = false;
      for (var attempt = 0; attempt < 20; attempt++) {
        var status = await checkHardware();
        if (state.stream !== stream || request !== generation) return false;
        if (status && status.privacy_blocked !== false) throw new Error('Camera privacy is blocking access');
        if (state.captureVerified) { verified = true; break; }
        await new Promise(function (resolve) { setTimeout(resolve, 300); });
      }
      if (!verified) throw new Error('Camera did not deliver a verified frame');
      if (useMjpeg) {
        // The provider may still be waking from idle when the first consumer
        // attaches, so the helper can connect without delivering anything for
        // several seconds.  Retry the whole stream up to three times with a
        // generous first-frame budget before declaring failure.
        var previewed = false;
        for (var mjpegAttempt = 0; mjpegAttempt < 3 && !previewed; mjpegAttempt++) {
          if (request !== generation) return false;
          if (mjpegAttempt > 0) await startMjpegPreview();
          var waited = 0;
          while (!(state.mjpeg && state.mjpeg.frames > 0) && waited < 5000
                 && request === generation) {
            await new Promise(function (resolve) { setTimeout(resolve, 150); });
            waited += 150;
          }
          if (request !== generation) return false;
          previewed = !!(state.mjpeg && state.mjpeg.frames > 0);
        }
        if (!previewed) {
          throw new Error('Live preview stream delivered no frames');
        }
      }
      var ph = $('viewfinder-placeholder');
      if (ph) ph.classList.add('hidden');
      setStatus('Live preview', 'ok');
      state.policyMisses = 0;
      policyTimer = setInterval(async function () {
        if (state.stream !== stream) return;
        var status = await checkHardware();
        if (state.stream !== stream) return;
        // The await yields to the event loop; Home can background this app
        // (nuxel:suspend -> stopStream -> generation++ / suspended=true) while
        // the bridge round-trip is in flight.  In MJPEG mode `stream` is null
        // both before and after stopStream, so the line above does not catch
        // it and this stale tick would re-attach the preview stream after Home
        // already retired the helper.  Abort a superseded/suspended tick.
        if (suspended || document.hidden || request !== generation) return;
        if (status && status.preview_allowed === false) {
          state.permission = 'denied';
          state.captureVerified = false;
          stopRecording(true);
          stopStream();
          setCaptureDisabled(true);
          setStatus('Camera permission revoked', 'error');
          return;
        }
        // Mission 14 liveness: WebKitGTK fires <img>.load exactly once per
        // multipart/x-mixed-replace connection and then silently swaps the
        // rendered frame for every later part, so onload silence is NOT proof
        // of a dead feed (it caused a reconnect storm on this handset).  The
        // provider's verified-frame monotonic clock — advanced by the real
        // DQBUF+ISP path while the engine streams — is the authoritative
        // liveness signal.  Reconnect only when the stream object died
        // outright, or both the client frame counter and the provider clock
        // have been silent for more than eight seconds.
        var mono = Number((status && status.verified_frame_monotonic_ns) || 0);
        var monotonicAdvanced = useMjpeg && mono > (state.lastMonotonicNs || 0);
        if (mono > (state.lastMonotonicNs || 0)) state.lastMonotonicNs = mono;
        var m = state.mjpeg;
        var imgDead = useMjpeg && (!m || !m.alive);
        var clientStalled = useMjpeg && m && m.frames > 0
            && Date.now() - (m.lastFrameMs || 0) > 8000;
        if (!state.recordingId && (imgDead || (clientStalled && !monotonicAdvanced))) {
          // Transient feed drop or genuinely dead stream: reconnect silently
          // with a freshly minted token, session stays live.
          invalidatePageBoundToken();
          startMjpegPreview();
        }
        if (!status || status.__offline) {
          // Transient bridge/bus hiccup (e.g. a service restart): keep the
          // session, retry on the next tick; never declare a permission loss
          // from a missing answer.  Fail-closed policy is only applied on an
          // authoritative answer below.
          state.policyMisses = (state.policyMisses || 0) + 1;
          if (state.policyMisses > 10) {
            stopRecording(true); stopStream();
            setCaptureDisabled(true);
            setStatus('Camera unavailable or permission revoked', 'error');
          }
          return;
        }
        if (status.privacy_blocked !== false) {
          state.policyMisses = 0;
          stopRecording(true); stopStream();
          setCaptureDisabled(true);
          setStatus('Camera unavailable or permission revoked', 'error');
          return;
        }
        if (!state.captureVerified) {
          // An authoritative answer that no real frame is attested yet.  The
          // provider idles its sensor when the last consumer detaches (e.g. a
          // bridge restart killed the preview helper), so re-attach the real
          // preview stream to wake it and give the marker time to refresh
          // before declaring the camera unavailable.
          state.policyMisses = (state.policyMisses || 0) + 1;
          if (state.policyMisses <= 12) {
            if (state.recordingId) return;
            var mm = state.mjpeg;
            if (!mm || !mm.alive || mm.frames === 0
                || Date.now() - (mm.lastFrameMs || 0) > 4000) {
              invalidatePageBoundToken();
              startMjpegPreview();
            }
            return;
          }
          stopRecording(true); stopStream();
          setCaptureDisabled(true);
          setStatus('Camera unavailable or permission revoked', 'error');
          return;
        }
        state.policyMisses = 0;
        setStatus('Live preview', 'ok');
        setCaptureDisabled(!state.captureVerified);
      }, 2000);
      // Mission 14: the shutter is available only when a real verified frame
      // has been attested for this generation.  Initial boot and retry paths
      // previously left it disabled forever; switchLens was the only path that
      // ever re-enabled it.
      setCaptureDisabled(!state.captureVerified);
      updateIndicator();
      return true;
    } catch (e) {
      if (request !== generation) return false;
      setStatus('Camera not available: ' + (e && e.message ? e.message : e), 'error');
      stopStream();
      return false;
    }
  }

  function stopStream() {
    if (state.recordingId) stopRecording(true);
    generation++;
    state.captureVerified = false;
    if (policyTimer) { clearInterval(policyTimer); policyTimer = null; }
    if (state.stream) {
      try { state.stream.getTracks().forEach(function (t) { t.stop(); }); } catch (e) {}
      state.stream = null;
    }
    stopMjpegPreview();
    var video = $('video-preview');
    if (video) {
      video.srcObject = null;
      video.classList.add('hidden');
    }
    var ph = $('viewfinder-placeholder');
    if (ph) ph.classList.remove('hidden');
    updateIndicator();
  }

  // ---- capture ------------------------------------------------------------
  async function capturePhoto() {
    if (state.busy) return;
    var video = $('video-preview');
    var img = $('preview-stream');
    var previewSession = state.mjpeg;
    var streamSession = state.stream;
    var roleAtStart = state.role;
    var runtimeGenerationAtStart = state.runtimeGeneration;
    var requestGeneration = generation;
    // Mission 14: the MJPEG <img> carries real processed frames on WebKitGTK;
    // capture from it at its native (portrait sensor) dimensions.
    var mjpegLive = !!(previewSession && previewSession.alive
      && previewSession.frames > 0 && img && img.naturalWidth);
    if (!state.captureVerified
        || (!mjpegLive && !(state.stream && video && video.videoWidth))) {
      setStatus('No live camera frame to capture', 'error');
      return;
    }
    state.busy = true;
    setCaptureDisabled(true);
    try {
      var source = mjpegLive ? img : video;
      var canvas = document.createElement('canvas');
      canvas.width = mjpegLive ? img.naturalWidth : video.videoWidth;
      canvas.height = mjpegLive ? img.naturalHeight : video.videoHeight;
      var ctx = canvas.getContext('2d');
      // drawImage reads the source pixels, independent of the viewfinder CSS.
      if (mirrorFlip('mirror_photo')) ctx.setTransform(-1, 0, 0, 1, canvas.width, 0);
      ctx.drawImage(source, 0, 0, canvas.width, canvas.height);
      // toBlob -> ArrayBuffer -> base64 (bounded), never an ever-growing data-URL array.
      var blob = await new Promise(function (resolve) {
        canvas.toBlob(resolve, 'image/jpeg', 0.92);
      });
      if (!blob) throw new Error('encode failed');
      await checkHardware();
      // On the handset the authorized live source is the MJPEG <img>; there
      // is intentionally no getUserMedia MediaStream.  Recheck that exact
      // preview session, role and verification after the asynchronous JPEG
      // encode, so a switch or revocation cannot save a stale frame.
      var currentMjpeg = mjpegLive && state.mjpeg === previewSession
        && previewSession.alive && img.naturalWidth > 0 && img.naturalHeight > 0;
      var currentStream = !mjpegLive && state.stream === streamSession
        && streamSession && video && video.videoWidth;
      if ((!currentMjpeg && !currentStream) || !state.captureVerified
          || state.permission !== 'granted' || document.hidden || suspended
          || requestGeneration !== generation
          || state.role !== roleAtStart
          || state.runtimeGeneration !== runtimeGenerationAtStart) {
        throw new Error('Camera permission or verification lost');
      }
      var buf = await blob.arrayBuffer();
      var data_b64 = base64FromBuffer(new Uint8Array(buf));
      var res = await bridgeCall('camera', 'capture', {
        kind: 'photo', mime: 'image/jpeg', data_b64: data_b64,
      }, { success: false, error: 'bridge offline' });
      if (requestGeneration !== generation || state.role !== roleAtStart
          || state.runtimeGeneration !== runtimeGenerationAtStart
          || (mjpegLive ? state.mjpeg !== previewSession : state.stream !== streamSession)
          || !state.captureVerified || state.permission !== 'granted') return;
      if (res && res.success) {
        state.lastCapture = res.capture || null;
        toast('Photo saved');
        flashShutter();
        if (navigator.vibrate) { try { navigator.vibrate(50); } catch (e) {} }
        refreshThumbnail();
      } else {
        setStatus((res && res.error) || 'Save failed', 'error');
      }
    } catch (e) {
      setStatus('Capture failed: ' + (e && e.message ? e.message : e), 'error');
    } finally {
      state.busy = false;
      setCaptureDisabled(false);
    }
  }

  function flashShutter() {
    var f = document.createElement('div');
    f.style.cssText = 'position:fixed;inset:0;background:#fff;z-index:5;animation:fadeOut .3s ease;pointer-events:none;';
    document.body.appendChild(f);
    setTimeout(function () { f.remove(); }, 300);
  }

  function base64FromBuffer(bytes) {
    var CHUNK = 0x8000;
    var out = '';
    for (var i = 0; i < bytes.length; i += CHUNK) {
      out += String.fromCharCode.apply(null, bytes.subarray(i, i + CHUNK));
    }
    return btoa(out);
  }

  // ---- video --------------------------------------------------------------
  // WebKitGTK resolves getUserMedia for the physical PipeWire camera but its
  // internal pipewiresrc consumer never activates.  The production recording
  // therefore uses the authenticated bridge endpoint, which owns a real
  // GStreamer pipewiresrc + physical PulseAudio microphone pipeline and writes
  // H.264/AAC MP4 atomically.  No MediaRecorder fallback can silently record
  // black/synthetic frames.
  async function recordingPost(verb, params) {
    var b = bridge();
    if (!b || typeof b.bridgeFetch !== 'function') {
      return { success: false, error: 'bridge authorization unavailable' };
    }
    var response;
    try {
      response = await b.bridgeFetch('/camera/record/' + verb, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(params || {}), cache: 'no-store',
      });
    } catch (e) {
      return { success: false, error: (e && e.message) || 'recording bridge failed' };
    }
    var doc = null;
    try { doc = await response.json(); } catch (e) {}
    if (!response.ok || !doc || doc.success !== true) {
      return Object.assign({ success: false, error: 'recording HTTP ' + response.status,
        detail: doc && (doc.error || doc.detail) }, doc || {});
    }
    return doc;
  }

  async function startRecording() {
    if (state.recordingId || state.busy || suspended || document.hidden) return;
    var request = generation;
    if (!state.captureVerified || state.hardware !== 'present' ||
        !state.diagnostics || state.diagnostics.privacy_blocked !== false) {
      setStatus('Live camera and microphone permission required for video', 'error');
      return;
    }
    var b = bridge();
    var host = window.NuxelHost;
    // Keep the per-app permission, global microphone gate and live bridge
    // check authoritative.  A host grant is requested only as a delivery
    // handshake; CameraRecordingSource itself checks the real stored grant.
    var micPerm = await bridgeCall('permissions', 'request', { capability: 'microphone' }, null);
    if (!micPerm || micPerm.state !== 'granted') {
      setStatus('Microphone permission denied — no recording started.', 'error');
      return;
    }
    if (host && typeof host.micAuthorize === 'function') {
      var grant = await host.micAuthorize();
      if (grant && grant.ok === false && !grant.offline) {
        setStatus('Microphone host authorization failed: ' + (grant.error || 'denied'), 'error');
        return;
      }
    }
    if (request !== generation || suspended || document.hidden || state.busy || state.recordingId) return;
    state.busy = true;
    setCaptureDisabled(true);
    var res = await recordingPost('start', { role: state.role });
    state.busy = false;
    if (!res.success) {
      setStatus('Video recording unavailable: ' + (res.detail || res.error || 'unknown'), 'error');
      setCaptureDisabled(!state.captureVerified);
      return;
    }
    if (request !== generation || suspended || document.hidden) {
      await recordingPost('stop', { recording_id: res.recording_id, discard: true });
      return;
    }
    // The bridge recorder owns its own root GStreamer pipeline.  Detach the
    // webview MJPEG pump shortly after start so the same PipeWire camera is
    // not held by two independent GStreamer processes; the MJPEG stream is
    // preview-only and Gallery playback is the authoritative A/V proof.
    stopMjpegPreview();
    state.recording = true;
    state.recordState = 'recording';
    state.recordingId = res.recording_id;
    startMjpegPreview(state.recordingId);
    state.recordStart = Date.now();
    state.recordTimerId = setInterval(function () {
      var el = $('record-time');
      if (el) {
        var s = Math.floor((Date.now() - state.recordStart) / 1000);
        el.textContent = String(Math.floor(s / 60)).padStart(2, '0') + ':' +
          String(s % 60).padStart(2, '0');
      }
      if (Date.now() - state.recordStart > 300000) stopRecording(false);
    }, 250);
    updateModeUI(); updateIndicator();
    setStatus('Recording video with microphone…', 'ok');
    toast('Recording started');
  }

  function pickRecorderMime() {
    // Retained as a compatibility probe for diagnostics only.  The physical
    // camera path is always the bridge's native GStreamer MP4 recorder.
    return null;
  }

  async function stopRecording(discard) {
    if (state.recordState === 'cancelling' || state.recordState === 'stopping') return;
    if (state.recordTimerId) { clearInterval(state.recordTimerId); state.recordTimerId = null; }
    var recId = state.recordingId;
    state.recording = false;
    state.recordState = discard ? 'cancelling' : 'stopping';
    updateModeUI(); updateIndicator();
    if (!recId) { state.recordState = 'idle'; return; }
    // The bridge stops the real pipeline, waits for EOS/moov atom and returns
    // the completed metadata.  Discard means the user left or permissions were
    // revoked; the partial file is not published and is removed by finalize.
    var res = await recordingPost('stop', { recording_id: recId, discard: !!discard });
    state.recordingId = null;
    state.recordState = res.success ? 'completed' : (discard ? 'discarded' : 'failed');
    if (discard) {
      state.recordState = 'discarded';
      return;
    }
    if (res.success) {
      state.lastCapture = res.capture || null;
      toast(discard ? 'Recording discarded' : 'Video saved');
      if (!discard) refreshThumbnail();
      setStatus(discard ? 'Recording discarded' : 'Video saved to Gallery', 'ok');
    } else {
      setStatus('Video finalization failed: ' + (res.detail || res.error || 'unknown'), 'error');
    }
    setCaptureDisabled(!state.captureVerified);
    if (!discard && !document.hidden && !suspended) {
      try { await startCamera(); } catch (e) { /* recorder result remains reported */ }
    }
  }

  // ---- gallery / thumbnail -------------------------------------------------
  async function refreshThumbnail() {
    var thumb = $('gallery-btn');
    if (!thumb) return;
    if (state.lastCapture) {
      thumb.textContent = state.mode === 'photo' ? '\u{1F5BC}\uFE0F' : '\u{1F3A5}';
      return;
    }
    var res = await bridgeCall('camera', 'list-captures', { kind: '' }, { captures: [] });
    if (res && Array.isArray(res.captures) && res.captures.length) {
      thumb.textContent = '\u{1F5BC}\uFE0F';
    }
  }

  function openGallery() {
    // Delegate to Nuxel Gallery (the org.nuxel.Photos package identity is
    // preserved for compatibility): single verified library, trusted launch.
    // Navigating the iframe in place keeps the Camera identity and
    // correctly fails Gallery authentication. Ask Home to launch its app.
    try {
      var registry = window.appRegistry || window.parent.appRegistry;
      if (registry && typeof registry.launchApp === 'function') {
        registry.launchApp('org.nuxel.Photos');
        return;
      }
    } catch (e) { /* Host may isolate the parent frame. */ }
    var b = bridge();
    if (b && typeof b.openApp === 'function') {
      b.openApp('org.nuxel.Photos');
      return;
    }
    setStatus('Open Gallery from Home', 'error');
  }

  // ---- UI wiring -----------------------------------------------------------
  function setCaptureDisabled(disabled) {
    var btn = $('capture-btn');
    if (btn) { btn.disabled = disabled; btn.classList.toggle('busy', disabled); }
  }

  function bindEvents() {
    var cap = $('capture-btn');
    if (cap) cap.addEventListener('click', function () {
      if (state.busy) return;
      if (state.mode === 'photo') capturePhoto();
      else {
        if (state.recording) stopRecording(false);
        else startRecording();
      }
    });

    var picker = $('physical-lens');
    if (picker) picker.addEventListener('change', function () { selectRole(picker.value); });
    // WebKitGTK can dismiss a touch popup without dispatching change.
    // Cycle the same verified roles through the same guarded switch.
    var nextLens = $('next-lens');
    if (nextLens && picker) nextLens.addEventListener('click', function () {
      if (picker.disabled || !picker.options.length) return;
      var next = (picker.selectedIndex + 1) % picker.options.length;
      selectRole(picker.options[next].value);
    });

    // Mission 24A §16: config controls persist through the shared preference
    // contract (bridge camera.set-preferences), never a private inventory.
    var profSel = $('profile-select');
    if (profSel) profSel.addEventListener('change', function () {
      savePrefPatch({ profile: profSel.value });
    });
    [['preview-mode', 'preview_mode'], ['photo-mode', 'photo_mode'],
     ['video-mode', 'video_mode']].forEach(function (pair) {
      var sel = $(pair[0]);
      if (sel) sel.addEventListener('change', function () {
        var patch = {}; patch[pair[1]] = sel.value || null;
        savePrefPatch(patch);
      });
    });
    [['mirror-preview', 'mirror_preview'], ['mirror-photo', 'mirror_photo'],
     ['mirror-video', 'mirror_video']].forEach(function (pair) {
      var cb = $(pair[0]);
      if (cb) cb.addEventListener('change', function () {
        var patch = {}; patch[pair[1]] = Boolean(cb.checked);
        savePrefPatch(patch);
      });
    });
    var resetBtn = $('reset-defaults');
    if (resetBtn) resetBtn.addEventListener('click', function () {
      if (!state.role || !state.model) return;
      var d;
      try { d = state.model.mirrorDefaults(state.role); }
      catch (e) { d = { preview: false, photo: false, video: false }; }
      savePrefPatch({ profile: 'balanced', preview_mode: null, photo_mode: null,
                      video_mode: null, mirror_preview: !!d.preview,
                      mirror_photo: !!d.photo, mirror_video: !!d.video });
    });

    var sm = $('switch-mode');
    if (sm) sm.addEventListener('click', function () {
      if (state.busy || (state.recordingId && !state.recording)) return;
      var wasRecording = state.recording;
      if (state.recording) stopRecording(false);
      state.mode = state.mode === 'photo' ? 'video' : 'photo';
      updateModeUI();
      // MJPEG preview is video-only in either mode. The recorder requests
      // its own microphone grant and restores preview on completion.
      if (wasRecording || (state.mjpeg && state.mjpeg.alive)) return;
      stopStream();
      startCamera();
    });

    var gb = $('gallery-btn');
    if (gb) gb.addEventListener('click', openGallery);

    var retry = $('camera-retry');
    if (retry) retry.addEventListener('click', function () {
      if (state.busy) return;
      retryCamera();
    });

    // Power/privacy: release the camera when hidden or the page unloads.
    document.addEventListener('visibilitychange', function () {
      if (document.hidden) { stopRecording(true); stopStream(); }
    });
    window.addEventListener('message', function (ev) {
      if (ev.source !== window.parent || ev.origin !== window.location.origin || !ev.data) return;
      if (ev.data.type === 'nuxel:suspend') {
        suspended = true; stopRecording(true); stopStream();
        // Ack the suspend so Home retires the MJPEG helper only after this
        // app has stopped its preview and latched suspended=true (a stale
        // policy tick can otherwise re-attach the stream and relink the
        // camera after Home retired the helper).
        try {
          if (ev.data.nonce) {
            window.parent.postMessage({ type: 'nuxel:suspend-ack',
              nonce: ev.data.nonce }, window.location.origin);
          }
        } catch (e) {}
      } else if (ev.data.type === 'nuxel:resume') {
        suspended = false;
        // The host keeps the frame mounted while backgrounded; the preview
        // was torn down by suspend.  Re-open the real camera on resume.
        if (!state.recording && !state.recordingId && !state.mjpeg) {
          // Another application can replace the provider while we are home.
          // Refresh the role and generation before checking its fresh frames.
          var resumeGeneration = generation;
          loadRoles().then(function (ok) {
            if (ok && resumeGeneration === generation && !suspended && !document.hidden) startCamera();
          });
        }
      }
    });
    window.addEventListener('pagehide', function () { stopRecording(true); stopStream(); });
    window.addEventListener('beforeunload', function () { stopRecording(true); stopStream(); });
  }

  async function init() {
    els = {};
    bindEvents();
    await requestPermission();
    if (state.permission === 'denied') {
      setStatus('Camera permission denied — no camera is activated. Grant access in Settings \u2192 Privacy \u2192 Camera.', 'error');
      return;
    }
    if (!await loadRoles()) return;
    var hw = await checkHardware();
    if (state.hardware === 'absent') {
      setStatus('Camera hardware unavailable (NO_CAMERA). Check the native provider and privacy settings.', 'error');
    } else if (hw && hw.privacy_blocked !== false) {
      setStatus('Camera privacy is blocking access.', 'error');
    }
    await loadConfig(); // Mission 24A §16: shared model + per-camera prefs
    updateModeUI();
    refreshThumbnail();
    // Attempt a real preview; an honest error replaces the placeholder on failure.
    await startCamera();
  }

  document.addEventListener('DOMContentLoaded', init);
})();
