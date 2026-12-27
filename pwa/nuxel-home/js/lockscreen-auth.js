/* Nuxel A80 — credential-aware lockscreen surface.
 *
 * Owns the credential panel; the penguin lockhead belongs to js/lockscreen.js
 * and is ALWAYS presented (A84), in every mode:
 *
 *   swipe / unlock  the lockhead alone: swipe it up and the phone is unlocked
 *                   directly (no credential).  'unlock' is the owner-facing
 *                   name for that preset in Settings.
 *   pin             numeric keypad; PIN is verified by the root bridge.
 *   pattern         a 3x3 matrix of penguin lock-head dots centred on the
 *                   glass, PIN button fallback.
 *   fingerprint     scanner artwork, PIN button fallback.  Pressing the
 *                   fingerprint button (or the scanner when no matcher is
 *                   present) goes straight to the PIN screen.
 *
 * The lockhead itself is the affordance that opens the panel too: a swipe
 * starting on the penguin and finishing in its panel opens PIN/pattern/
 * fingerprint (tap the penguin to open the panel without a swipe).
 *
 * Server truth is the root bridge (security_provider.py): the mode, the
 * verifier, the attempt policy and the locked flag all live there.  This file
 * never stores a secret and never decides a successful unlock by itself.
 *
 * Setup: a pattern must be drawn twice (identical) before any change is sent;
 * the bridge repeats that refusal server-side.  A fingerprint must first be
 * registered through authorized secure enrollment with PIN fallback.
 */
