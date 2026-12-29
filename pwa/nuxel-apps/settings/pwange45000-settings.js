/* Nuxel Settings — PWNAGE-45000 panels
 * DND, notification LED, NFC, fingerprint, security lock and Software.
 * Every value comes from a real Bridge provider; controls remain disabled when
 * the capability probe says the hardware/backend is unavailable.
 */
(function () {
  'use strict';
  function $(id) { return document.getElementById(id); }
  function setText(id, t) { var el = $(id); if (el) el.textContent = t; }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]; }); }
  function bridge() {
    if (window.NuxelBridge && window.NuxelBridge.call) return window.NuxelBridge;
    try { if (window.parent && window.parent !== window && window.parent.NuxelBridge) return window.parent.NuxelBridge; } catch (e) {}
    return null;
  }
  function call(ns, verb, params) {
    var b = bridge();
    if (!b) return Promise.resolve({ success: false, error: 'Nuxel bridge unavailable' });
    try { return Promise.resolve(b.call(ns, verb, params || {})); }
    catch (e) { return Promise.resolve({ success: false, error: String(e && e.message || e) }); }
  }
  function authorityCall(ns, verb, params) {
    var b = bridge();
    if (!b) return Promise.resolve({ success: false, error: 'Nuxel bridge unavailable' });
    try {
      if (typeof b.authorityCall === 'function') return Promise.resolve(b.authorityCall(ns, verb, params || {}));
      return Promise.resolve(b.call(ns, verb, params || {}));
    } catch (e) { return Promise.resolve({ success: false, error: String(e && e.message || e) }); }
  }
  function settingsBridgeIdentityOk() {
    var b = bridge();
    return !!(b && String(b.appId || '') === 'nuxel-settings');
  }
  function json(obj) { try { return JSON.stringify(obj, null, 2); } catch (e) { return String(obj); } }

  var loadToken = {};

  // ---- DND ----------------------------------------------------------------
  function renderDnd(st) {
    if (!st || st.success === false) {
      setText('dnd-state', 'DND provider unavailable' + (st && st.error ? ': ' + st.error : ''));
      setText('dnd-detail', 'The toggle will not paint a fake OFF state.');
      return;
    }
    setText('dnd-state', json({
      active: st.active, enabled: st.enabled, reason: st.reason,
      scheduled: st.scheduled, suppress: (st.policy || {}).suppress,
      exceptions: (st.policy || {}).exceptions,
      last_updated: st.updated_at
    }));
    setText('dnd-detail', st.active
      ? 'DND is active (' + (st.reason || 'manual') + '). Popups/sound/haptics/LED are suppressed; history is retained.'
      : 'DND is off. Notifications are delivered normally.');
    var b = $('dnd-toggle'); if (b) b.textContent = st.active ? 'Turn DND off' : 'Turn DND on';
  }
  function loadDnd() { var t = loadToken.dnd = Date.now(); return call('dnd', 'status', {}).then(function (st) { if (loadToken.dnd === t) renderDnd(st); }); }
  function toggleDnd() {
    var b = $('dnd-toggle'); if (b) b.disabled = true;
    return call('dnd', 'toggle', {}).then(function (r) { if (b) b.disabled = false; renderDnd(r); })
      .catch(function (e) { if (b) b.disabled = false; setText('dnd-detail', 'DND request failed: ' + (e && e.message || e)); });
  }

  // ---- notification LED ---------------------------------------------------
  function renderLed(st) {
    if (!st || st.success === false) { setText('led-state', 'LED provider unavailable' + (st && st.error ? ': ' + st.error : '')); return; }
    setText('led-state', json({
      state: st.state, hardware_led: st.hardware_led, kind: st.kind,
      channels: st.channels, supported_colors: st.supported_colors,
      display_fallback: st.display_fallback, reason: st.reason, max_on_ms: st.max_on_ms
    }));
    var box = $('led-color-buttons');
    if (!box) return;
    box.innerHTML = '';
    var colors = (st.hardware_led ? st.supported_colors : ['red', 'green', 'blue']);
    colors.forEach(function (c) {
      var btn = document.createElement('button');
      btn.type = 'button'; btn.textContent = 'Test ' + c;
      btn.addEventListener('click', function () {
        setText('led-result', 'Requesting ' + c + '…');
        call('led-notification', 'test', { color: c, duration_ms: 1800 }).then(function (r) {
          setText('led-result', r && r.success !== false
            ? (c + ': ' + r.state + (r.hardware_led ? ' (hardware LED)' : ' (display edge-light fallback — not a hardware LED)'))
            : ('Refused: ' + ((r && (r.error || r.reason)) || 'provider unavailable')));
        });
      });
      box.appendChild(btn);
    });
    if (!st.hardware_led) {
      var note = document.createElement('p'); note.className = 'hint';
      note.textContent = 'No physical front notification LED class on this kernel. Tests use the bounded nuxel-wl-fb display overlay and are labelled as such.';
      box.appendChild(note);
    }
  }
  function loadLed() { var t = loadToken.led = Date.now(); return call('led-notification', 'status', {}).then(function (st) { if (loadToken.led === t) renderLed(st); }); }

  // ---- NFC ----------------------------------------------------------------
  var lastNfcTag = null;
  function renderNfc(st) {
    if (!st || st.success === false) { setText('nfc-state', 'NFC provider unavailable' + (st && st.error ? ': ' + st.error : '')); return; }
    if (st.nfc && typeof st.nfc === 'object' && st.nfc.state) st = st.nfc;  // /system/nfc vs hardware-state envelope
    setText('nfc-state', json({
      supported: st.supported, enabled: st.enabled, state: st.state,
      controller: st.controller, firmware: st.firmware, userspace: st.userspace,
      mode: st.mode, blocker: st.blocker, tag_test_supported: st.tag_test_supported,
      tag_writes_supported: st.tag_writes_supported,
      write_requires_confirmation: st.write_requires_confirmation
    }));
    setText('nfc-detail', st.blocker || 'NFC reader is ready; present a tag for the physical proof.');
    var t = $('nfc-toggle'), test = $('nfc-test');
    if (t) { t.disabled = !st.supported; t.textContent = st.supported ? (st.enabled ? 'Disable NFC' : 'Enable NFC') : 'NFC unavailable'; }
    if (test) test.disabled = !(st.tag_test_supported && st.enabled);
    syncNfcWriteControls(st);
  }
  function syncNfcWriteControls(st) {
    var kind = $('nfc-write-kind'), value = $('nfc-write-value'), confirm = $('nfc-write-confirm'), btn = $('nfc-write');
    var tag = lastNfcTag || {};
    var writable = !!(tag.writable === true || (tag.type2 && tag.type2.writable === true));
    var ready = !!(st && st.enabled && writable && confirm && confirm.checked);
    if (btn) {
      btn.disabled = !ready;
      btn.title = !st || !st.enabled ? 'Enable NFC and scan a tag first'
        : (!writable ? 'The presented tag is not a writable Type 2 tag'
          : (!confirm || !confirm.checked ? 'Confirm the overwrite first' : 'Write the selected NDEF record'));
    }
    if (kind) kind.disabled = !writable;
    if (value) value.disabled = !writable;
    if (confirm) confirm.disabled = !writable;
  }
  function loadNfc() {
    var t = loadToken.nfc = Date.now();
    return call('nfc', 'status', {}).then(function (st) {
      if (loadToken.nfc !== t) return;
      // A provider error is still a real result; never replace it with a mock.
      renderNfc(st);
    }, function (err) {
      if (loadToken.nfc === t) renderNfc({ success: false, error: String(err && err.message || err) });
    });
  }
  function toggleNfc() {
    var b = $('nfc-toggle'); if (b) b.disabled = true;
    call('nfc', 'toggle', {}).then(function (r) {
      if (b) b.disabled = false;
      renderNfc(r);
      if (r && r.success === false) setText('nfc-detail', 'NFC unchanged: ' + (r.error || r.blocker || 'not supported'));
    });
  }
  function testNfc() {
    setText('nfc-test-result', 'Waiting up to 15 s for a tag…');
    call('nfc', 'test-tag', { timeout_s: 15, read_ndef: true }).then(function (r) {
      if (r && r.success && r.tag) {
        lastNfcTag = r.tag;
        var nd = r.tag.ndef || {};
        var txt = (nd.records || []).map(function (x) { return x.kind + ': ' + x.preview; }).join(' | ');
        setText('nfc-test-result', 'Tag UID: ' + (r.tag.uid || 'unknown') +
          (r.tag.technology ? (' · ' + r.tag.technology) : '') +
          (txt ? ('\n' + txt) : '') +
          (r.tag.ndef_error ? ('\nNDEF: ' + r.tag.ndef_error) : '') +
          (r.tag.writable ? '\nWritable Type 2 tag: write workflow available.' : '\nTag is not writable.'));
      } else {
        setText('nfc-test-result', 'Tag test refused: ' + ((r && (r.error || r.blocker)) || 'unsupported'));
      }
      loadNfc();
    });
  }
  // ---- NFC debug window (read-only) ---------------------------------------
  var nfcDebugBusy = false;
  function nfcLog(line) {
    var out = $('nfc-debug-out');
    if (!out) return;
    var stamp = new Date().toLocaleTimeString();
    out.textContent += '\n[' + stamp + '] ' + line;
    out.scrollTop = out.scrollHeight;
  }
  function nfcSet(id, v) { setText(id, v == null || v === '' ? '—' : String(v)); }
  function nfcDebugTest() {
    if (nfcDebugBusy) return;
    var dur = Number(($('nfc-debug-duration') || {}).value) || 20;
    nfcDebugBusy = true;
    var btn = $('nfc-test2'); if (btn) btn.disabled = true;
    nfcLog('Test: waiting up to ' + dur + ' s for a tag…');
    nfcSet('nfc-dbg-state', 'scanning');
    nfcSet('nfc-dbg-result', 'waiting');
    call('nfc', 'status', {}).then(function (st) {
      if (st && st.nfc && typeof st.nfc === 'object' && st.nfc.state) st = st.nfc;
      nfcSet('nfc-dbg-controller', (st && st.controller) || (st && st.transport && st.transport.path) || 'unknown');
      if (st && st.enabled === false) nfcLog('NFC is OFF: enable it first (the radio must be on to read a tag).');
    });
    call('nfc', 'test-tag', { timeout_s: dur, read_ndef: true }).then(function (r) {
      nfcDebugBusy = false;
      if (btn) btn.disabled = false;
      nfcSet('nfc-dbg-state', (r && r.state) || 'unknown');
      if (r && r.success && r.tag) {
        var tag = r.tag; var nd = tag.ndef || {};
        var records = (nd.records || []).map(function (x) { return x.kind + ': ' + x.preview; });
        nfcSet('nfc-dbg-result', 'TAG READ OK');
        nfcSet('nfc-dbg-uid', tag.uid || 'unknown');
        nfcSet('nfc-dbg-tech', [tag.technology, tag.protocol, tag.writable ? 'writable' : 'read-only'].filter(Boolean).join(' · '));
        nfcSet('nfc-dbg-ndef', records.length ? records.join(' | ') : (tag.ndef_error || 'no NDEF'));
        nfcLog('Tag read: uid=' + (tag.uid || '?') + ' tech=' + (tag.technology || '?')
          + (tag.ndef_error ? ' ndef=' + tag.ndef_error : ''));
        if (records.length) nfcLog('NDEF: ' + records.join(' | '));
        lastNfcTag = tag;
        syncNfcWriteControls({ enabled: true });
      } else {
        var code = (r && (r.error_code || r.error)) || 'no tag';
        var detail = (r && r.detail) || '';
        nfcSet('nfc-dbg-result', code === 'NO_TAG' ? 'NO TAG READ' : 'NOT READ');
        if (code === 'NFC_NOT_GRANTED' || code === 'capability_denied') {
          nfcLog('NFC access is not granted to this app yet. Grant "NFC" in Settings → Permissions, then press Test again.');
        } else if (/DEV_UP|NOT_ACK|firmware/i.test(String(code) + ' ' + String(detail))) {
          /* The controller answered the kernel but refused NCI DEV_UP: this is
             a controller-firmware condition, not a missing card.  Say so, so
             nobody keeps waving a bank card at a radio that is not running. */
          nfcLog('Controller did not accept DEV_UP: ' + (detail || code)
            + ' — this is a radio-firmware error reported by the kernel, not a tag problem.');
        } else if (/NOT_ENABLED|OFF/i.test(String(code))) {
          nfcLog('NFC is off. Enable it with the button above, then press Test.');
        } else {
          nfcLog('No tag read: ' + code
            + (code === 'NO_TAG' ? ' — re-hold the card flat on the back of the phone.' : '')
            + (detail ? ' (' + detail + ')' : ''));
        }
      }
      loadNfc();
    }, function (err) {
      nfcDebugBusy = false;
      if (btn) btn.disabled = false;
      nfcSet('nfc-dbg-result', 'ERROR');
      nfcLog('Test failed: ' + (err && err.message || err));
    });
  }
  function nfcDebugCancel() { call('nfc', 'cancel', {}).then(function () { nfcLog('Stop requested.'); }); }
  function nfcDebugClear() {
    var out = $('nfc-debug-out'); if (out) out.textContent = 'NFC debug ready.';
    ['nfc-dbg-result', 'nfc-dbg-uid', 'nfc-dbg-tech', 'nfc-dbg-ndef'].forEach(function (id) { nfcSet(id, ''); });
  }

  function writeNfc() {
    var kind = $('nfc-write-kind'), value = $('nfc-write-value'), confirm = $('nfc-write-confirm');
    if (!lastNfcTag) { setText('nfc-write-result', 'Scan the expendable tag first.'); return; }
    if (!confirm || !confirm.checked) { setText('nfc-write-result', 'Confirm that this expendable tag may be overwritten.'); return; }
    var v = value ? value.value : '';
    if (!v) { setText('nfc-write-result', 'Enter the text or URI to write.'); return; }
    setText('nfc-write-result', 'Writing and verifying read-back…');
    call('nfc', 'write', { confirm: true, kind: kind ? kind.value : 'text', value: v, language: 'en' }).then(function (r) {
      if (r && r.success && r.verified) {
        setText('nfc-write-result', 'Write verified by read-back: ' + (r.written || kind.value) + ' record.');
        if (r.tag) lastNfcTag = r.tag;
        if (confirm) confirm.checked = false;
      } else {
        setText('nfc-write-result', 'Write failed: ' + ((r && (r.error || r.error_code)) || 'unknown error'));
      }
      loadNfc();
    });
  }

  // ---- fingerprint enrollment lifecycle -----------------------------------
  // Explicit state machine.  Completion and cancellation are mutually
  // exclusive terminal outcomes: once `fpPhase` is "complete" (or "cancelled",
  // "failed", "timed_out"), no poll response, stale callback, late backend
  // event, Back press or Cancel click may change it.  Closing a completed
  // screen NEVER calls the backend cancel verb and NEVER deletes the template.
  var fpState = null;
  var fpJobId = null;
  var fpPollTimer = null;
  var fpJobSeq = 0;
  var fpPhase = 'idle';
  // idle -> authorizing -> starting_sensor -> awaiting_touch -> acquiring
  //      -> reposition -> finalizing -> complete
  // terminal: complete | cancelled | failed | timed_out
  var fpJobTerminal = false;
  var fpLastBackendAt = 0;
  var fpLastJobUpdatedAt = 0;
  var fpJobStartedAt = 0;
  var fpSlowNoticeShown = false;
  var FP_STALL_NOTICE_MS = 25000;
  var FP_JOB_HARD_TIMEOUT_MS = 300000;
  var FP_PHASE_AWAIT = 'awaiting_touch';
  function renderFp(st) {
    if (!st || st.success === false) {
      setText('fp-state', 'Fingerprint provider unavailable' + (st && st.error ? ': ' + st.error : ''));
      return;
    }
    fpState = st;
    setText('fp-state', json({
      state: st.state, ready: st.ready, sensor: st.sensor && st.sensor.name,
      sensor_type: st.sensor && st.sensor.sensor_type, sensor_geometry: st.sensor_geometry,
      enrollment_record: st.enrollment_record, vault_state: st.vault_state,
      provider: st.provider, blocker: st.blocker,
      production_unlock_qualified: st.unlock_supported === true
    }));
    setText('fp-detail', st.blocker || (st.ready && st.enrollment_supported === true
      ? 'Secure enrollment is available. Confirm your identity to begin.'
      : 'Secure enrollment is unavailable. PIN remains available.'));
    renderFpSecurity(st);
    // Refresh the static Blue Pulse oval (Ready/unavailable) from live status.
    var oval = $('sec-fp-oval');
    if (oval) {
      oval.dataset.fpVisual = (st.ready === true) ? 'ready' : 'unavailable';
      oval.dataset.fpVisible = 'true';
    }
  }
  function renderFpSecurity(st) {
    st = st || fpState;
    if (!st) return;
    var state = {
      state: st.state, eligible: st.enrollment_supported, enrolled: st.enrolled,
      slots: st.slots || [], scanner_ready: st.ready,
      fingerprint_enrollment_ready: st.ready === true && st.enrollment_supported === true,
      production_unlock_qualified: st.unlock_supported === true,
      blocker: st.blocker
    };
    setText('sec-fp-state', json(state));
    var start = $('sec-fp-start');
    /* Setup stays disabled unless a real secure provider is present: recording
       an "enrolled" flag without a scanner would be a lie the owner would only
       discover at the lock screen. */
    if (start) {
      start.textContent = st.enrolled ? 'Re-enroll fingerprint' : 'Set up fingerprint';
      start.disabled = !(st.ready && st.enrollment_supported === true);
      start.title = st.ready ? '' : 'No secure fingerprint provider is available on this build';
      if (st.unlock_supported !== true) {
        start.title = 'Enrollment window only; production fingerprint unlock remains disabled';
      }
    }
    var verify = $('sec-fp-verify');
    if (verify) verify.disabled = !(st.ready && st.enrolled && st.ready === true);
    var enable = $('sec-fp-unlock-enable');
    if (enable) enable.disabled = !(st.ready && st.enrolled && st.unlock_supported === true);
    var del = $('sec-fp-delete');
    if (del) del.disabled = !(st.enrolled && st.deletion_supported === true);
  }
  function loadFp() {
    var t = loadToken.fp = Date.now();
    return call('fingerprint', 'status', {}).then(function (st) {
      if (loadToken.fp === t) renderFp(st);
    }, function (err) {
      if (loadToken.fp === t) renderFp({ success: false, error: String(err && err.message || err) });
    });
  }

  function fpOverlay() { return $('fp-enroll-overlay'); }
  function fpOverlayOpen() { var o = fpOverlay(); return !!(o && !o.hidden); }
  function setFpOverlayLock(on) {
    try { document.documentElement.classList.toggle('fp-enroll-locked', !!on); } catch (e) {}
  }
  function clearFpCredential() {
    var input = $('sec-fp-cred');
    if (input) input.value = '';
  }
  function setFpAuthVisible(visible) {
    var auth = $('fp-enroll-auth'), view = $('fp-enroll-sensor-view');
    if (auth) auth.hidden = !visible;
    if (view) view.hidden = visible;
    if (!visible) {
      /* The credential must never remain in the DOM after authorization. */
      clearFpCredential();
    }
  }
  function setFpAnchorState(state) {
    var anchor = $('fp-enroll-sensor-anchor');
    if (!anchor) return;
    anchor.dataset.state = state || '';
    setFpBluePulse(state || '');
  }
  /* Blue Pulse (presentation only): maps the SAME genuine backend-derived
   * enrollment state (data-state) onto the .nuxel-fp-pulse visual lifecycle.
   * It never manufactures contact, acquisition, or match; only backend driver
   * events drive these values. */
  function setFpBluePulse(state) {
    var anchor = $('fp-enroll-sensor-anchor');
    var oval = $('sec-fp-oval');
    var visual = 'unavailable';
    var visible = false;
    // The overlay anchor is hidden until the backend actually starts the
    // sensor session; the settings card oval shows the static Ready/unavail.
    if (anchor) {
      if (!fpState || fpState.ready !== true) visual = 'unavailable';
      else if (state === 'touch') visual = 'acquiring';
      else if (state === 'lift') visual = 'processing';
      else if (state === 'success') visual = 'matched';
      else if (state === 'error') visual = 'rejected';
      else if (state === 'cancelled') visual = 'cancelled';
      else if (state === 'timeout') visual = 'timeout';
      else visual = 'ready';
      visible = !anchor.hidden;
      anchor.dataset.fpVisual = visual;
      anchor.dataset.fpVisible = visible ? 'true' : 'false';
    }
    if (oval) {
      var ov = (!fpState || fpState.ready !== true) ? 'unavailable' : 'ready';
      oval.dataset.fpVisual = ov;
      oval.dataset.fpVisible = 'true';
    }
    return visual;
  }
  function fpEmbedded() {
    try { return !!(window.parent && window.parent !== window); } catch (e) { return false; }
  }
  function fpSensorRect() {
    var o = fpOverlay();
    /* The verified sensor fractions are relative to the PHYSICAL viewport,
       not to the app iframe (whose box starts below the status bar and ends
       above the nav strip).  When embedded in the launcher, measure the
       launcher viewport so the guide lands on the real QBT2000 sensor. */
    var host = fpEmbedded() ? window.parent : window;
    var vw = Math.max(1, Number(host.innerWidth) || window.innerWidth || (o && o.clientWidth) || document.documentElement.clientWidth || 360);
    var vh = Math.max(1, Number(host.innerHeight) || window.innerHeight || (o && o.clientHeight) || document.documentElement.clientHeight || 760);
    var dpr = Math.max(1, Number(window.devicePixelRatio || 1));
    var geom = fpState && fpState.sensor_geometry;
    var verified = geometryVerified(geom);
    // Verified S10+ lockscreen/QBT2000 under-display geometry: the sensor oval
    // is horizontally centred, top anchored at 78%, 60% of display width and
    // 20% of display height.  These fractions come from the live driver's
    // QBT2000 position tuple and the existing lockscreen alignment.
    var leftFraction = verified && Number.isFinite(Number(geom.center_x_fraction)) ? Number(geom.center_x_fraction) : 0.5;
    var topFraction = verified && Number.isFinite(Number(geom.top_fraction)) ? Number(geom.top_fraction) : 0.78;
    var widthFraction = verified && Number.isFinite(Number(geom.width_fraction)) ? Number(geom.width_fraction) : 0.60;
    var heightFraction = verified && Number.isFinite(Number(geom.height_fraction)) ? Number(geom.height_fraction) : 0.20;
    var centerX = leftFraction * vw;
    var boxH = heightFraction * vh;
    var centerY = topFraction * vh + boxH / 2;
    var diameter = Math.max(104, Math.min(vw * widthFraction, vh * heightFraction, vw * 0.64));
    return {
      vw: vw, vh: vh, dpr: dpr, scale: dpr,
      css_px: { width: vw, height: vh },
      center_x: centerX, center_y: centerY,
      left_fraction: leftFraction, top_fraction: centerY / vh,
      top_anchor_fraction: topFraction,
      width_fraction: widthFraction,
      height_fraction: heightFraction,
      diameter: diameter,
      panel_px: verified && geom.panel_px ? geom.panel_px : { width: 1440, height: 3040 },
      artwork: 'nuxel-fingerprint.png'
    };
  }
  function geometryVerified(g) {
    return !!(g && g.verified === true && Number.isFinite(Number(g.top_fraction))
              && Number.isFinite(Number(g.width_fraction))
              && Number.isFinite(Number(g.height_fraction)));
  }
  function positionFpSensorOverlay() {
    if (!fpOverlayOpen()) return null;
    var anchor = $('fp-enroll-sensor-anchor');
    if (!anchor) return null;
    var r = fpSensorRect();
    if (!r) return null;
    /* Anchor is positioned by its CENTER (translate(-50%,-50%)), so the CSS
       top is the sensor centre fraction, not the oval's top edge. */
    anchor.style.left = (r.left_fraction * 100).toFixed(4) + '%';
    anchor.style.top = (r.top_fraction * 100).toFixed(4) + '%';
    anchor.style.width = Math.round(r.diameter) + 'px';
    anchor.style.height = Math.round(r.diameter) + 'px';
    anchor.dataset.geometry = json(r);
    /* Embedded: the launcher glass mirror draws the single, viewport-exact
       penguin over the sensor.  A second in-iframe penguin would be offset by
       the iframe insets and double-drawn, so keep only the mirrored one. */
    anchor.style.display = fpEmbedded() ? 'none' : '';
    try {
      document.dispatchEvent(new CustomEvent('nuxel:fp-overlay-geometry', { detail: r }));
    } catch (e) {}
    try {
      if (window.parent && window.parent !== window) {
        window.parent.postMessage({ type: 'nuxel-fp-overlay-geometry', geometry: r }, window.location.origin);
      }
    } catch (e) {}
    return r;
  }
  function fpSetPhase(phase) {
    fpPhase = phase || 'idle';
    var o = fpOverlay();
    if (o) o.dataset.phase = fpPhase;
    var cancelBtn = $('fp-enroll-cancel');
    var doneBtn = $('fp-enroll-done');
    var closeBtn = $('fp-enroll-close');
    var done = fpPhase === 'complete';
    var terminal = done || fpPhase === 'cancelled' || fpPhase === 'failed' || fpPhase === 'timed_out';
    if (cancelBtn) { cancelBtn.hidden = terminal; cancelBtn.disabled = terminal; }
    if (closeBtn) {
      /* During acquisition the upper-right control is the single Cancel
         button; after success it becomes Done and never cancels. */
      closeBtn.hidden = done;
      closeBtn.disabled = done;
      closeBtn.textContent = 'Cancel';
    }
    if (doneBtn) {
      doneBtn.hidden = !done;
      doneBtn.disabled = !done;
    }
    var badge = $('fp-enroll-success-badge');
    if (badge) badge.hidden = !done;
    var anchor = $('fp-enroll-sensor-anchor');
    if (anchor) {
      /* Completed: fade the scanner guide so the 100% confirmation message is
         never overlapped and the sensor is no longer an interactive target. */
      anchor.classList.toggle('fp-enroll-sensor-anchor--done', done);
    }
    var view = $('fp-enroll-sensor-view');
    if (view) view.dataset.phase = fpPhase;
  }
  function openFpOverlay() {
    var o = fpOverlay();
    if (!o) {
      setText('sec-fp-result', 'Fingerprint enrollment overlay unavailable on this build. Use PIN.');
      return;
    }
    if (!fpState || fpState.ready !== true || fpState.enrollment_supported !== true) {
      setText('sec-fp-result', 'Secure fingerprint enrollment is unavailable on this build. Use PIN.');
      return;
    }
    if (fpPollTimer) { clearTimeout(fpPollTimer); fpPollTimer = null; }
    fpJobId = null;
    fpJobSeq++;
    fpJobTerminal = false;
    fpLastBackendAt = 0;
    fpLastJobUpdatedAt = 0;
    fpJobStartedAt = 0;
    fpSlowNoticeShown = false;
    fpSetPhase('authorizing');
    setFpAuthVisible(true);
    setText('fp-enroll-auth-status', 'Enter the owner credential to continue. Nothing is sent until you confirm.');
    setText('fp-enroll-step', 'Owner authorization');
    setText('fp-enroll-instruction', 'Authorize enrollment');
    setText('fp-enroll-detail', 'Your identity is verified in secure storage before the sensor starts.');
    var term = $('fp-enroll-terminal');
    if (term) { term.hidden = true; term.textContent = ''; term.className = 'fp-enroll-terminal'; }
    var prog = $('fp-enroll-progress');
    if (prog) prog.hidden = true;
    var badge = $('fp-enroll-success-badge');
    if (badge) badge.hidden = true;
    setFpAnchorState('');
    setFpAnchorVisible(false);
    o.hidden = false;
    setFpOverlayLock(true);
    var start = $('sec-fp-start');
    if (start) start.disabled = true;
    /* DO NOT open the launcher glass mirror here: at this stage the visible
       surface is the masked credential form (and its Cancel button).  The
       mirror is opened only when the backend actually starts the sensor. */
    var input = $('sec-fp-cred');
    if (input) { try { input.focus(); } catch (e) {} }
  }
  function setFpAnchorVisible(visible) {
    var anchor = $('fp-enroll-sensor-anchor');
    if (anchor) anchor.hidden = !visible;
    if (!visible) setFpAnchorState('');
  }
  function fpMirrorOpen() {
    /* Ask the launcher to draw the viewport-exact penguin over the physical
       QBT2000 sensor.  Only called once the backend sensor stage is real. */
    try {
      if (window.parent && window.parent !== window) {
        window.parent.postMessage({ type: 'nuxel-fp-overlay', open: true,
          geometry: fpSensorRect() }, window.location.origin);
      }
    } catch (e) {}
  }
  function fpMirrorClose() {
    try {
      if (window.parent && window.parent !== window) {
        window.parent.postMessage({ type: 'nuxel-fp-overlay', open: false }, window.location.origin);
      }
    } catch (e) {}
  }
  function closeFpOverlay(message, kind) {
    if (fpPollTimer) { clearTimeout(fpPollTimer); fpPollTimer = null; }
    fpJobId = null;
    fpJobSeq++;
    fpJobTerminal = true;
    fpJobStartedAt = 0;
    fpLastBackendAt = 0;
    fpLastJobUpdatedAt = 0;
    fpSlowNoticeShown = false;
    setFpOverlayLock(false);
    clearFpCredential();
    var o = fpOverlay();
    if (o) { o.hidden = true; delete o.dataset.phase; }
    var start = $('sec-fp-start');
    if (start) start.disabled = !(fpState && fpState.ready === true && fpState.enrollment_supported === true);
    var term = $('fp-enroll-terminal');
    if (term) { term.hidden = true; term.textContent = ''; term.className = 'fp-enroll-terminal'; }
    if (message) setText('sec-fp-result', message);
    if (kind === 'success') { setText('sec-fp-result', message || 'Fingerprint enrolled in secure storage.'); }
    fpMirrorClose();
    fpSetPhase('idle');
    // Refresh the authoritative backend state after EVERY close, successful or
    // otherwise, so Settings never shows a stale Enrolled/Not-enrolled line.
    // The explicit outcome message is re-asserted after the refresh resolves.
    if (typeof loadFp === 'function') {
      try {
        var keep = message || '';
        Promise.all([loadFp(), loadSecurity()]).then(function () {
          if (keep) setText('sec-fp-result', keep);
        }, function () {
          if (keep) setText('sec-fp-result', keep);
        });
      } catch (e) {}
    }
  }
  function fpSetTerminal(text, kind) {
    var term = $('fp-enroll-terminal');
    if (!term) return;
    term.textContent = text || '';
    term.hidden = !text;
    term.className = 'fp-enroll-terminal' + (kind ? ' ' + kind : '');
  }
  function fpRenderJob(job) {
    if (!job || !fpOverlayOpen()) return;
    if (fpJobTerminal) return;  /* stale/late callback must not repaint a terminal state */
    var type = job.type || (job.event && job.event.type) || 'state';
    var stage = job.stage || 'acquisition';
    var msg = job.message || (job.event && job.event.message) || '';
    var upd = Number(job.updated_at || 0);
    if (upd && upd !== fpLastJobUpdatedAt) {
      fpLastJobUpdatedAt = upd;
      fpLastBackendAt = Date.now();
    }
    try {
      if (window.parent && window.parent !== window) {
        window.parent.postMessage({ type: 'nuxel-fp-overlay-state',
          state: { type: type, stage: stage, message: msg,
                   progress: Number.isFinite(Number(job.progress)) ? Number(job.progress) : null,
                   terminal: fpJobTerminal } }, window.location.origin);
      }
    } catch (e) {}
    var step = $('fp-enroll-step');
    var inst = $('fp-enroll-instruction');
    var detail = $('fp-enroll-detail');
    var progress = Number.isFinite(Number(job.progress)) ? Number(job.progress) : null;
    if (type === 'touch' || stage === 'starting_sensor') {
      /* The backend has actually started the QBT2000 sensor session.  Only
         now does the launcher glass mirror draw the penguin over the real
         physical sensor position. */
      setFpAnchorVisible(true);
      if (type === 'touch' || stage === 'starting_sensor') fpSetPhase('acquiring');
      fpMirrorOpen();
    }
    if (type === 'touch' || stage === 'starting_sensor') {
      fpSetPhase('acquiring');
      if (step) setText('fp-enroll-step', 'Touch the scanner');
      if (inst) setText('fp-enroll-instruction', 'Touch and hold the scanner');
      if (detail) setText('fp-enroll-detail', 'Keep your finger on the QBT2000 ultrasonic sensor until instructed to lift.');
      setFpAnchorState('touch');
    } else if (type === 'lift') {
      fpSetPhase('reposition');
      if (step) setText('fp-enroll-step', 'Lift your finger');
      if (inst) setText('fp-enroll-instruction', 'Lift and reposition');
      if (detail) setText('fp-enroll-detail', 'The secure sensor accepted this touch. Lift your finger and touch again for the next part of the print.');
      setFpAnchorState('lift');
    } else if (type === 'retry') {
      fpSetPhase('awaiting_touch');
      if (step) setText('fp-enroll-step', 'Try again');
      if (inst) setText('fp-enroll-instruction', 'Touch was not accepted');
      if (detail) setText('fp-enroll-detail', msg || 'Lift your finger and try again using the QBT2000 scanner.');
      setFpAnchorState('error');
    } else if (type === 'success') {
      fpFinishSuccess(job);
    } else if (type === 'error') {
      fpFinishFailure(msg || 'The secure service did not complete enrollment.');
    } else if (type === 'cancelled') {
      fpFinishFailure('Enrollment cancelled. Nothing was enrolled.', 'cancelled');
      setText('fp-enroll-step', 'Cancelled');
      setText('fp-enroll-instruction', 'Enrollment cancelled');
    } else {
      if (stage === 'authorization') fpSetPhase('authorizing');
      else if (stage === 'starting_sensor') fpSetPhase('starting_sensor');
      else if (stage === 'finalizing') fpSetPhase('finalizing');
      else if (fpPhase === 'idle' || fpPhase === 'authorizing') fpSetPhase('awaiting_touch');
      setFpAnchorVisible(true);
      if (step) setText('fp-enroll-step', stage === 'authorization' ? 'Owner authorization' : (stage === 'finalizing' ? 'Secure completion' : 'Secure sensor session'));
      if (inst && msg) setText('fp-enroll-instruction', stage === 'authorization' ? 'Authorizing with Gatekeeper' : (stage === 'finalizing' ? 'Finishing enrollment' : msg));
      if (detail && msg && stage !== 'acquisition') setText('fp-enroll-detail', msg);
      if (stage === 'starting_sensor') setFpAnchorState('touch');
    }
    var prog = $('fp-enroll-progress');
    if (prog && progress !== null && Number.isFinite(progress) && progress >= 0 && progress <= 100) {
      prog.hidden = false;
      var fill = $('fp-enroll-progress-fill');
      if (fill) fill.style.width = Math.max(0, Math.min(100, Math.round(progress))) + '%';
      setText('fp-enroll-progress-label', Math.round(progress) + '%');
    }
  }
  function fpShowProgress(pct) {
    var prog = $('fp-enroll-progress');
    if (!prog) return;
    var n = Math.max(0, Math.min(100, Math.round(Number(pct) || 0)));
    prog.hidden = false;
    var fill = $('fp-enroll-progress-fill');
    if (fill) fill.style.width = n + '%';
    setText('fp-enroll-progress-label', n + '%');
  }
  function fpFinishSuccess(job) {
    if (fpJobTerminal || fpPhase === 'complete') return;
    fpJobTerminal = true;
    fpPhase = 'complete';
    if (fpPollTimer) { clearTimeout(fpPollTimer); fpPollTimer = null; }
    fpJobId = null;
    fpJobSeq++;
    var step = $('fp-enroll-step');
    var inst = $('fp-enroll-instruction');
    var detail = $('fp-enroll-detail');
    if (step) setText('fp-enroll-step', 'Enrollment complete');
    if (inst) setText('fp-enroll-instruction', 'Fingerprint enrolled');
    if (detail) setText('fp-enroll-detail', 'The secure service confirmed genuine enrollment. Press Done to return to Settings.');
    setFpAnchorState('success');
    fpShowProgress(100);
    fpSetTerminal('Fingerprint enrolled in secure storage. Production unlock remains disabled until separately qualified.', 'success');
    fpSetPhase('complete');
    fpMirrorClose();
    var start = $('sec-fp-start');
    if (start) start.disabled = true;
    var okMsg = 'Fingerprint enrolled in secure storage. Production unlock remains disabled until separately qualified.';
    setText('sec-fp-result', okMsg);
    fpRefreshAfterOutcome(okMsg);
  }
  function fpFinishFailure(message, visual) {
    if (fpJobTerminal || fpPhase === 'complete') return;
    fpJobTerminal = true;
    if (fpPollTimer) { clearTimeout(fpPollTimer); fpPollTimer = null; }
    fpJobId = null;
    fpJobSeq++;
    setFpAnchorState(visual || 'error');
    fpSetTerminal(message || 'Enrollment did not complete. Your existing PIN is unchanged.', 'error');
    fpSetPhase('failed');
    fpMirrorClose();
    var shown = message || 'Enrollment did not complete. Your existing PIN is unchanged.';
    setText('sec-fp-result', shown);
    fpRefreshAfterOutcome(shown);
  }
  function fpFinishTimeout() {
    if (fpJobTerminal || fpPhase === 'complete') return;
    fpJobTerminal = true;
    fpPhase = 'timed_out';
    if (fpPollTimer) { clearTimeout(fpPollTimer); fpPollTimer = null; }
    fpJobId = null;
    fpJobSeq++;
    setFpAnchorState('timeout');
    fpSetTerminal('The secure fingerprint service did not answer in time. Press Close and retry; your PIN is unchanged.', 'error');
    fpSetPhase('failed');
    fpMirrorClose();
    var shown = 'Fingerprint enrollment timed out. Nothing was enrolled. Your existing PIN is unchanged.';
    setText('sec-fp-result', shown);
    fpRefreshAfterOutcome(shown);
  }
  function fpCheckJobHealth() {
    /* A stalled or silent backend must never look like a live sensor wait.
       Report the stall honestly; Cancel/Back stay live the whole time. */
    if (fpJobTerminal) return;
    var now = Date.now();
    if (!fpJobStartedAt) return;
    if (now - fpJobStartedAt > FP_JOB_HARD_TIMEOUT_MS) {
      fpFinishTimeout();
      return;
    }
    var last = Math.max(fpLastBackendAt || 0, fpJobStartedAt || 0);
    if (!fpSlowNoticeShown && now - last > FP_STALL_NOTICE_MS) {
      fpSlowNoticeShown = true;
      fpSetTerminal('Waiting for the secure sensor session to report… This can take a moment. Press Cancel or Back to stop.', 'error');
    }
  }
  function fpPollJob(jobId, seq) {
    if (!fpOverlayOpen() || fpJobId !== jobId || seq !== fpJobSeq || fpJobTerminal) return;
    fpCheckJobHealth();
    if (fpJobTerminal) return;
    authorityCall('fingerprint', 'enrollment-status', { job_id: jobId }).then(function (r) {
      /* Stale-response guard: a response belonging to an older job, an older
         poll generation, or a job that already reached a terminal outcome
         (e.g. a late cancelled/error after success) is dropped. */
      if (fpJobTerminal || !fpOverlayOpen() || fpJobId !== jobId || seq !== fpJobSeq) return;
      if (!r || r.success !== true) {
        fpFinishFailure('Enrollment progress channel was lost. Press Close and retry; your PIN is unchanged.');
        return;
      }
      if (r.status === 'succeeded') {
        fpFinishSuccess(r);
        return;
      }
      if (r.status === 'failed' || r.status === 'error') {
        fpFinishFailure((r.event && r.event.message) || r.message) ;
        return;
      }
      if (r.status === 'cancelled') {
        fpFinishFailure('Enrollment cancelled. Nothing was enrolled.', 'cancelled');
        return;
      }
      fpRenderJob(r);
      if (fpJobTerminal) return;
      fpPollTimer = setTimeout(function () { fpPollJob(jobId, seq); }, 280);
    }, function () {
      if (fpJobTerminal || !fpOverlayOpen() || fpJobId !== jobId || seq !== fpJobSeq) return;
      fpPollTimer = setTimeout(function () { fpPollJob(jobId, seq); }, 500);
    });
  }
  function submitFpCredential() {
    var input = $('sec-fp-cred');
    var secret = input ? String(input.value || '') : '';
    if (input) input.value = '';
    clearFpCredential();
    input = null;
    if (!fpOverlayOpen()) return;
    if (fpPhase !== 'authorizing') return;
    if (!secret || secret.length < 4 || secret.length > 16) {
      secret = null;
      setText('fp-enroll-auth-status', 'A 4 to 16 character owner credential is required. Nothing was changed.');
      return;
    }
    if (!fpState || fpState.ready !== true || fpState.enrollment_supported !== true) {
      secret = null;
      setText('fp-enroll-auth-status', 'Secure fingerprint enrollment is unavailable on this build. Use PIN.');
      return;
    }
    if (!settingsBridgeIdentityOk()) {
      secret = null;
      setText('fp-enroll-auth-status', 'Fingerprint enrollment requires the authenticated Settings surface. Refresh Settings and try again.');
      return;
    }
    var cont = $('sec-fp-cred-continue'), cancel = $('sec-fp-cred-cancel');
    if (cont) cont.disabled = true;
    if (cancel) cancel.disabled = true;
    /* Obtain a fresh launcher-minted token before the credential leaves the
       page. This is the owner-authority exchange, not a self-bootstrap token. */
    setText('fp-enroll-auth-status', 'Authorizing with the authenticated Settings launcher…');
    authorityCall('fingerprint', 'start-enrollment', { credential: secret })
      .then(function (r) {
        secret = null;
        if (cont) cont.disabled = false;
        if (cancel) cancel.disabled = false;
        if (!r || r.success !== true) {
          setText('fp-enroll-auth-status', 'Enrollment did not start: ' +
            ((r && (r.error || r.detail)) || 'authorization failed') +
            '. Your existing PIN is unchanged.');
          return;
        }
        fpJobId = (r.job_id || (r.job && r.job.job_id) || '');
        if (!fpJobId) {
          setText('fp-enroll-auth-status', 'The bridge did not return an enrollment job. Nothing was enrolled.');
          return;
        }
        /* Do not restart a job that already reached a terminal outcome. */
        if (fpJobTerminal || fpPhase === 'complete') return;
        fpJobStartedAt = Date.now();
        fpLastBackendAt = 0;
        fpLastJobUpdatedAt = 0;
        fpSlowNoticeShown = false;
        var seq = ++fpJobSeq;
        setFpAuthVisible(false);
        fpSetPhase('starting_sensor');
        setFpAnchorVisible(true);
        setFpAnchorState('');
        setText('fp-enroll-step', 'Secure sensor session');
        setText('fp-enroll-instruction', 'Starting the QBT2000 sensor…');
        setText('fp-enroll-detail', 'Waiting for the secure fingerprint service to confirm the sensor session.');
        positionFpSensorOverlay();
        /* The job is already running on the bridge; poll real backend state.
           The touch instruction is shown by fpRenderJob only when the TA
           actually reports a live touch round-trip (ENROLL_TOUCH). */
        fpPollJob(fpJobId, seq);
      }, function (err) {
        secret = null;
        if (cont) cont.disabled = false;
        if (cancel) cancel.disabled = false;
        setText('fp-enroll-auth-status', 'Enrollment request failed: ' + (err && err.message || err));
      });
  }
  function fpCloseCompleted() {
    /* Closing a SUCCESSFUL screen is never a cancellation: no cancel RPC,
       no template deletion, just return to Settings and refresh status. */
    var msg = 'Fingerprint enrolled in secure storage. Production unlock remains disabled until separately qualified.';
    fpMirrorClose();
    closeFpOverlay(msg, 'success');
    fpRefreshAfterOutcome(msg);
  }
  function fpRefreshAfterOutcome(message) {
    /* Refresh the authoritative backend status, then re-assert the explicit
       outcome line so a status refresh never erases a cancel/failure/success
       message with the generic "No fingerprint registered yet". */
    var keep = message || '';
    try {
      Promise.all([loadFp(), loadSecurity()]).then(function () {
        if (keep) setText('sec-fp-result', keep);
      }, function () {
        if (keep) setText('sec-fp-result', keep);
      });
    } catch (e) {
      if (keep) setText('sec-fp-result', keep);
    }
  }
  function fpCancelEnrollment() {
    /* Completion and cancellation are mutually exclusive: once complete,
       every cancel/close/back path becomes a normal Done close. */
    if (fpPhase === 'complete') { fpCloseCompleted(); return; }
    if (fpJobTerminal) { closeFpOverlay('', ''); return; }
    if (fpPollTimer) { clearTimeout(fpPollTimer); fpPollTimer = null; }
    fpJobSeq++;
    var jobId = fpJobId;
    fpJobId = null;
    clearFpCredential();
    fpJobTerminal = true;
    fpPhase = 'cancelled';
    var consumed = false;
    var finish = function () {
      if (consumed) return;
      consumed = true;
      closeFpOverlay('Enrollment cancelled. Nothing was enrolled.', '');
    };
    if (!jobId) { finish(); return; }
    /* Cancel via the backend: BAuth_Cancel (cmd 10) is invoked by the
       qualified native path. No credential was stored by this RPC. */
    authorityCall('fingerprint', 'cancel', { job_id: jobId }).then(finish, finish);
  }
  var fpVerifyBusy = false;
  var fpVerifyStopped = false;
  var fpVerifyCancelled = false;
  var fpVerifyPollTimer = null;
  function fpRecognitionDiagnostic(r) {
    // Only numeric driver diagnostics: never render arbitrary native output.
    var d = r && r.diagnostic;
    if (!d || typeof d !== 'object') return '';
    var parts = [];
    if (Number.isInteger(d.exit_code)) parts.push('driver exit ' + d.exit_code);
    var reply = d.reply;
    ['result', 'origin', 'status2'].forEach(function (key) {
      if (reply && /^0x[0-9a-fA-F]{8}$/.test(reply[key])) parts.push(key + '=' + reply[key]);
    });
    return parts.length ? ' (' + parts.join(', ') + ')' : '';
  }
  function fpVerifyProgress() {
    if (!fpVerifyBusy || fpVerifyCancelled) return;
    authorityCall('fingerprint', 'recognition-status', {}).then(function (st) {
      if (!fpVerifyBusy || fpVerifyCancelled || document.hidden) return;
      if (st && st.active && (st.stage === 'waiting' || st.stage === 'acquisition')) {
        fpMirrorOpen();
        var message = st.stage === 'acquisition' ? 'Touch the physical QBT2000 scanner. Recognition does not unlock.' : 'Scanner authorized. Waiting for acquisition.';
        setText('sec-fp-result', message);
        var oval = $('sec-fp-oval');
        if (oval) { oval.dataset.fpVisual = st.visual; oval.dataset.fpVisible = 'true'; }
        if (fpEmbedded()) window.parent.postMessage({ type: 'nuxel-fp-overlay-state',
          state: { operation: 'recognition', visual: st.visual, message: message } }, window.location.origin);
      }
      fpVerifyPollTimer = setTimeout(fpVerifyProgress, 300);
    }, function () {
      fpVerifyCancel();
    });
  }
  function fpVerifyOpen() {
    authorityCall("fingerprint", "recognition-status", { observation: "verify_clicked" });
    if (fpVerifyBusy || fpVerifyStopped) return;
    if (!fpState || fpState.ready !== true || fpState.enrolled !== true) {
      setText('sec-fp-result', 'No verified enrolled fingerprint is available to recognize.');
      return;
    }
    var box = $('sec-fp-verify-box');
    var input = $('sec-fp-verify-cred');
    if (box) box.hidden = false;
    setText('sec-fp-result', 'Authorize recognition privately. The finger is not read until owner authorization succeeds. Production unlock remains disabled.');
    if (input) { try { input.focus(); } catch (e) {} }
  }
  function fpVerifyCancel() {
    fpVerifyCancelled = true;
    fpVerifyStopped = fpVerifyBusy || fpVerifyStopped;
    var abort = $('sec-fp-verify-abort'); if (abort) abort.hidden = true;
    if (fpVerifyPollTimer) clearTimeout(fpVerifyPollTimer);
    fpMirrorClose();
    if (fpVerifyBusy) authorityCall('fingerprint', 'cancel', {});
    var box = $('sec-fp-verify-box');
    var input = $('sec-fp-verify-cred');
    if (input) input.value = '';
    if (box) box.hidden = true;
    setText('sec-fp-result', 'Recognition cancelled. Nothing was authenticated.');
  }
  function fpVerifyRun() {
    var input = $('sec-fp-verify-cred');
    if (fpVerifyBusy || fpVerifyStopped) {
      if (input) input.value = '';
      return;
    }
    var secret = input ? String(input.value || '') : '';
    if (input) input.value = '';
    if (!secret || secret.length < 4 || secret.length > 16) {
      setText('sec-fp-result', 'Enter the owner credential to authorize recognition.');
      return;
    }
    var box = $('sec-fp-verify-box');
    fpVerifyBusy = true;
    var abort = $('sec-fp-verify-abort'); if (abort) abort.hidden = false;
    fpVerifyCancelled = false;
    var run = $('sec-fp-verify-run');
    if (run) run.disabled = true;
    if (box) box.hidden = true;
    setText('sec-fp-result', 'Owner authorization in progress. Touch the QBT2000 scanner only when prompted.');
    var pending = authorityCall('fingerprint', 'verify', { unlock: false, credential: secret });
    secret = '';
    fpVerifyPollTimer = setTimeout(fpVerifyProgress, 300);
    pending.then(function (r) {
      secret = '';
      fpVerifyBusy = false;
      if (abort) abort.hidden = true;
      if (fpVerifyPollTimer) clearTimeout(fpVerifyPollTimer);
      fpMirrorClose();
      if (fpVerifyCancelled) { if (run) run.disabled = true; return; }
      if (r && r.success === true && r.matched === true && r.authenticated === false) {
        setText('sec-fp-result', 'Fingerprint recognized (non-unlocking security check). Production unlock remains disabled.');
      } else {
        fpVerifyStopped = true;
        setText('sec-fp-result', 'Recognition stopped: ' + ((r && r.error) || 'unconfirmed_result') + fpRecognitionDiagnostic(r) + '. No authentication was granted. Do not retry.');
      }
      if (run) run.disabled = fpVerifyStopped;
    }, function () {
      secret = '';
      fpVerifyBusy = false;
      if (abort) abort.hidden = true;
      fpVerifyStopped = true;
      if (fpVerifyPollTimer) clearTimeout(fpVerifyPollTimer);
      fpMirrorClose();
      setText('sec-fp-result', 'Recognition could not be completed. No authentication was granted. Do not retry.');
    });
  }
  function fpDelete() {
    call('fingerprint', 'delete', {}).then(function (r) {
      if (!r || r.success !== true || r.deleted !== true) {
        setText('sec-fp-result', 'Secure deletion unavailable: ' + ((r && (r.detail || r.error)) || 'unknown'));
        return;
      }
      setText('sec-fp-result', 'Secure fingerprint deleted.');
      loadSecurity(); loadFp();
    });
  }
  function fpEnableUnlock() {
    call('security', 'set-biometric-unlock', { enabled: true }).then(function (r) {
      if (!r || r.success !== true) {
        setText('sec-fp-result', 'Refused: ' + ((r && (r.detail || r.error)) || 'unknown'));
      } else {
        setText('sec-fp-result', 'Fingerprint is set. Production fingerprint unlock remains disabled until separately qualified; the PIN button stays available.');
        loadSecurity();
      }
      loadFp();
    });
  }

  // ---- security -----------------------------------------------------------
  var selectedMode = null;
  var patternSeq = [];
  var patternDrawing = false;
  var PATTERN_POS = [0,1,2,3,4,5,6,7,8].map(function (i) {
    return { x: 50 + (i % 3) * 100, y: 50 + Math.floor(i / 3) * 100 };
  });
  function drawPatternTrail() {
    var line = $('sec-pattern-trail');
    if (!line) return;
    var pts = patternSeq.map(function (i) {
      return PATTERN_POS[i].x + ',' + PATTERN_POS[i].y;
    }).join(' ');
    line.setAttribute('points', pts);
    /* v0.8.5: static glow under-stroke replaces the per-move drop-shadow
       filter (software WebKit re-filtered the whole editor on every tap). */
    var glow = $('sec-pattern-trail-glow');
    if (glow) glow.setAttribute('points', pts);
    Array.prototype.forEach.call(document.querySelectorAll('#sec-pattern-dots .pattern-dot'), function (d) {
      d.classList.toggle('active', patternSeq.indexOf(Number(d.dataset.dot)) >= 0);
    });
    var set = $('sec-pattern-set');
    if (set) {
      /* NUXEL-105200: two-draw wizard.  Step 1 = first draw ("Continue"),
         step 2 = the SAME pattern again ("Set pattern lock").  The button is
         disabled until the current draw is long enough for its step. */
      if (!wirePatternEditor._first) {
        set.disabled = patternSeq.length < 4;
        set.textContent = 'Continue';
      } else {
        set.disabled = patternSeq.length < 4;
        set.textContent = 'Set pattern lock';
      }
    }
    setText('sec-pattern-wizard-status', patternSeq.length < 4
      ? ((wirePatternEditor._first ? 'Draw the SAME pattern again.' : 'Draw a pattern (at least 4 dots).') +
         (patternSeq.length ? '  Used: ' + patternSeq.length + ' dots — add ' : '') )
      : (wirePatternEditor._first
          ? 'Now press "Set pattern lock" (or Cancel to start over).'
          : 'Press "Continue", then draw the same pattern once more to confirm it.'));
  }
  function buildPatternEditor() {
    var box = $('sec-pattern-dots');
    if (!box || box.children.length) return;
    PATTERN_POS.forEach(function (p, i) {
      var d = document.createElement('div');
      d.className = 'pattern-dot';
      d.dataset.dot = String(i);
      d.style.left = p.x + '%';
      d.style.top = p.y + '%';
      d.innerHTML = '<img src="/assets/nuxel-lockhead.png" alt="">';
      box.appendChild(d);
    });
  }
  function patternPoint(ev) {
    var ed = $('sec-pattern-editor');
    if (!ed) return -1;
    var r = ed.getBoundingClientRect();
    var gx = (ev.clientX - r.left) / r.width * 300;
    var gy = (ev.clientY - r.top) / r.height * 300;
    for (var i = 0; i < 9; i++) {
      // Keep the hit target close to the illustrated lockhead; the old radius
      // let diagonal drags select neighbouring dots too easily.
      if (Math.hypot(gx - PATTERN_POS[i].x, gy - PATTERN_POS[i].y) <= 20) return i;
    }
    return -1;
  }
  function wirePatternEditor() {
    buildPatternEditor();
    var ed = $('sec-pattern-editor');
    if (!ed || ed._wired) return;
    ed._wired = true;
    ed.addEventListener('pointerdown', function (ev) {
      var i = patternPoint(ev); if (i < 0) return;
      ev.preventDefault();
      patternDrawing = true; patternSeq = [i];
      try { ed.setPointerCapture(ev.pointerId); } catch (e) {}
      drawPatternTrail();
    });
    ed.addEventListener('pointermove', function (ev) {
      if (!patternDrawing) return;
      var i = patternPoint(ev);
      if (i >= 0 && patternSeq.indexOf(i) < 0) { patternSeq.push(i); ev.preventDefault(); drawPatternTrail(); }
    });
    ed.addEventListener('pointerup', function () { patternDrawing = false; });
    ed.addEventListener('pointercancel', function () { patternDrawing = false; });
  }

  function bindPatternPinCard() {
    try { patternPin = $('sec-pin'); } catch (e) { patternPin = null; }
  }
  function renderSecurity(st) {
    if (!st || st.success === false) { setText('sec-state', 'Security provider unavailable' + (st && st.error ? ': ' + st.error : '')); return; }
    setText('sec-state', json({
      mode: st.mode, locked: st.locked, reason: st.reason, credential_set: st.credential_set,
      pin_fallback_set: st.pin_fallback_set, attempt_policy: st.attempt_policy,
      unlimited_attempts: st.unlimited_attempts, fingerprint: st.fingerprint,
      rate_limit: st.rate_limit, kdf: st.kdf
    }));
    var box = $('sec-modes');
    if (box) {
      box.innerHTML = '';
      ['swipe', 'pattern', 'pin', 'fingerprint'].forEach(function (m) {
        var b = document.createElement('button');
        b.type = 'button'; b.dataset.mode = m;
        b.textContent = m === 'swipe' ? 'Swipe' : (m === 'pin' ? 'PIN' : m.charAt(0).toUpperCase() + m.slice(1));
        if (m === st.mode) b.classList.add('primary');
        if (m === 'fingerprint' && !(st.fingerprint && st.fingerprint.selectable)) {
          b.disabled = true; b.title = 'Set a PIN and enable fingerprint first';
        }
        if (m !== 'swipe' && (!st.pin_fallback_set || (m === 'pattern' && !st.pattern_set))) {
          b.disabled = true; b.title = !st.pin_fallback_set ? 'Set a PIN first' : 'Set a pattern first';
        }
        b.addEventListener('click', function () { chooseMode(m); });
        box.appendChild(b);
      });
    }
    ['unlock', 'pin', 'pattern', 'fingerprint'].forEach(function (kind) {
      var b = $('sec-preset-' + kind);
      if (!b) return;
      var active = (kind === 'unlock') ? st.mode === 'swipe' : st.mode === kind;
      b.classList.toggle('primary', active);
      b.disabled = kind !== 'unlock' && (!st.pin_fallback_set || (kind === 'pattern' && !st.pattern_set) ||
        (kind === 'fingerprint' && !(st.fingerprint && st.fingerprint.selectable)));
    });
    var isPattern = !!st.pattern_set;
    var patternSetup = $('sec-pattern-setup');
    if (patternSetup) patternSetup.disabled = !st.pin_fallback_set;
    var setupBtn = $('sec-pattern-setup'), wizard = $('sec-pattern-wizard');
    if (setupBtn && (!wizard || wizard.hidden)) setupBtn.textContent = isPattern ? 'Change pattern lock' : 'Set up pattern lock';
    setText('sec-pattern-status', isPattern
      ? ('Pattern lock is configured' + (st.pin_fallback_set ? ' with a PIN fallback (Pattern + PIN).' : '. Press "Change pattern lock" to replace it.'))
      : 'No pattern is configured. Press "Set up pattern lock" and draw it twice.');
    var pu = $('sec-policy-unlimited'), pl = $('sec-policy-limited');
    if (pu) pu.classList.toggle('primary', st.attempt_policy === 'unlimited');
    if (pl) pl.classList.toggle('primary', st.attempt_policy === 'limited');
    setText('sec-fp-result', st.fingerprint && st.fingerprint.enrolled
      ? (st.fingerprint.provider_ready ? 'Fingerprint registered; scanner ready.'
        : 'Fingerprint registered in the Vault; the scanner provider is unavailable on this build, so PIN is used.')
      : 'No fingerprint registered yet.');
  }
  function loadVaultStatus() {
    return call('fingerprint', 'vault-status', {}).then(function (vs) {
      if (vs && vs.state) setText('sec-fp-result', vs.initialized
        ? (vs.unlocked ? 'Vault unlocked: ready for fingerprint enrollment.'
          : 'Vault is locked: unlock it before enrolling a fingerprint.')
        : 'Vault has no master password yet: set it in the Vault app before enrolling a fingerprint.');
    });
  }
  function loadSecurity() {
    var t = loadToken.sec = Date.now();
    return call('security', 'status', {}).then(function (st) {
      if (loadToken.sec !== t) return;
      if (!selectedMode) selectedMode = st.mode;
      renderSecurity(st);
      renderFpSecurity();
    });
  }
  function announceMode() {
    try { document.dispatchEvent(new CustomEvent('nuxel:security-mode-changed')); } catch (e) {}
    try { if (window.parent && window.parent !== window) window.parent.postMessage({ type: 'nuxel-security-mode-changed' }, window.location.origin); } catch (e) {}
  }
  function chooseMode(m) {
    selectedMode = m;
    call('security', 'set-mode', { mode: m, confirm_downgrade: m === 'swipe', current_secret: currentSecret() || undefined }).then(function (r) {
      setText('sec-result', r && r.success ? (m === 'swipe' ? 'Swipe only enabled. Saved credentials are retained.' : m + ' unlock enabled.') :
        ('Refused: ' + ((r && (r.detail || r.error)) || 'unknown')));
      if (r && r.success) { var c = $('sec-current'); if (c) c.value = ''; announceMode(); }
      loadSecurity();
    });
  }
  function currentSecret() { var e = $('sec-current'); return e ? e.value : ''; }
  /* A84: one-tap lock presets.  Each sets the credential AND the mode in one
     root-bridge call, so the owner never has to visit two cards. */
  var patternPin = null;
  function presetValue(kind) {
    var pin = $('sec-pin'), p2 = $('sec-pin2');
    var def = '';
    var v = pin && pin.value ? pin.value : def;
    var v2 = p2 && p2.value ? p2.value : v;
    return { v: v, v2: v2 };
  }
  function applyPreset(kind) { chooseMode(kind === 'unlock' ? 'swipe' : kind); }

  function setPin() {
    var p = $('sec-pin'), p2 = $('sec-pin2');
    var v = p ? p.value : '', v2 = p2 ? p2.value : '';
    if (!v) { setText('sec-pin-result', 'Enter a PIN first.'); return; }
    if (v !== v2) { setText('sec-pin-result', 'The two PINs do not match. Nothing was changed.'); return; }
    var params = { pin: v, pin_confirm: v2 };
    var cur = currentSecret(); if (cur) params.current_secret = cur;
    call('security', 'set-pin', params).then(function (r) {
      if (r && r.success) {
        setText('sec-pin-result', 'PIN saved.');
        if (p) p.value = ''; if (p2) p2.value = '';
        var c = $('sec-current'); if (c) c.value = '';
      } else {
        setText('sec-pin-result', 'Refused: ' + ((r && (r.detail || r.error)) || 'unknown'));
      }
      announceMode(); loadSecurity();
    });
  }
  function usePinMode() {
    /* A86: one step.  A typed (confirmed) PIN is stored and PIN mode activated;
       with none typed, an ALREADY stored PIN is reused -- otherwise the owner
       is asked for the new PIN now, never after the mode switch. */
    var p = $('sec-pin'), p2 = $('sec-pin2');
    var v = p ? p.value : '', v2 = p2 ? p2.value : '';
    if (v) {
      if (v !== v2) { setText('sec-pin-result', 'The two PIN entries do not match.'); return; }
      call('security', 'apply-preset', { preset: 'pin', secret: v, secret_confirm: v2, current_secret: currentSecret() || undefined })
        .then(function (r) { setText('sec-pin-result', r && r.success ? 'PIN unlock enabled.' : 'Could not save PIN.'); announceMode(); loadSecurity(); });
      return;
    }
    call('security', 'status', {}).then(function (st) {
      if (!st || st.success === false) { setText('sec-pin-result', 'Security provider unavailable.'); return; }
      if (st.mode === 'pin') { setText('sec-pin-result', 'PIN unlock is already active.'); return; }
      if (!st.pin_fallback_set) {
        setText('sec-pin-result', 'Enter the new PIN twice above first; the phone only switches to PIN once a PIN exists.');
        if (p) p.focus();
        return;
      }
      call('security', 'set-mode', { mode: 'pin', secret: '', current_secret: currentSecret() || undefined })
        .then(function (r) {
          if (r && r.success) { setText('sec-pin-result', 'PIN unlock is now active.'); }
          else setText('sec-pin-result', 'Refused: ' + ((r && (r.detail || r.error)) || 'unknown'));
          announceMode(); loadSecurity();
        });
    });
  }
  /* NUXEL-105200: guided pattern setup.  Nothing is drawn or shown until the
     owner presses "Set up pattern lock"; the matrix is the ONLY way to enter
     the pattern (it is never printed into the page), and nothing is stored
     until it has been drawn twice identically. */
  function patternReset(keepOpen) {
    wirePatternEditor._first = null;
    patternSeq = [];
    drawPatternTrail();
    var w = $('sec-pattern-wizard'), opt = $('sec-pattern-options');
    var set = $('sec-pattern-set');
    if (set) { set.textContent = 'Continue'; set.disabled = true; }
    if (opt) opt.hidden = true;
    if (!keepOpen && w) w.hidden = true;
    setText('sec-pattern-step', 'Step 1 of 2 — draw your pattern (at least 4 dots).');
    setText('sec-pattern-wizard-status', 'Draw the pattern you want to use.');
    var fb = $('sec-pattern-pin'); if (fb) fb.value = '';
    var b = $('sec-pattern-setup');
    if (b && !keepOpen) { b.disabled = false; b.textContent = 'Set up pattern lock'; }
  }
  function openPatternSetup() {
    var w = $('sec-pattern-wizard');
    if (!w) return;
    w.hidden = false;
    var b = $('sec-pattern-setup');
    if (b) { b.disabled = true; b.textContent = 'Setting up…'; }
    wirePatternEditor();
    patternReset(true);
    setText('sec-pattern-status', 'Follow the wizard: draw the pattern twice. Your currently set unlock code is not changed until the wizard finishes.');
    var ed = $('sec-pattern-editor');
    if (ed) { try { ed.scrollIntoView({ block: 'center', behavior: 'smooth' }); } catch (e) {} }
  }
  function setPatternFromEditor() {
    var first = patternSeq.join('-');
    if (!wirePatternEditor._first) {
      if (patternSeq.length < 4) { setText('sec-pattern-wizard-status', 'Use at least 4 dots.'); return; }
      wirePatternEditor._first = first;
      patternSeq = []; drawPatternTrail();
      setText('sec-pattern-step', 'Step 2 of 2 — draw the SAME pattern again.');
      setText('sec-pattern-wizard-status', 'Draw the identical pattern to confirm it.');
      return;
    }
    if (wirePatternEditor._first !== first) {
      setText('sec-pattern-wizard-status', 'The two patterns did not match. Starting again — draw the pattern you want.');
      patternReset(true);
      setText('sec-pattern-step', 'Step 1 of 2 — draw your pattern (at least 4 dots).');
      return;
    }
    var params = { pattern: first, pattern_confirm: first };
    var fb = $('sec-pattern-pin');
    if (fb && fb.value) params.fallback_pin = fb.value;
    var cur = currentSecret();
    if (cur) params.current_secret = cur;
    var set = $('sec-pattern-set');
    if (set) { set.disabled = true; set.textContent = 'Saving…'; }
    call('security', 'set-pattern', params).then(function (r) {
      if (r && r.success) {
        var withPin = r.pin_fallback_set || (fb && fb.value);
        var msg = withPin
          ? 'Pattern + PIN lock is set: swipe the lockhead up, draw the pattern, or tap the PIN button and type the PIN.'
          : 'Pattern lock is set: swipe the lockhead up and draw the pattern.';
        patternReset(false);
        setText('sec-pattern-status', msg);
        setText('sec-pattern-card-state', msg);
        var c = $('sec-current'); if (c) c.value = '';
        call('security', 'lock', { reason: 'pattern-set' }).then(function () { announceMode(); loadSecurity(); });
      } else {
        var why = (r && (r.detail || r.error)) || 'unknown';
        setText('sec-pattern-wizard-status', 'Refused: ' + why + ' — draw the pattern twice again.');
        patternReset(true);
        setText('sec-pattern-wizard-status', 'Refused: ' + why + ' — draw the pattern twice again.');
      }
    }).catch(function (e) {
      setText('sec-pattern-wizard-status', 'Setup failed: ' + (e && (e.message || e)) + '. Nothing was changed.');
      patternReset(true);
    });
  }
  function setPolicy(policy) {
    call('security', 'set-attempt-policy', { policy: policy }).then(function (r) {
      setText('sec-policy-result', r && r.success
        ? (policy === 'unlimited' ? 'Unlimited attempts: the phone can no longer lock you out.'
          : 'Limited attempts: a delay starts after repeated failures.')
        : ('Refused: ' + ((r && (r.error || r.detail)) || 'unknown')));
      loadSecurity();
    });
  }

  // ---- software -----------------------------------------------------------
  function renderSoftware(st) {
    if (!st || st.success === false) {
      setText('software-state', 'Software provider unavailable' + (st && st.error ? ': ' + st.error : ''));
      setText('flatpak-state', 'Flatpak status unknown');
      return;
    }
    setText('software-state', json({
      native_ready: st.native_ready, backend: st.native_backend, ui: st.native_ui,
      rpm: st.native.rpm, dnf: st.native.dnf, dnf5: st.native.dnf5,
      packagekitd: st.native.packagekitd, gnome_software: st.native.gnome_software,
      polkit: st.polkit, appstream: st.native.appstream
    }));
    if (open) open.disabled = !st.native_ui;
    setText('software-detail', st.native_ready
      ? 'Native RPM backend ready. Opening Software requires a polkit agent in the session; transactions always prompt.'
      : 'Native package backend is incomplete: ' + json(st.native));
    setText('flatpak-state', json({
      ready: st.flatpak_ready, blocker: st.flatpak_blocker,
      flatpak: st.flatpak.flatpak, bwrap: st.flatpak.bwrap,
      portal: st.flatpak.portal, user_namespace: st.flatpak.user_namespace
    }));
  }
  function loadSoftware() { var t = loadToken.soft = Date.now(); return call('software', 'status', {}).then(function (st) { if (loadToken.soft === t) renderSoftware(st); }); }
  function openSoftware() {
    fetch('/api/v1/apps/exec', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ app_id: 'nuxel-settings', target: 'org.gnome.Software', source: 'settings' })
    }).then(function (r) { return r.json(); }).then(function (r) {
      setText('software-detail', r && r.success ? ('Software launched (' + (r.outcome || 'started') + ')') :
        ('Launch refused: ' + ((r && (r.error || r.detail)) || 'unknown')));
    }).catch(function (e) { setText('software-detail', 'Launch failed: ' + (e && e.message || e)); });
  }

  // ---- tab loading (only on selection, with stale-request tokens) ---------
  var loaders = { notifications: function () { return Promise.all([loadDnd(), loadLed()]); },
                  nfc: loadNfc, fingerprint: function () { return Promise.all([loadFp(), loadSecurity()]); },
                  security: function () { return Promise.all([loadSecurity(), loadFp(), loadVaultStatus()]); },
                  software: loadSoftware };
  document.querySelectorAll('.tab').forEach(function (t) {
    t.addEventListener('click', function () {
      var fn = loaders[t.dataset.tab];
      if (fn) Promise.resolve(fn()).catch(function (e) { console.warn('[settings] load failed', t.dataset.tab, e); });
    });
  });

  var wire = function (id, fn) { var e = $(id); if (e) e.addEventListener('click', fn); };
  wire('dnd-refresh', loadDnd);
  wire('dnd-toggle', toggleDnd);
  wire('nfc-refresh', loadNfc);
  wire('nfc-toggle', toggleNfc);
  wire('nfc-test', testNfc);
  wire('nfc-test2', nfcDebugTest);
  wire('nfc-debug-cancel', nfcDebugCancel);
  wire('nfc-debug-clear', nfcDebugClear);
  wire('nfc-write', writeNfc);
  var nfcConfirm = $('nfc-write-confirm');
  if (nfcConfirm) nfcConfirm.addEventListener('change', function () { syncNfcWriteControls(null); });
  wire('fp-refresh', loadFp);
  wire('sec-pin-set', setPin);
  wire('sec-pin-mode', usePinMode);
  wire('sec-pattern-setup', openPatternSetup);
  wire('sec-pattern-cancel', function () {
    patternReset(false);
    setText('sec-pattern-status', 'Pattern setup cancelled. Nothing was changed.');
  });
  wire('sec-pattern-set', setPatternFromEditor);
  ['unlock', 'pin', 'pattern', 'fingerprint'].forEach(function (kind) {
    wire('sec-preset-' + kind, function () { applyPreset(kind); });
  });
  wire('sec-pattern-clear', function () { patternReset(true); });
  wire('sec-policy-unlimited', function () { setPolicy('unlimited'); });
  wire('sec-policy-limited', function () { setPolicy('limited'); });
  wire('sec-fp-start', openFpOverlay);
  wire('sec-fp-cred-continue', submitFpCredential);
  wire('sec-fp-cred-cancel', fpCancelEnrollment);
  /* Upper-right corner control: Cancel while acquiring, Done once complete.
     The Done click path goes through fpCloseCompleted, never the cancel RPC. */
  wire('fp-enroll-close', function () {
    if (fpPhase === 'complete') fpCloseCompleted();
    else fpCancelEnrollment();
  });
  wire('fp-enroll-done', fpCloseCompleted);
  wire('fp-enroll-cancel', fpCancelEnrollment);
  (function () {
    var fpCred = $('sec-fp-cred');
    if (fpCred) {
      fpCred.addEventListener('keydown', function (ev) {
        if (ev.key === 'Enter') { ev.preventDefault(); submitFpCredential(); }
      });
    }
    var o = $('fp-enroll-overlay');
    if (o) {
      o.addEventListener('click', function (ev) {
        /* Tapping the dimmed backdrop closes a completed screen normally; while
           acquiring it is treated like Cancel (as before). */
        if (ev.target === o) {
          if (fpPhase === 'complete') fpCloseCompleted();
          else fpCancelEnrollment();
        }
      });
    }
    window.addEventListener('resize', function () {
      if (fpOverlayOpen()) positionFpSensorOverlay();
    });
    window.addEventListener('orientationchange', function () {
      if (fpOverlayOpen()) setTimeout(positionFpSensorOverlay, 180);
    });
    window.addEventListener('message', function (ev) {
      if (ev.origin !== window.location.origin || !ev.data) return;
      if (ev.data.type === 'nuxel-fp-overlay-redraw' && fpOverlayOpen()) positionFpSensorOverlay();
    });
    document.addEventListener('visibilitychange', function () {
      if (document.hidden && fpVerifyBusy) fpVerifyCancel();
      if (document.hidden && fpOverlayOpen() && fpJobId && !fpJobTerminal) fpCancelEnrollment();
    });
    /* Back (hardware/nav) must cancel the enrollment and return to Settings,
       never trap the owner in the fullscreen overlay.  The launcher calls
       this same-origin API first for PWA Back (see Nuxel Home _pwaBack). */
    try {
      window.NuxelBack = {
        canGoBack: function () { return fpOverlayOpen(); },
        back: function () {
          if (!fpOverlayOpen()) return false;
          /* Completed screen: Back is a normal Done close, never cancel/delete. */
          if (fpPhase === 'complete') fpCloseCompleted();
          else fpCancelEnrollment();
          return true;
        },
        status: function () { return fpOverlayOpen() ? 'handled' : 'at_root'; }
      };
    } catch (e) {}
    document.addEventListener('keydown', function (ev) {
      if ((ev.key === 'Escape' || ev.key === 'BrowserBack') && fpOverlayOpen()) {
        ev.preventDefault();
        if (fpPhase === 'complete') fpCloseCompleted();
        else fpCancelEnrollment();
      }
    });
    window.addEventListener('message', function (ev) {
      if (ev.origin !== window.location.origin || !ev.data) return;
      if (ev.data.type === 'nuxel-fp-overlay-cancel') {
        if (fpVerifyBusy) { fpVerifyCancel(); return; }
        /* A cancel from the launcher must never rewrite a completed screen. */
        if (fpOverlayOpen() && fpPhase !== 'complete') fpCancelEnrollment();
      }
    });
  })();
  wire('sec-fp-delete', fpDelete);
  wire('sec-fp-unlock-enable', fpEnableUnlock);
  wire('sec-fp-verify', fpVerifyOpen);
  wire('sec-fp-verify-cancel', fpVerifyCancel);
  wire('sec-fp-verify-abort', fpVerifyCancel);
  wire('sec-fp-verify-run', fpVerifyRun);
  wire('fp-security-tab', function () {
    var tab = document.querySelector('.tab[data-tab="security"]');
    if (tab) tab.click();
  });
  wire('software-refresh', loadSoftware);
  wire('software-open', openSoftware);
})();
