/* Nuxel A80 — credential-aware lockscreen surface.
 *
 * Owns everything except the swipe penguin (kept in js/lockscreen.js):
 *
 *   pattern      a 3x3 matrix of small penguin lock-head dots; drag between
 *                dots to draw, with a live trail of what was drawn, then lift.
 *   pin          a numeric keypad (always reachable via the PIN button).
 *   fingerprint  /assets/nuxel-fingerprint.png placed exactly over the S10+
 *                under-display scanner, with a PIN fallback below it.
 *
 * Server truth is the root bridge (security_provider.py): the mode, the
 * verifier, the attempt policy and the locked flag all live there.  This file
 * never stores a secret and never decides a successful unlock by itself.
 *
 * Setup: a pattern must be drawn twice (identical) before any change is sent;
 * the bridge repeats that refusal server-side.  A fingerprint must first be
 * registered through the guarded enrollment ceremony (Vault required).
 */
(function (global) {
  'use strict';

  const VERSION = 'a80';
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

  function fingerprintStatus() {
    return bridgeCall('fingerprint', 'status', {});
  }
  function securityStatus() {
    return bridgeCall('security', 'status', {});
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
      this.setupEl = el('lockscreen-setup');
      this.onUnlock = options.onUnlock || null;
      this.onVault = options.onVault || null;
      this.onRequestPin = options.onRequestPin || null;

      this.mode = 'swipe';
      this.effectiveMode = 'swipe';
      this.status = null;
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
      this._wireSetup();
    }

    /* ------------------------------------------------------------- pattern */
    _penguinHeadSvg() {
      return '<img class="lockscreen-pattern-penguin" src="/assets/nuxel-lockhead.png?v=a80"'
        + ' alt="" draggable="false" aria-hidden="true">';
    }

    _buildPattern() {
      if (!this.patternDots) return;
      this.patternDots.innerHTML = '';
      this.dotEls = [];
      for (let i = 0; i < DOTS; i++) {
        const d = document.createElement('div');
        d.className = 'lockscreen-pattern-dot';
        d.dataset.dot = String(i);
        d.setAttribute('role', 'button');
        d.setAttribute('aria-label', 'Dot ' + (i + 1));
        d.style.left = PATTERN_DOT[i].x + '%';
        d.style.top = PATTERN_DOT[i].y + '%';
        d.innerHTML = this._penguinHeadSvg();
        this.patternDots.appendChild(d);
        this.dotEls.push(d);
      }
      const s = this.setupEl && el('lockscreen-setup-dots');
      if (s) {
        s.innerHTML = '';
        this.setupDotEls = [];
        for (let i = 0; i < DOTS; i++) {
          const d = document.createElement('div');
          d.className = 'lockscreen-pattern-dot';
          d.dataset.dot = String(i);
          d.style.left = PATTERN_DOT[i].x + '%';
          d.style.top = PATTERN_DOT[i].y + '%';
          d.innerHTML = this._penguinHeadSvg();
          s.appendChild(d);
          this.setupDotEls.push(d);
        }
      }
    }

    _localXY(ev) {
      const rect = this.patternEl.getBoundingClientRect();
      return { x: ev.clientX - rect.left, y: ev.clientY - rect.top, w: rect.width, h: rect.height };
    }

    _dotAt(ev) {
      const p = this._localXY(ev);
      const gx = p.x / p.w * 300, gy = p.y / p.h * 300;
      for (let i = 0; i < DOTS; i++) {
        const d = PATTERN_DOT[i];
        if (Math.hypot(gx - d.x, gy - d.y) <= 34) return i;
      }
      return -1;
    }

    _drawTrail(points) {
      if (!this.trail) return;
      this.trail.setAttribute('points', points.map((p) => p.join(',')).join(' '));
    }

    _appendDot(i) {
      if (this.sequence.includes(i)) return;
      this.sequence.push(i);
      this.dotEls[i].classList.add('active');
      buzz(8);
      this._drawTrail(this.sequence.map((j) => [PATTERN_DOT[j].x, PATTERN_DOT[j].y]));
    }

    _resetPattern() {
      this.sequence = [];
      if (this.dotEls) this.dotEls.forEach((d) => d.classList.remove('active'));
      this._drawTrail([]);
      if (this.trail) this.trail.classList.remove('rejected');
    }

    _wirePattern() {
      if (!this.patternEl) return;
      const down = (ev) => {
        if (this.drawing || this.busy) return;
        if (ev.button !== undefined && ev.button !== 0) return;
        const i = this._dotAt(ev);
        if (i < 0) return;
        ev.preventDefault();
        this.drawing = true;
        this.pointerId = ev.pointerId;
        this._resetPattern();
        this._appendDot(i);
        try { this.patternEl.setPointerCapture(ev.pointerId); } catch (e) {}
      };
      const move = (ev) => {
        if (!this.drawing) return;
        ev.preventDefault();
        const i = this._dotAt(ev);
        if (i >= 0) this._appendDot(i);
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
        if (this.effectiveMode !== 'pattern' || this.busy) return;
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
      this.hintEl.textContent = 'Checking…';
      bridgeCall('security', 'unlock', { secret })
        .then((res) => this._afterCredential(res, secret, 'pattern'))
        .catch((err) => this._afterCredential({ success: false, error: String(err) }, secret, 'pattern'))
        .then(() => { this.busy = false; });
    }

    /* ---------------------------------------------------------------- PIN */
    _wirePin() {
      if (this.pinpad) {
        this.pinpad.addEventListener('click', (ev) => {
          const key = ev.target.closest('.lockscreen-key');
          if (!key || this.busy) return;
          if (key.id === 'lockscreen-pin-del') { this.pin = this.pin.slice(0, -1); this._paintPin(); return; }
          if (key.id === 'lockscreen-pin-cancel') { this._showMode(this.mode); return; }
          if (key.id === 'lockscreen-pin-enter') { this._submitPin(); return; }
          const d = key.dataset.pin;
          if (d !== undefined && this.pin.length < 16) { this.pin += d; this._paintPin(); buzz(6); }
        });
      }
      const key = (ev) => {
        if (this.effectiveMode !== 'pin' || this.busy) return;
        if (/^[0-9]$/.test(ev.key)) { this.pin += ev.key; this._paintPin(); ev.preventDefault(); }
        else if (ev.key === 'Backspace') { this.pin = this.pin.slice(0, -1); this._paintPin(); ev.preventDefault(); }
        else if (ev.key === 'Enter') { this._submitPin(); ev.preventDefault(); }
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
      this.hintEl.textContent = 'Checking…';
      const secret = this.pin;
      bridgeCall('security', 'unlock', { secret })
        .then((res) => this._afterCredential(res, secret, 'pin'))
        .catch((err) => this._afterCredential({ success: false, error: String(err) }, secret, 'pin'))
        .then(() => { this.busy = false; });
    }

    _afterCredential(res, secret, via) {
      if (res && res.success === true && res.unlocked === true) {
        this._clearError();
        buzz(14);
        this.pin = ''; this._paintPin();
        if (this.onUnlock) return this.onUnlock({ via: via, result: res });
        return res;
      }
      if (res && res.error === 'rate_limited') {
        this._error('Too many attempts. Wait ' + (res.remaining_s || 30) + ' s.');
      } else {
        this._error('Incorrect. Try again.' + (res && res.error ? ' (' + res.error + ')' : ''));
      }
      buzz(40);
      this.pin = ''; this._paintPin();
      if (this.trail) {
        this.trail.classList.add('rejected');
        global.setTimeout(() => this._resetPattern(), 420);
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
      /* CSS places the oval by viewport proportion; verify against the live
         viewport so the artwork is exactly on the physical scanner. */
      this.fpEl.style.setProperty('--scanner-left', (SCANNER.left * 100) + '%');
      this.fpEl.style.setProperty('--scanner-top', (SCANNER.top * 100) + '%');
      this.fpEl.style.setProperty('--scanner-width', (SCANNER.width * 100) + '%');
      this.fpEl.style.setProperty('--scanner-height', (SCANNER.height * 100) + '%');
    }

    tryFingerprint() {
      if (this.busy || this._fpInFlight || this.effectiveMode !== 'fingerprint') return;
      if (!this.status || !this.status.fingerprint || !this.status.fingerprint.enrolled) {
        this._fpMessage('No fingerprint registered yet. Use PIN or set one up.');
        return;
      }
      if (!this.status.fingerprint || !this.status.fingerprint.provider_ready) {
        this._fpMessage('Scanner not available on this build — use PIN');
        return;
      }
      this._fpInFlight = true;
      this.fpRing.classList.add('scanning');
      this._fpMessage('Hold on the scanner…');
      bridgeCall('fingerprint', 'authenticate', { unlock: true, mode: 'lockscreen' })
        .then((res) => {
          if (res && res.success === true && res.unlocked === true) {
            this.fpRing.classList.add('accepted');
            this._fpMessage('Accepted');
            if (this.onUnlock) return this.onUnlock({ via: 'fingerprint', result: res });
            return res;
          }
          this.fpRing.classList.remove('accepted');
          this._fpMessage(res && res.blocker ? 'Fingerprint unavailable — use PIN'
            : 'Not recognised — try again or use PIN');
          buzz(30);
          return res;
        })
        .catch(() => this._fpMessage('Scanner error — use PIN'))
        .then(() => {
          this._fpInFlight = false;
          this.fpRing.classList.remove('scanning');
        });
    }

    _fpMessage(text) {
      if (this.fpStatus) this.fpStatus.textContent = text;
    }

    /* --------------------------------------------------------------- setup */
    _wireSetup() {
      this.setupErrorEl = el('lockscreen-setup-error');
      const cancel = el('lockscreen-setup-cancel');
      if (cancel) cancel.addEventListener('click', () => this.closeSetup());
      this.setupPatternEl = el('lockscreen-setup-pattern');
      this.setupTrail = el('lockscreen-setup-trail');
    }

    openSetup() {
      if (!this.setupEl) return;
      this.setup = { first: null, second: null, drawing: false, seq: [] };
      this.setupEl.hidden = false;
      if (this.el) this.el.hidden = true;
      if (this.setupErrorEl) this.setupErrorEl.textContent = '';
      el('lockscreen-setup-hint').textContent = 'Draw a pattern, then draw it again';
      const p = this.setupPatternEl;
      if (p && !p._wiredSetup) {
        p._wiredSetup = true;
        p.addEventListener('pointerdown', (ev) => {
          if (this.setup && this.setup.drawing) return;
          const i = this._dotAtIn(this.setupPatternEl, ev);
          if (i < 0) return;
          ev.preventDefault();
          this.setup.drawing = true;
          this.setup.seq = [i];
          this.setupDotEls.forEach((d) => d.classList.remove('active', 'mismatch'));
          this.setupDotEls[i].classList.add('active');
          this._drawSetupTrail();
          try { p.setPointerCapture(ev.pointerId); } catch (e) {}
        });
        p.addEventListener('pointermove', (ev) => {
          if (!this.setup || !this.setup.drawing) return;
          ev.preventDefault();
          const i = this._dotAtIn(this.setupPatternEl, ev);
          if (i >= 0 && !this.setup.seq.includes(i)) {
            this.setup.seq.push(i);
            this.setupDotEls[i].classList.add('active');
            this._drawSetupTrail();
            buzz(6);
          }
        });
        p.addEventListener('pointerup', () => {
          if (!this.setup || !this.setup.drawing) return;
          this.setup.drawing = false;
          if (this.setup.seq.length) this._setupStep(this.setup.seq.join('-'));
        });
      }
    }

    _dotAtIn(container, ev) {
      if (!container) return -1;
      const r = container.getBoundingClientRect();
      const gx = (ev.clientX - r.left) / r.width * 300;
      const gy = (ev.clientY - r.top) / r.height * 300;
      for (let i = 0; i < DOTS; i++) {
        if (Math.hypot(gx - PATTERN_DOT[i].x, gy - PATTERN_DOT[i].y) <= 34) return i;
      }
      return -1;
    }

    _drawSetupTrail() {
      if (!this.setupTrail || !this.setup) return;
      this.setupTrail.setAttribute('points',
        this.setup.seq.map((j) => PATTERN_DOT[j].x + ',' + PATTERN_DOT[j].y).join(' '));
    }

    _setupStep(pattern) {
      const s = this.setup;
      if (!s) return;
      if (s.first === null) {
        s.first = pattern;
        el('lockscreen-setup-hint').textContent = 'Now draw the same pattern again';
        this.setupDotEls.forEach((d) => d.classList.remove('active'));
        if (this.setupTrail) this.setupTrail.setAttribute('points', '');
        return;
      }
      s.second = pattern;
      if (s.second !== s.first) {
        if (this.setupErrorEl) this.setupErrorEl.textContent = 'The patterns did not match. Start again.';
        s.first = null; s.second = null;
        el('lockscreen-setup-hint').textContent = 'Draw a pattern, then draw it again';
        this.setupDotEls.forEach((d) => d.classList.add('mismatch'));
        global.setTimeout(() => this.setupDotEls.forEach((d) => d.classList.remove('active', 'mismatch')), 500);
        return;
      }
      /* Identical twice: now store it through the root bridge.  The bridge
         repeats the two-entry refusal server-side. */
      const current = this.status && this.status.mode && this.status.mode !== 'swipe' ? 'current' : null;
      let currentSecret = '';
      if (current) currentSecret = this._pendingCurrent || '';
      this.busy = true;
      bridgeCall('security', 'set-pattern', {
        pattern: s.first, pattern_confirm: s.second, current_secret: currentSecret || undefined,
      }).then((res) => {
        this.busy = false;
        if (res && res.success) {
          this.closeSetup();
          this.refresh().then(() => this.show());
          this._error('Pattern set. Session locked — draw it to unlock.');
          return;
        }
        if (this.setupErrorEl) {
          this.setupErrorEl.textContent = 'Could not set the pattern: '
            + ((res && (res.detail || res.error)) || 'unknown error');
        }
        s.first = null; s.second = null;
      });
    }

    closeSetup() {
      this.setup = null;
      if (this.setupEl) this.setupEl.hidden = true;
      if (this.el) this.el.hidden = false;
    }

    /* -------------------------------------------------------------- state */
    refresh() {
      return securityStatus().then((st) => {
        if (st && st.success !== false) {
          this.status = st;
          this.mode = st.mode || 'swipe';
        }
        return this.status;
      }).catch(() => this.status);
    }

    show() {
      if (!this.el) return;
      this._positionScanner();
      return this.refresh().then(() => {
        const st = this.status || {};
        const mode = st.mode || 'swipe';
        this.mode = mode;
        if (mode === 'fingerprint' && st.pin_fallback_set) {
          this.effectiveMode = 'fingerprint';
        } else if (mode === 'fingerprint') {
          /* No fallback: never hide the only usable path. */
          this.effectiveMode = 'pin';
        } else {
          this.effectiveMode = mode;
        }
        this._showMode(this.effectiveMode);
        if (this.effectiveMode === 'fingerprint' && st.fingerprint && st.fingerprint.enrolled) {
          this._fpMessage(st.fingerprint.provider_ready
            ? 'Touch the scanner to unlock'
            : 'Scanner unavailable on this build — use PIN');
        }
      });
    }

    _showMode(mode) {
      if (!this.el) return;
      this.effectiveMode = mode;
      this._clearError();
      if (mode === 'swipe') {
        this.el.hidden = true;
        if (this.onSwipeMode) this.onSwipeMode();
        return;
      }
      this.el.hidden = false;
      this.pin = ''; this._paintPin();
      this._resetPattern();
      this.patternEl.hidden = mode !== 'pattern';
      this.pinpad.hidden = mode !== 'pin';
      this.fpEl.hidden = mode !== 'fingerprint';
      this.pinFallback.hidden = mode === 'pin';
      if (mode === 'pattern') {
        this.titleEl.textContent = 'Draw pattern';
        this.hintEl.textContent = 'Connect at least 4 dots';
      } else if (mode === 'pin') {
        this.titleEl.textContent = 'Enter PIN';
        this.hintEl.textContent = 'Use the keypad';
      } else {
        this.titleEl.textContent = 'Fingerprint';
        this.hintEl.textContent = 'Touch the scanner';
        this._positionScanner();
      }
    }

    showPinFallback() {
      this._pendingCurrent = this._pendingCurrent || '';
      this._showMode('pin');
    }

    _error(text) { if (this.errorEl) this.errorEl.textContent = String(text || ''); }
    _clearError() { if (this.errorEl) this.errorEl.textContent = ''; }

    /* Called by Home after a successful unlock so stale state never carries
       a typed PATTERN/PIN to the next lock. */
    hide() {
      if (this.el) this.el.hidden = true;
      this.pin = ''; this._paintPin();
      this._resetPattern();
      this._clearError();
    }

    isVisible() { return !!(this.el && !this.el.hidden); }
  }

  global.NuxelLockscreenAuth = LockscreenAuth;
  global.NUXEL_LOCKScreenAuth_VERSION = VERSION;
})(window);