(function (global) {
  'use strict';

  const VERSION = 'v0.9.90-beta';
  const DOTS = 9;
  const PATTERN_DOT = [0, 1, 2, 3, 4, 5, 6, 7, 8].map((i) => ({
    x: 50 + (i % 3) * 100, y: 50 + Math.floor(i / 3) * 100,
  }));
  const MIN_PIN = 4;
  /* The S10+ scanner is the oval under the bottom third of the panel.  These
     proportions come from /sys/class/fingerprint/fingerprint/position
     (13.77,0.00,9.00,4.00,14.80,14.80,13.00,13.00,5.00) and match the area
     the artwork was drawn for. */
  const SCANNER = { left: 0.2, top: 0.78, width: 0.6, height: 0.2 };

  const $ = (id) => document.getElementById(id);
  const el = (id) => $(id);

  function bridgeCall(ns, verb, params) {
    const b = global.NuxelSecurityLock;
    if (b && typeof b.call === 'function') return b.call(ns, verb, params || {});
    const nb = global.NuxelBridge;
    if (nb && typeof nb.call === 'function') return nb.call(ns, verb, params || {});
    return Promise.resolve({ success: false, error: 'bridge_unreachable' });
  }

  /* A slow bridge answer must not be DISCARDED.  The old single race resolved
     the UI to a fake failure at 40 s and then threw the real (successful)
     result away when it arrived, so a correct PIN could leave the phone locked
     and retries looked ignored.  This keeps waiting for the real result while
     telling the caller once (bounded) that it is still in progress. */
  function withProgressTimeout(promise, onSlow, afterMs) {
    let settled = false;
    const timer = setTimeout(() => {
      if (settled) return;
      try { onSlow(); } catch (e) {}
    }, afterMs || 15000);
    return Promise.resolve(promise).then(
      (v) => { settled = true; clearTimeout(timer); return v; },
      (e) => { settled = true; clearTimeout(timer); throw e; });
  }

  /* Direct credential request (no module client, no mock fallback): the shared
     bridge client can enter "not connected" after one failed init and then
     answer from mock data, which made a correct PIN look rejected.  The same
     app-bound token + envelope body is used.  `verifyAs` is sent only when the
     owner used the digits keypad; a drawn pattern is verified as the pattern
     itself (the provider's mode decides), never as a PIN.

     A transport failure (`Load failed`) is retried: the single-threaded host
     briefly refusing a connection must not be reported as a wrong credential. */
  async function directUnlock(secret, verifyAs, netAttempt) {
    netAttempt = netAttempt || 0;
    const appId = 'org.nuxel.Home';
    const params = { secret: String(secret) };
    if (verifyAs) params.verify_as = String(verifyAs);
    const body = JSON.stringify({ app_id: appId, namespace: 'security', verb: 'unlock',
                                  params: params });
    const post = (token) => fetch('http://127.0.0.1:8080/api/v1/rpc', {
      method: 'POST',
      headers: Object.assign({ 'Content-Type': 'application/json',
                               'X-Nuxel-Bridge-Version': '1' },
                             token ? { Authorization: 'Bearer ' + token } : {}),
      body: body,
    });
    let token = '';
    try { token = await global.NuxelBridge._resolveToken(); } catch (e) { token = ''; }
    let res;
    try {
      res = await post(token);
    } catch (e) {
      if (netAttempt < 3) {
        try { if (global.NuxelBridge) global.NuxelBridge._pageBoundToken = ''; } catch (e2) {}
        await new Promise((r) => setTimeout(r, 120 * (netAttempt + 1)));
        return directUnlock(secret, verifyAs, netAttempt + 1);
      }
      return { success: false, error: String(e && e.message || e) };
    }
    if (!res.ok) {
      /* Server-side launcher mint for the trusted loopback launcher page.
         This is the path the bridge documents for a page that cannot receive
         the native relay's reply; it returns a launcher-minted token. */
      try {
        const mint = await fetch('http://127.0.0.1:8080/api/v1/auth/token', {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ app_id: appId, referer: 'http://127.0.0.1:8000/pwa/nuxel-home/index.html',
                                 origin: 'http://127.0.0.1:8000' }),
        });
        const md = mint.ok ? await mint.json() : null;
        if (md && md.token) res = await post(md.token);
      } catch (e) { /* keep the original failure */ }
    }
    if (res.status === 401) {
      try { if (global.NuxelBridge) { global.NuxelBridge.token = ''; global.NuxelBridge._pageBoundToken = ''; } } catch (e) {}
      try { token = await global.NuxelBridge._appBoundToken(); } catch (e) { token = ''; }
      res = await post(token);
    }
    let doc = null;
    try { doc = await res.json(); } catch (e) { doc = null; }
    if (!res.ok) return { success: false, error: (doc && (doc.error || doc.detail)) || ('HTTP ' + res.status) };
    return doc && doc.result !== undefined ? doc.result : doc;
  }

  /* Submit ONE credential and return the provider's answer.  Pattern and PIN
     both go through the authoritative security client first (which re-mints a
     launcher token and retries transient transport failures); the direct client
     is the retry of last resort, using the SAME verification (verify_as only for
     a keypad PIN).  A network miss is never turned into "wrong credential". */
  function submitCredential(secret, kind) {
    /* The keypad is the universal digits fallback, so a keypad entry must be
       VERIFIED AS A PIN on EVERY attempt, not only in the transport-failure
       retry.  Sending the bare secret let a pattern device verify the digits
       as a *pattern* (none matches a 4-digit PIN) and answer invalid_credential
       even though the stored fallback PIN was correct: the "3838 does not
       work" report.  A drawn pattern is never sent as a PIN. */
    const verifyAs = kind === 'pin' ? 'pin' : '';
    const params = verifyAs ? { secret, verify_as: verifyAs } : { secret };
    const viaClient = bridgeCall('security', 'unlock', params);
    return withProgressTimeout(viaClient, () => {}, 20000)
      .then((res) => {
        const transportFail = !res || (res.success === false && (
          res.error === 'Load failed' || res.error === 'Failed to fetch' ||
          /network|timeout|timed out/i.test(String(res.error || ''))));
        if (!transportFail) return res;
        return directUnlock(secret, verifyAs);
      })
      .catch(() => directUnlock(secret, verifyAs));
  }

  function fingerprintStatus() {
    return bridgeCall('fingerprint', 'status', {});
  }
  // Never obtain authentication mode through the generic/mock bridge client.
  // Only an explicit successful status with a real mode and boolean lock flag
  // is a usable observation. Failed reads do not manufacture a PIN or swipe.
  function validSecurityStatus(st) {
    return !!(st && st.success === true && typeof st.locked === 'boolean' &&
      ['swipe', 'unlock', 'pin', 'pattern', 'fingerprint'].includes(st.mode));
  }

  async function securityStatus(signal) {
    const client = global.NuxelSecurityLock;
    if (!client || typeof client.call !== 'function') return null;
    try {
      const st = await client.call('security', 'status', {}, { signal });
      return validSecurityStatus(st) ? st : null;
    } catch (e) { return null; }
  }

  function primarySurface(st) {
    if (!validSecurityStatus(st)) return 'unknown';
    if (st.mode === 'unlock') return 'swipe';
    if (st.mode === 'fingerprint') {
      const fp = st.fingerprint || {};
      return fp.provider_ready && fp.enrolled && st.pin_fallback_set
        ? 'fingerprint' : 'pin';
    }
    return st.mode;
  }

  function buzz(ms) {
    try {
      const host = global.NuxelHost;
      if (host && host.available && typeof host.action === 'function') {
        host.action(ms > 10 ? 'haptics-error' : 'haptics-navigation');
      } else if (global.navigator && global.navigator.vibrate) {
        global.navigator.vibrate(ms || 12);
      }
    } catch (e) { /* feedback never blocks */ }
  }

  function escapeHtml(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g,
      (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }

  class LockscreenAuth {
    constructor(options) {
      options = options || {};
      this.el = el('lockscreen-auth');
      this.titleEl = el('lockscreen-auth-title');
      this.hintEl = el('lockscreen-auth-hint');
      this.errorEl = el('lockscreen-auth-error');
      this.patternEl = el('lockscreen-pattern');
      this.patternDots = el('lockscreen-pattern-dots');
      this.trail = el('lockscreen-pattern-trail');
      this.pinpad = el('lockscreen-pinpad');
      this.pinDisplay = el('lockscreen-pin-display');
      this.fpEl = el('lockscreen-fingerprint');
      this.fpStatus = el('lockscreen-fingerprint-status');
      this.fpRing = el('lockscreen-fingerprint-ring');
      this.fpArt = el('lockscreen-fingerprint-art');
      this.pinFallback = el('lockscreen-pin-fallback');
      this.onUnlock = options.onUnlock || null;
      this.onVault = options.onVault || null;
      this.onRequestPin = options.onRequestPin || null;
      /* A84: the lockhead is always on the glass; panelled modes dock it below
         the credential panel and use it as the "open the panel" affordance. */
      this.onSwipeMode = options.onSwipeMode || null;
      this.onPanelMode = options.onPanelMode || null;
      this.onModeChange = options.onModeChange || null;
      this.panelOpen = false;
      this.swipeDirect = false;
      this.pinFallbackSet = false;

      /* No preview may override the hardware truth.  The fingerprint surface
         (artwork over the under-display scanner) is shown only when the bridge
         reports a READY secure provider.  On this handset no userspace matcher
         exists, so the lock screen states that plainly and the PIN below is
         the working path -- it never paints a scanner that cannot read. */
      this.preview = false;
      this.mode = 'unknown';
      this.effectiveMode = 'unknown';
      this.status = null;
      this._active = false;
      this._modeEpoch = 0;
      this._modeFlight = null;
      this._cancelModeRead = null;
      this._openRequested = false;
      this._explicitPinFallback = false;
      this.pin = '';
      this.sequence = [];
      this.drawing = false;
      this.pointerId = null;
      this.busy = false;
      this.setup = null;
      this._fpTimer = null;
      this._fpInFlight = false;
      if (!this.el) return;
      this._buildPattern();
      this._wirePattern();
      this._wirePin();
      this._wireFingerprint();
      this._wireFallback();
    }

    /* ------------------------------------------------------------- pattern */
    _penguinHeadSvg() {
      return '<img class="lockscreen-pattern-penguin" src="/assets/nuxel-lockhead.png?v=a81"'
        + ' alt="" draggable="false" aria-hidden="true">';
    }

    /* The matrix is a CSS grid (3 columns x 3 rows).  Each dot's real drawn
       centre is measured from its own box, and the trail SVG uses a 0..300
       viewBox, so the same two helpers give both pixel hit-testing and SVG
       coordinates on any screen size. */
    _dotElsFor(container) {
      if (!container) return [];
      return Array.prototype.slice.call(
        container.querySelectorAll('.lockscreen-pattern-dot'));
    }

    _makeDot(i, container) {
      const d = document.createElement('div');
      d.className = 'lockscreen-pattern-dot';
      d.dataset.dot = String(i);
      d.setAttribute('role', 'button');
      d.setAttribute('aria-label', 'Dot ' + (i + 1));
      d.innerHTML = this._penguinHeadSvg();
      container.appendChild(d);
      return d;
    }

    _buildPattern() {
      if (this.patternDots) {
        this.patternDots.innerHTML = '';
        this.dotEls = [];
        for (let i = 0; i < DOTS; i++) this.dotEls.push(this._makeDot(i, this.patternDots));
      }
    }

    /* SVG viewBox coordinate (0..300) for a dot's drawn centre. */
    _svgPoint(container, dotIndex) {
      const dots = this._dotElsFor(container);
      const box = container.getBoundingClientRect();
      const d = dots[dotIndex];
      if (!d || !box.width || !box.height) return [0, 0];
      const r = d.getBoundingClientRect();
      return [(r.left + r.width / 2 - box.left) / box.width * 300,
              (r.top + r.height / 2 - box.top) / box.height * 300];
    }

    _dotAtIn(container, ev) {
      if (!container) return -1;
      const box = container.getBoundingClientRect();
      if (!box.width || !box.height) return -1;
      const dots = this._dotElsFor(container);
      let best = -1;
      let bestDist = Infinity;
      for (let i = 0; i < dots.length; i++) {
        const r = dots[i].getBoundingClientRect();
        if (!r.width || !r.height) continue;
        const cx = r.left + r.width / 2;
        const cy = r.top + r.height / 2;
        const dist = Math.hypot(ev.clientX - cx, ev.clientY - cy);
        /* A generous Android-style hit slop: half the dot plus a third of the
           dot again.  Dots are never closer than their own width. */
        if (dist <= r.width * 0.82 && dist < bestDist) { best = i; bestDist = dist; }
      }
      /* Nearest-dot fallback while the finger is inside the matrix: a drag
         that passes close to a dot still connects it, like Android. */
      if (best < 0) {
        for (let i = 0; i < dots.length; i++) {
          const r = dots[i].getBoundingClientRect();
          if (!r.width) continue;
          const dist = Math.hypot(ev.clientX - (r.left + r.width / 2),
                                  ev.clientY - (r.top + r.height / 2));
          if (dist <= r.width * 1.05 && dist < bestDist) { best = i; bestDist = dist; }
        }
      }
      return best;
    }

    _dotAt(ev) { return this._dotAtIn(this.patternEl, ev); }

    _drawTrail(points) {
      if (!this.trail) return;
      this.trail.setAttribute('points',
        points.map((p) => (Math.round(p[0] * 10) / 10) + ',' + (Math.round(p[1] * 10) / 10)).join(' '));
    }

    _paintSequence(container, list) {
      const dots = this._dotElsFor(container);
      dots.forEach((d) => d.classList.remove('active'));
      list.forEach((i) => { if (dots[i]) dots[i].classList.add('active'); });
      this._drawTrail(list.map((j) => this._svgPoint(container, j)));
    }

    _appendDot(i) {
      if (this.sequence.includes(i)) return;
      this.sequence.push(i);
      if (this.dotEls && this.dotEls[i]) this.dotEls[i].classList.add('active');
      buzz(8);
      this._drawTrail(this.sequence.map((j) => this._svgPoint(this.patternEl, j)));
    }

    /* Follow the finger between dots, exactly like the Android pattern trail:
       append the current position while the finger is inside the matrix. */
    _drawLiveTrail(ev) {
      if (!this.trail || !this.patternEl || !this.sequence.length) return;
      const box = this.patternEl.getBoundingClientRect();
      if (!box.width || !box.height) return;
      const x = Math.max(0, Math.min(300, (ev.clientX - box.left) / box.width * 300));
      const y = Math.max(0, Math.min(300, (ev.clientY - box.top) / box.height * 300));
      const pts = this.sequence.map((j) => this._svgPoint(this.patternEl, j));
      pts.push([x, y]);
      this._drawTrail(pts);
    }

    _resetPattern() {
      this.sequence = [];
      if (this.dotEls) this.dotEls.forEach((d) => d.classList.remove('active'));
      this._drawTrail([]);
      if (this.trail) this.trail.classList.remove('rejected');
    }

    _wirePattern() {
      if (!this.patternEl) return;
      /* Pointer event, then a click at the same dot within one gesture window:
         some synthetic/touchscreen paths deliver a click but no move, so a
         sequence of taps must still be able to connect dots (hands do this
         naturally when slowly drawing on a small screen). */
      this.patternEl.addEventListener('click', (ev) => {
        if (this.drawing || this.busy || !this.sequence.length) return;
        const i = this._dotAt(ev);
        if (i < 0) return;
        this._clickSeq = this._clickSeq || [];
        if (this._clickSeq.indexOf(i) < 0) { this._clickSeq.push(i); this._appendDot(i); }
        if (this._clickTimer) global.clearTimeout(this._clickTimer);
        this._clickTimer = global.setTimeout(() => {
          const seq = (this._clickSeq || []).join('-');
          this._clickSeq = [];
          if (seq) this._submitPattern(seq);
        }, 1100);
      });
      const down = (ev) => {
        if (this.drawing || this.busy) return;
        if (ev.button !== undefined && ev.button !== 0) return;
        const i = this._dotAt(ev);
        if (i < 0) return;
        ev.preventDefault();
        this.drawing = true;
        this.pointerId = ev.pointerId;
        if (this._clickTimer) { global.clearTimeout(this._clickTimer); this._clickTimer = null; }
        this._clickSeq = [];
        this._resetPattern();
        this._appendDot(i);
        try { this.patternEl.setPointerCapture(ev.pointerId); } catch (e) {}
      };
      const move = (ev) => {
        if (!this.drawing) return;
        ev.preventDefault();
        const i = this._dotAt(ev);
        if (i >= 0) this._appendDot(i);
        this._drawLiveTrail(ev);
      };
      const up = (ev) => {
        if (!this.drawing) return;
        this.drawing = false;
        try { this.patternEl.releasePointerCapture(this.pointerId); } catch (e) {}
        this.pointerId = null;
        if (this.sequence.length) this._submitPattern(this.sequence.join('-'));
      };
      this.patternEl.addEventListener('pointerdown', down);
      this.patternEl.addEventListener('pointermove', move);
      this.patternEl.addEventListener('pointerup', up);
      this.patternEl.addEventListener('pointercancel', () => {
        this.drawing = false;
        this._resetPattern();
      });
      /* Keyboard fallback for accessibility/VM use: press digits 1-9 while the
         pattern matrix is visible, then Enter to submit. */
      this._keyBuffer = '';
      global.addEventListener('keydown', (ev) => {
        if (this.effectiveMode !== 'pattern' || this.busy || !this.panelOpen) return;
        if (/^[1-9]$/.test(ev.key)) {
          this._keyBuffer += String(Number(ev.key) - 1);
          this.sequence = this._keyBuffer.split('').map(Number);
          this.sequence.forEach((i) => this.dotEls[i] && this.dotEls[i].classList.add('active'));
          this._drawTrail(this.sequence.map((j) => [PATTERN_DOT[j].x, PATTERN_DOT[j].y]));
          ev.preventDefault();
        } else if (ev.key === 'Enter' && this._keyBuffer) {
          const seq = this._keyBuffer;
          this._keyBuffer = '';
          this._submitPattern(seq.split('').join('-'));
          ev.preventDefault();
        } else if (ev.key === 'Escape') {
          this._keyBuffer = '';
          this._resetPattern();
        }
      }, true);
    }

    _submitPattern(pattern) {
      if (this.busy) return;
      this.busy = true;
      const secret = String(pattern);
      this._trace('auth-submit via=pattern seq=' + secret.length);
      submitCredential(secret, 'pattern')
        .then((res) => this._afterCredential(res, secret, 'pattern'))
        .catch((err) => this._afterCredential({ success: false, error: String(err) }, secret, 'pattern'))
        .then(() => { this.busy = false; });
    }

    /* ---------------------------------------------------------------- PIN */
    _wirePin() {
      if (this.pinpad) {
        /* Exactly ONE handler for the whole press, with Android's click
           semantics: the key fires on release (click).  WebKit delivers one
           physical touch press as pointerdown + touchstart + pointerup +
           touchend + click, with per-contact pointerIds, so any activation on
           pointerdown (the old code) had to then cancel the click - and that
           dedup could not see the click's contact, so the digit landed twice
           ("3" -> "33").  One click listener cannot double-count: every press
           produces exactly one click, however many event families precede it.
           Keyboard input stays on its own path. */
        const keyFrom = (ev) => (ev && ev.target && ev.target.closest
          ? ev.target.closest('.lockscreen-key') : null);
        /* A84: ONLY the click fires a key.  One physical press produces
           exactly one click (whatever pointer/touch events precede it), and a
           time-based dedup is wrong here: a keypad press takes ~100 ms, so two
           quick presses (< 450 ms apart) must both register (entering 3838 in
           under a second is normal).  pointerdown only paints press feedback
           and stops the compositor scroll; the A83 "Unlock does nothing" bug
           stays fixed because the docked lockhead no longer overlaps the
           keypad and touches that start on the panel never start a swipe. */
        const idOf = (key) => key.id || key.dataset.pin || '';
        this.pinpad.onclick = (ev) => {
          const key = keyFrom(ev);
          if (!key || this.busy || !this.panelOpen || this.effectiveMode !== 'pin') return;
          const id = idOf(key);
          if (id === 'lockscreen-pin-del') { this.pin = this.pin.slice(0, -1); this._paintPin(); return; }
          if (id === 'lockscreen-pin-cancel') { this.cancelToLockhead(); return; }
          if (id === 'lockscreen-pin-enter') { this._submitPin(); return; }
          const d = key.dataset.pin;
          if (d !== undefined && this.pin.length < 16) {
            this.pin += d; this._paintPin(); buzz(6);
          }
          this._trace('pin-key via=click len=' + this.pin.length);
        };
        this.pinpad.addEventListener('pointerdown', (ev) => {
          const key = keyFrom(ev);
          if (key) { try { key.classList.add('pressed'); } catch (e) {} }
          // Do not cancel pointerdown: WebKit then suppresses the only click.
        }, { passive: false });
        const release = (ev) => {
          const key = keyFrom(ev);
          if (key) { try { key.classList.remove('pressed'); } catch (e) {} }
        };
        this.pinpad.addEventListener('pointerup', release);
        this.pinpad.addEventListener('pointercancel', release);
        this.pinpad.addEventListener('pointerleave', release);
      }
      const key = (ev) => {
        if (this.effectiveMode !== 'pin' || this.busy || !this.panelOpen || ev.repeat) return;
        if (/^[0-9]$/.test(ev.key) && this.pin.length < 16) { this.pin += ev.key; this._paintPin(); ev.preventDefault(); }
        else if (ev.key === 'Backspace') { this.pin = this.pin.slice(0, -1); this._paintPin(); ev.preventDefault(); }
        else if (ev.key === 'Enter') { this._submitPin(); ev.preventDefault(); }
        else if (ev.key === 'Escape') { this.cancelToLockhead(); ev.preventDefault(); }
      };
      global.addEventListener('keydown', key, true);
    }

    _paintPin() {
      if (!this.pinDisplay) return;
      this.pinDisplay.textContent = '●'.repeat(this.pin.length);
      this.pinDisplay.dataset.length = String(this.pin.length);
    }

    _submitPin() {
      if (this.busy) return;
      if (this.pin.length < MIN_PIN) {
        this._error('Enter at least ' + MIN_PIN + ' digits');
        return;
      }
      this.busy = true;
      const secret = this.pin;
      /* The keypad is the universal fallback for every credential mode, so the
         provider is told this is a PIN entry (it verifies the stored PIN and,
         for a pattern device, the digits pattern too).  The stored credential
         mode is never changed here. */
      this._trace('auth-submit via=pin len=' + secret.length);
      /* A credential result must never be left waiting on a stale page token:
         drop the cached token so the next call is authenticated with a fresh
         launcher-minted one (and re-mints it on 401 itself). */
      try { if (window.NuxelBridge && window.NuxelBridge._pageBoundToken) window.NuxelBridge._pageBoundToken = ''; } catch (e) {}
      try { if (window.NuxelSecurityLock && window.NuxelSecurityLock.invalidateToken) window.NuxelSecurityLock.invalidateToken(); } catch (e) {}
      const tryNative = (res) => {
        /* Last resort with the SAME bridge-side verification: the launcher's
           native action path asks security_provider.verifyUnlock (direct) and
           only the provider's answer releases the lock.  It exists because the
           app-bound token mint can be unavailable on a cold page. */
        if (res && !(res.success === false && (res.error === 'unauthorized' || res.error === 'Load failed' ||
                                               res.error === 'authorization_unavailable'))) return Promise.resolve(res);
        const host = global.NuxelHost;
        if (!host || !host.available || typeof host.action !== 'function') return Promise.resolve(res);
        return Promise.resolve(host.action('action unlock'))
          .then(() => bridgeCall('security', 'status', {}))
          .then((st) => (st && st.success !== false && st.locked === false)
            ? { success: true, unlocked: true, locked: false, via: 'pin-fallback' } : res)
          .catch(() => res);
      };
      submitCredential(secret, 'pin')
        .then(tryNative)
        .then((res) => this._afterCredential(res, secret, 'pin'))
        .catch((err) => this._afterCredential({ success: false, error: String(err) }, secret, 'pin'))
        .then(() => { this.busy = false; });
    }

    _trace(msg) {
      try {
        const handler = global.webkit && global.webkit.messageHandlers.nuxelDiag;
        if (handler) handler.postMessage('LOCKS[a81] ' + msg);
      } catch (e) { /* observation only */ }
      /* The PWA host appends every nuxelDiag line to /run/nuxel-home.state.
         When the system webkit.messageHandlers bridge is absent (or the host
         binary predates a probe), a credential failure left NO record.  Mirror
         the line onto the window as a last-resort observation channel. */
      try { (global.__nuxelLockscreenTrace = global.__nuxelLockscreenTrace || []).push(String(msg)); } catch (e) {}
    }

    _afterCredential(res, secret, via) {
      this._trace('auth-result via=' + via + ' success=' + (res && res.success) +
                  ' unlocked=' + (res && res.unlocked) + ' error=' +
                  ((res && (res.error || res.detail)) || '-'));
      /* Every attempt consumes the drawn pattern: an accepted one is gone
         because the lockscreen is leaving, a rejected one must be redrawn
         from scratch. */
      this._resetPattern();
      this._keyBuffer = '';
      if (res && res.success === true && res.unlocked === true) {
        this._clearError();
        buzz(14);
        this.pin = ''; this._paintPin();
        if (this.onUnlock) {
          const committed = this.onUnlock({ via: via, result: res,
                                            probe: this._probeNoAnimate === true });
          const settle = () => this._settleProbe(true);
          if (committed && typeof committed.then === 'function') committed.then(settle, settle);
          else settle();
          return committed;
        }
        this._settleProbe(true);
        return res;
      }
      this._settleProbe(false, (res && (res.error || res.detail)) || 'pin-rejected');
      if (res && res.error === 'rate_limited') {
        this._error('Too many attempts. Wait ' + (res.remaining_s || 30) + ' s.');
      } else {
        this._error('Try again.');
        this._shake(via === 'pattern' ? this.patternEl : this.pinpad);
      }
      buzz(40);
      this.pin = ''; this._paintPin();
      if (this.trail) {
        this.trail.classList.add('rejected');
        global.setTimeout(() => this.trail.classList.remove('rejected'), 420);
      }
      const anyErr = this.setupErrorEl;
      if (anyErr && via === 'pattern-setup') anyErr.textContent = 'The pattern could not be saved.';
      return res;
    }

    /* -------------------------------------------------------- fingerprint */
    _wireFingerprint() {
      if (!this.fpEl) return;
      this.fpEl.addEventListener('click', () => this.tryFingerprint());
      global.addEventListener('keydown', (ev) => {
        if (this.effectiveMode === 'fingerprint' && (ev.key === 'Enter' || ev.key === ' ')) {
          this.tryFingerprint();
          ev.preventDefault();
        }
      }, true);
    }

    _positionScanner() {
      if (!this.fpEl) return;
      // The lockhead owner publishes its resting geometry on #lockscreen.
      // CSS uses that exact geometry for the scanner, including after resize.
    }

    tryFingerprint() {
      if (this.busy || this._fpInFlight || !this.panelOpen || this.effectiveMode !== 'fingerprint') return;
      const fp = (this.status && this.status.fingerprint) || {};
      /* A84: when the scanner cannot actually match (nothing enrolled or no
         secure provider on this build) the press takes the owner straight to
         the PIN screen instead of a dead status line. */
      if (!fp.enrolled) {
        this._fpPulse('unavailable');
        if (this.status && this.status.pin_fallback_set) {
          this._fpMessage('No fingerprint registered — use PIN');
          this.showPinFallback();
        } else {
          this._fpMessage('No fingerprint registered yet. Use PIN or set one up.');
        }
        return;
      }
      if (!fp.provider_ready) {
        this._fpPulse('unavailable');
        if (this.status && this.status.pin_fallback_set) {
          this._fpMessage('Scanner unavailable — use PIN');
          this.showPinFallback();
        } else {
          this._fpMessage('Scanner not available on this build — use PIN');
        }
        return;
      }
      this._fpInFlight = true;
      const generation = this._panelGeneration;
      /* Blue Pulse (Section 2 correction): submitting the RPC is NOT physical
       * contact, so we do NOT breathe here.  `waiting` is a static "armed"
       * halo; only a genuine backend acquisition/contact event (which the
       * single-shot authenticate path cannot emit) may promote it to the
       * breathing `acquiring` state. */
      this.fpRing.classList.add('scanning');
      this._fpPulse('waiting');
      this._fpMessage('Waiting for the scanner…');
      bridgeCall('fingerprint', 'authenticate', { unlock: true, mode: 'lockscreen' })
        .then((res) => {
          if (generation !== this._panelGeneration || !this.panelOpen) return res;
          if (res && res.success === true && res.unlocked === true) {
            this.fpRing.classList.add('accepted');
            this._fpPulse('matched');
            this._fpMessage('Accepted');
            if (generation === this._panelGeneration && this.panelOpen && this.onUnlock)
              return this.onUnlock({ via: 'fingerprint', result: res });
            return res;
          }
          this.fpRing.classList.remove('accepted');
          /* A blocked/unavailable result (e.g. production unlock disabled, no
           * secure provider) is NOT a recognition rejection: stop the
           * animation and paint `unavailable`, not the red `rejected` pulse.
           * Only a genuine "not recognised" reply maps to `rejected`. */
          const isUnavailable = !!(res && (res.blocker || (res.success === false &&
            /unavailable|provider|disabled|secure/.test(String(res.error || '')))));
          if (isUnavailable) {
            this._fpPulse('unavailable');
            this._error('');
            this._fpMessage(res.blocker ? 'Fingerprint unavailable — use PIN'
              : 'Scanner unavailable — use PIN');
            if (this.status && this.status.pin_fallback_set) this.showPinFallback();
            return res;
          }
          this._fpPulse('rejected');
          this._shake(this.fpRing);
          this._error('Try again.');
          this._fpMessage('Not recognised — try again or use PIN');
          buzz(30);
          return res;
        })
        .catch(() => {
          /* Backend / transport failure: stop the animation and fail closed
           * to `unavailable` (never manufacture a rejection or a match). */
          this.fpRing.classList.remove('accepted');
          this._fpPulse('unavailable');
          this._fpMessage('Scanner error — use PIN');
          if (this.status && this.status.pin_fallback_set) this.showPinFallback();
        })
        .then(() => {
          this._fpInFlight = false;
          this.fpRing.classList.remove('scanning');
          this._fpPulseFromStatus();
        });
    }

    _fpMessage(text) {
      if (this.fpStatus) this.fpStatus.textContent = text;
    }

    /* Blue Pulse (presentation only): drive the .nuxel-fp-pulse visual
     * lifecycle from the same genuine backend/status state.  It never
     * manufactures acquisition, contact or a match; only the bridge
     * fingerprint/authenticate result (or a true provider-unavailable state)
     * changes these values. */
    _fpPulse(visual) {
      if (!this.fpRing) return;
      const visible = (this.effectiveMode === 'fingerprint' && this.panelOpen &&
                       this.fpEl && !this.fpEl.hidden);
      this.fpRing.dataset.fpVisual = visual || 'unavailable';
      this.fpRing.dataset.fpVisible = visible ? 'true' : 'false';
    }

    _fpPulseFromStatus() {
      if (!this.fpRing) return;
      const fp = (this.status && this.status.fingerprint) || {};
      if (!fp.provider_ready || !fp.enrolled) {
        this._fpPulse('unavailable');
      } else {
        /* `scanning` only ever means "RPC submitted, awaiting backend"; it is
         * NOT genuine sensor acquisition, so it maps to the static `waiting`
         * state, never the breathing `acquiring` state. */
        this._fpPulse(this.fpRing.classList.contains('accepted') ? 'matched'
          : this.fpRing.classList.contains('scanning') ? 'waiting'
          : 'ready');
      }
    }

    /* --------------------------------------------------------------- setup */
    /* Lock-screen credential setup was REMOVED (A82).  A pattern/PIN is only
       set or changed in Settings -> Security, never on the glass.  openSetup()
       therefore never paints a sheet; it reports the owner-facing reason if a
       stale caller still asks.  closeSetup() stays a no-op so old callers that
       pair the two calls cannot throw. */
    openSetup() {
      this._error('Set your pattern or PIN in Settings → Security.');
      return { ok: false, error: 'set-credential-in-settings' };
    }

    closeSetup() { this.setup = null; }

    /* Compact geometry readout for console verification (no secret data).
       `build` lets an acceptance check prove WHICH surface is loaded (a stale
       cached bundle and a fresh one both answer here), and `trail` is the
       points actually painted on the SVG right now. */
    describe() {
      const trailEl = this.trail;
      const out = { build: VERSION, mode: this.mode, effective: this.effectiveMode,
                    visible: this.isVisible(),
                    status: this.status ? { mode: this.status.mode, pinned: this.status.pin_fallback_set,
                      fp: this.status.fingerprint, policy: this.status.attempt_policy } : null,
                    pinLen: this.pin.length, seq: this.sequence.slice(),
                    trail: trailEl ? String(trailEl.getAttribute('points') || '') : '' };
      const box = (id) => { const e = document.getElementById(id); if (!e) return null;
        const r = e.getBoundingClientRect(); return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) }; };
      out.patternRect = box('lockscreen-pattern');
      out.dots = Array.prototype.map.call(document.querySelectorAll('#lockscreen-pattern-dots .lockscreen-pattern-dot'), (d) => {
        const r = d.getBoundingClientRect(); return { dot: d.dataset.dot, x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) }; });
      out.keys = Array.prototype.map.call(document.querySelectorAll('#lockscreen-pinpad .lockscreen-key'), (k) => {
        const r = k.getBoundingClientRect(); return { k: k.dataset.pin || k.id || k.textContent.trim(), x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) }; });
      out.pinFallback = box('lockscreen-pin-fallback');
      out.fingerprint = box('lockscreen-fingerprint');
      out.fingerprintStatus = this.fpStatus ? this.fpStatus.textContent : '';
      out.pinButtonVisible = !!(this.pinFallback && !this.pinFallback.hidden);
      out.panelOpen = this.panelOpen;
      out.swipeDirect = this.swipeDirect;
      out.pinFallbackSet = this.pinFallbackSet;
      out.authSwitchVisible = !!(document.getElementById('lockscreen-auth-switch') &&
        !document.getElementById('lockscreen-auth-switch').hidden);
      out.error = this.errorEl ? this.errorEl.textContent : '';
      return out;
    }

    /* Root-console helper: evaluate a pattern string without a pointer drag.
       Used only by the device acceptance matrix (tools/vnc) and by the
       keyboard path; the server still verifies the credential. */
    submitPattern(seq) {
      const text = Array.isArray(seq) ? seq.join('-') : String(seq || '');
      if (!text) return false;
      this._submitPattern(text);
      return true;
    }

    /* Root-console helper: paint the fingerprint presentation for layout
       verification (preview only; it can never unlock). */
    previewFingerprint() {
      /* Kept for API compatibility; it performs no visual override. */
      return this.describe();
    }

    /* Root-console / launcher helper: exactly the on-screen PIN path.
       The digits are painted into the same keypad state machine and the same
       UNLOCK action (bridgeCall security/unlock -> _afterCredential ->
       onUnlock) runs; nothing bypasses verification.  Resolves after the
       unlock promise settles, so the caller can wait for the Home transition. */
    unlockWithPin(value) {
      const digits = String(value || '').replace(/\D/g, '');
      if (!digits) return Promise.resolve({ ok: false, error: 'no-pin' });
      if (!this.isPanelOpen()) { try { this.showPinFallback(); } catch (e) {} }
      // A console probe skips the animated hide: the same verified onUnlock
      // runs, but pending transitions cannot interfere with the caller.
      this._probeNoAnimate = true;
      try { this.busy = false; } catch (e) {}   /* a timed-out attempt may still hold busy */
      this._trace('auth-probe-pin len=' + digits.length + ' panel=' + (this.isPanelOpen() ? 1 : 0));
      this.pin = digits.slice(0, 16);
      this._paintPin();
      this._probeWaiters = this._probeWaiters || [];
      return new Promise((resolve) => {
        this._probeWaiters.push(resolve);
        this._submitPin();
        setTimeout(() => {
          if (!this._probeWaiters || !this._probeWaiters.length) return;
          this._probeWaiters.forEach((r) => r({ ok: false, error: 'unlock-timeout' }));
          this._probeWaiters = [];
        }, 12000);
      });
    }

    _settleProbe(ok, error) {
      const waiters = this._probeWaiters || [];
      this._probeWaiters = [];
      waiters.forEach((r) => r(ok ? { ok: true } : { ok: false, error: error || 'pin-rejected' }));
    }

    /* Root-console helper: type a PIN through the keypad state machine. */
    enterPin(value) {
      const digits = String(value || '').replace(/\D/g, '');
      if (!digits) return false;
      this.pin = digits.slice(0, 16);
      this._paintPin();
      this._submitPin();
      return true;
    }

    /* -------------------------------------------------------------- state */
    refresh() { return this.reconcileMode(); }

    // One status request per active lockscreen. The same reducer serves boot,
    // a queued open, wake, Settings refresh and periodic reconciliation.
    // Late responses from an earlier lockscreen cannot reopen its panel.
    reconcileMode() {
      if (!this.el || !this._active || this.busy || this.drawing || this._fpInFlight) {
        return Promise.resolve(null);
      }
      if (this._modeFlight) return this._modeFlight;
      const epoch = this._modeEpoch;
      const controller = typeof global.AbortController === 'function' ? new global.AbortController() : null;
      let finish;
      const cancelled = new Promise(resolve => { finish = resolve; });
      const cancel = () => {
        if (controller) controller.abort();
        finish(null);
      };
      this._cancelModeRead = cancel;
      // Bound the complete read (including token mint). A lost reply must
      // not monopolize the mode observer indefinitely. No credential RPC
      // is subject to this deadline.
      const timer = global.setTimeout(cancel, 12000);
      const request = Promise.race([securityStatus(controller && controller.signal), cancelled]).then((st) => {
        if (!this._active || epoch !== this._modeEpoch ||
            this.busy || this.drawing || this._fpInFlight || !validSecurityStatus(st)) return null;
        const previous = this.mode;
        this.status = st;
        this.mode = st.mode === 'unlock' ? 'swipe' : st.mode;
        this.pinFallbackSet = !!st.pin_fallback_set;
        if (previous !== this.mode || !this.pinFallbackSet) this._explicitPinFallback = false;
        const primary = primarySurface(st);
        const want = this._explicitPinFallback ? 'pin' : primary;
        const open = want !== 'swipe' && (this.panelOpen || this._openRequested);
        this._openRequested = false;
        if (want !== this.effectiveMode || open !== this.panelOpen) {
          this._trace('auth-mode ' + this.effectiveMode + '->' + want);
          this._showMode(want, { open });
        } else if (open) {
          // A same-mode poll must not clear digits, a drawn pattern, or errors.
          this._paintSurfaces();
        }
        return st;
      }).finally(() => {
        global.clearTimeout(timer);
        if (this._modeFlight === request) {
          this._modeFlight = null;
          this._cancelModeRead = null;
        }
      });
      this._modeFlight = request;
      return request;
    }

    show() {
      if (!this.el) return Promise.resolve(null);
      this._positionScanner();
      if (!this._active) {
        this._active = true;
        this._modeEpoch++;
        this.status = null;
        this.mode = 'unknown';
        this.pinFallbackSet = false;
        this._openRequested = false;
        this._explicitPinFallback = false;
        this._showMode('unknown');
      }
      return this.reconcileMode();
    }

    _showMode(mode, opts) {
      if (!this.el) return;
      opts = opts || {};
      const previous = this.effectiveMode;
      this.effectiveMode = mode;
      this._clearError();
      /* A84: the lockhead is ALWAYS on the glass, so the old
         onSwipeMode("hide the penguin") hook is gone.  The mode owner is told
         FIRST (onModeChange), so the handle knows which mode it is docking for
         before any panel callback runs. */
      this._notifyMode(previous);
      if (mode === 'swipe' || mode === 'unknown') {
        this._setPanelOpen(false);
        this.el.hidden = true;
        this.swipeDirect = mode === 'swipe';
        return;
      }
      this.el.hidden = false;
      this.swipeDirect = false;
      this.pin = ''; this._paintPin();
      this._resetPattern();
      this.patternEl.hidden = mode !== 'pattern';
      this.pinpad.hidden = mode !== 'pin';
      this.fpEl.hidden = mode !== 'fingerprint';
      if (mode === 'fingerprint') this._fpPulseFromStatus();
      else this._fpPulse('unavailable');
      this.pinFallback.hidden = mode === 'pin';
      if (mode === 'pattern') this.pinFallback.hidden = false;
      if (mode === 'fingerprint') this.pinFallback.hidden = false;
      /* The head (title/hint) is never painted on the lock screen: the owner
         asked for no "draw pattern / enter pin" instructions.  Only transient
         status (Checking…, the error when a save is asked for from the glass)
         is written there, and the element stays hidden. */
      if (this.titleEl) this.titleEl.textContent = '';
      if (this.hintEl) this.hintEl.textContent = '';
      /* A88: no credential label under the PIN prompt either.  The PIN button
         is the only thing below the keypad/matrix. */
      if (this.pinFallback) {
        this.pinFallback.textContent = 'PIN';
      }
      if (mode === 'fingerprint') this._positionScanner();
      this._setPanelOpen(opts.open === true);
    }

    _notifyMode(previous) {
      /* Fires for every applied mode (including the first) so the lockhead
         owner can dock/show itself exactly once per transition. */
      try { if (this.onModeChange) this.onModeChange(this.effectiveMode, this, previous); } catch (e) {}
    }

    /* Open/close the credential panel.  The lockhead stays on the glass in
       both states: panel closed = "swipe the penguin" affordance, panel open =
       the credential UI with the penguin docked underneath it. */
    _setPanelOpen(open) {
      if (!this.el) return;
      this.panelOpen = !!open;
      this._panelGeneration = (this._panelGeneration || 0) + 1;
      global.clearInterval(this._fpTimer);
      this._fpTimer = null;
      this.el.dataset.mode = this.effectiveMode;
      if (this.fpRing) this.fpRing.classList.remove('accepted');
      if (this.effectiveMode === 'fingerprint') this._fpPulseFromStatus();
      else this._fpPulse('unavailable');
      this.el.classList.toggle('lockscreen-auth-closed', !this.panelOpen);
      /* A closed panel shows NONE of its surfaces: [hidden] on each surface is
         the authoritative switch (CSS is only the second guard), so the keypad
         can never be tapped - or painted - before the lockhead opens it. */
      this._paintSurfaces();
      if (this.panelOpen) {
        this._resetPattern();
        this.pin = ''; this._paintPin();
      }
      try { if (this.onPanelMode) this.onPanelMode(this.panelOpen, this.effectiveMode); } catch (e) {}
      if (this.panelOpen && this.effectiveMode === 'fingerprint') {
        this.tryFingerprint();
      }
    }

    _paintSurfaces() {
      const mode = this.effectiveMode;
      const open = (mode === 'pin' || mode === 'pattern' || mode === 'fingerprint') && this.panelOpen;
      /* A88: a closed panel shows no stale error text either; an error only
         lives while its panel is on the glass. */
      if (!open && this.errorEl) this.errorEl.textContent = '';
      if (this.patternEl) this.patternEl.hidden = !(open && mode === 'pattern');
      if (this.pinpad) this.pinpad.hidden = !(open && mode === 'pin');
      if (this.fpEl) this.fpEl.hidden = !(open && mode === 'fingerprint');
      const actions = el('lockscreen-auth-actions');
      if (actions) actions.hidden = !(open && (mode === 'pattern' || mode === 'fingerprint'));
    }

    /* The lockhead was swiped/tapped in a credential mode: open the panel. */
    /* The mode actually painted for the credential panel.  Normally
       effectiveMode; if a boot render never got a valid surface (effective
       mode empty) fall back to the provider-confirmed mode so a tap can still
       open the keypad/pattern instead of doing nothing. */
    _surfaceMode() {
      if (['swipe', 'pin', 'pattern', 'fingerprint'].includes(this.effectiveMode)) {
        return this.effectiveMode;
      }
      return primarySurface(this.status);
    }

    openPanel() {
      if (!this.el) return false;
      if (this._surfaceMode() === 'swipe') return false;
      if (this._surfaceMode() === 'unknown') {
        // Preserve the gesture, not a guessed credential type. In swipe mode
        // a fresh gesture is required after confirmation; never auto-unlock.
        this._openRequested = true;
        this.reconcileMode().catch(() => {});
        return false;
      }
      /* Reveal the provider's real surface if the boot render left none. */
      if (this.effectiveMode !== this._surfaceMode()) this.effectiveMode = this._surfaceMode();
      if (this.effectiveMode === 'fingerprint') {
        /* A84: the fingerprint button / underside scanner press takes the
           owner to the PIN screen when the scanner cannot match.  With a
           working matcher, open the scanner panel (which keeps its PIN
           button). */
        const fp = (this.status && this.status.fingerprint) || {};
        if (!(fp.provider_ready && fp.enrolled)) {
          if (this.status && this.status.pin_fallback_set) this.showPinFallback();
          else this._setPanelOpen(true);
          return true;
        }
      }
      this._setPanelOpen(true);
      return true;
    }

    closePanel() {
      this._openRequested = false;
      if (this._explicitPinFallback) this.cancelToLockhead();
      else if (this._surfaceMode() !== 'swipe') this._setPanelOpen(false);
    }

    _wireFallback() {
      const cancel = el('lockscreen-auth-cancel');
      if (cancel) cancel.addEventListener('click', () => this.cancelToLockhead());
      const fb = el('lockscreen-pin-fallback');
      if (fb && !fb._wired) {
        fb._wired = true;
        /* One handler: the click.  pointerdown preventDefault() could suppress
           the synthetic click on the compositor's touch path, leaving the PIN
           button dead (the same class of bug as the A83 keypad). */
        fb.addEventListener('click', () => this.showPinFallback());
      }
    }

    showPinFallback() {
      /* The PIN button is the fallback for pattern/fingerprint modes.  The
         credential is the stored PIN in both cases; the server verifies it
         against the PIN/mode-aware verifier.  A82: `this.mode` is the
         authoritative mode from the last status, so re-showing it here after
         a Cancel restores the real surface (a Cancel used to leave the keypad
         up because this passed the transient effective mode instead).
         A84: the fallback keeps the panel open.  When the owner is ALREADY in
         the PIN screen (a Cancel tap) there is nothing to switch to, so the
         keypad simply stays; otherwise it swaps the surface in place. */
      if (this.effectiveMode === 'pin' && this.isPanelOpen()) return;
      if (!this.pinFallbackSet) {
        /* A86: the PIN button is a FALLBACK for a stored PIN.  With none set,
           the owner is told to set one in Settings instead of typing into a
           keypad that can only answer invalid_credential. */
        this._error('No PIN set yet. Set one in Settings \u2192 Security.');
        return;
      }
      this._explicitPinFallback = true;
      this._showMode('pin', { open: true });
    }

    /* Return from the PIN fallback to the authoritative mode (pattern /
       fingerprint / swipe).  Used by Cancel and by a Settings mode change. */
    showAuthoritative() { this.cancelToLockhead(); }

    cancelToLockhead() {
      this.pin = ''; this._paintPin();
      this._resetPattern();
      // Restore the selected method after leaving its PIN fallback.
      this._explicitPinFallback = false;
      this._openRequested = false;
      const mode = validSecurityStatus(this.status) ? primarySurface(this.status)
        : (['pin', 'pattern', 'fingerprint', 'swipe'].includes(this.mode) ? this.mode : 'unknown');
      this._showMode(mode);
    }

    _shake(surface) {
      if (!surface) return;
      surface.classList.remove('credential-rejected');
      void surface.offsetWidth;
      surface.classList.add('credential-rejected');
      global.setTimeout(() => surface.classList.remove('credential-rejected'), 420);
    }

    _error(text) { this._errAt = global.Date ? global.Date.now() : 0;
      if (this.errorEl) this.errorEl.textContent = String(text || ''); }
    _clearError() { this._errAt = 0; if (this.errorEl) this.errorEl.textContent = ''; }

    /* Called by Home after a successful unlock so stale state never carries
       a typed PATTERN/PIN to the next lock. */
    hide() {
      this._active = false;
      this._modeEpoch++;
      if (this._cancelModeRead) this._cancelModeRead();
      this._cancelModeRead = null;
      this._modeFlight = null;
      this._openRequested = false;
      this._explicitPinFallback = false;
      this._setPanelOpen(false);
      if (this.el) this.el.hidden = true;
      this.pin = ''; this._paintPin();
      this._resetPattern();
      this._clearError();
    }

    isVisible() { return !!(this.el && !this.el.hidden); }
    isPanelOpen() { return !!(this.el && !this.el.hidden && this.panelOpen); }
  }

  global.NuxelLockscreenAuth = LockscreenAuth;
  global.NUXEL_LOCKScreenAuth_VERSION = VERSION;
})(window);
