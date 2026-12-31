// Nuxel Home - Main Application Controller
// Coordinates all components and handles global events

// PWNAGE-63000: relay a keyring-token request from the exact PWA iframe the
// launcher created to the native top-frame relay.  The WeakMap is keyed by the
// real event.source window, never by a value the iframe can supply.  The
// native relay holds the per-device secret in a top-frame-only closure and
// exchanges the request for a Bridge token for this app id.
const NuxelKeyringRelay = (function () {
    const frames = new WeakMap();
    const pending = new Map();
    const NONCE_RE = /^[A-Za-z0-9._-]{8,96}$/;
    function attach(frame, appId) {
        try { if (frame && frame.contentWindow) frames.set(frame.contentWindow, String(appId)); } catch (e) {}
    }
    try {
        window.addEventListener('message', function (event) {
            if (event.origin !== window.location.origin || !event.data) return;
            const data = event.data;
            if (data.type === 'nuxel-keyring-token-request') {
                const appId = frames.get(event.source);
                const nonce = String(data.nonce || '');
                if (!appId || !NONCE_RE.test(nonce)) return;
                pending.set(nonce, event.source);
                try {
                    window.postMessage({ type: 'nuxel-keyring-mint', app_id: appId, nonce: nonce },
                        window.location.origin);
                } catch (e) { pending.delete(nonce); }
                return;
            }
            if (event.source === window && data.type === 'nuxel-keyring-token') {
                const nonce = String(data.nonce || '');
                const source = pending.get(nonce);
                if (!source) return;
                pending.delete(nonce);
                try {
                    source.postMessage({ type: 'nuxel-keyring-token', nonce: nonce,
                        token: String(data.token || '') }, window.location.origin);
                } catch (e) { /* the frame is gone; the app will time out closed */ }
            }
        });
    } catch (e) { /* no DOM (offline tests) */ }
    return { attach: attach };
}());

// T1: full-glass sensor mirror for the Settings fingerprint enrollment flow.
// The Settings iframe owns credential entry, backend job state and Cancel;
// this layer positions the owner's fingerprint penguin on the physical QBT2000
// sensor above all launcher chrome.  It consumes only geometry/state events
// from the same-origin Settings frame and never advances progress itself.
const NuxelFpGlassOverlay = (function () {
    let active = false;
    let frameSource = null;
    function el(id) { return document.getElementById(id); }
    function applyGeometry(g) {
        const sensor = el('fp-glass-sensor');
        if (!sensor || !g) return;
        const vw = Math.max(1, window.innerWidth || document.documentElement.clientWidth || 720);
        const vh = Math.max(1, window.innerHeight || document.documentElement.clientHeight || 1520);
        const left = Number.isFinite(Number(g.left_fraction)) ? Number(g.left_fraction) : 0.5;
        const top = Number.isFinite(Number(g.top_fraction)) ? Number(g.top_fraction) : 0.88;
        const wf = Number.isFinite(Number(g.width_fraction)) ? Number(g.width_fraction) : 0.60;
        const hf = Number.isFinite(Number(g.height_fraction)) ? Number(g.height_fraction) : 0.20;
        const w = Math.max(1, Math.min(vw * wf, vw * 0.66));
        const h = Math.max(1, Math.min(vh * hf, 320));
        sensor.style.left = (left * 100).toFixed(4) + '%';
        sensor.style.top = (top * 100).toFixed(4) + '%';
        sensor.style.width = Math.round(w) + 'px';
        sensor.style.height = Math.round(h) + 'px';
        sensor.dataset.geometry = JSON.stringify({
            vw: vw, vh: vh, dpr: Number(window.devicePixelRatio || 1),
            left_fraction: left, top_fraction: top,
            width_fraction: wf, height_fraction: hf,
            center_x: left * vw, center_y: top * vh,
            panel_px: g.panel_px || { width: 1440, height: 3040 },
        });
    }
    function applyState(st) {
        const sensor = el('fp-glass-sensor');
        const step = el('fp-glass-step');
        const inst = el('fp-glass-instruction');
        const detail = el('fp-glass-detail');
        const term = el('fp-glass-terminal');
        const prog = el('fp-glass-progress');
        if (!sensor || !st) return;
        if (st.operation === 'recognition') {
            if (step) step.textContent = 'Verify fingerprint';
            if (inst) inst.textContent = st.message || 'Waiting for the scanner';
            if (detail) detail.textContent = 'Non-unlocking recognition';
            if (prog) prog.hidden = true;
            if (term) term.hidden = true;
            sensor.dataset.fpVisual = ['waiting', 'acquiring', 'processing', 'matched', 'rejected', 'cancelled', 'timeout'].includes(st.visual) ? st.visual : 'unavailable';
            sensor.dataset.fpVisible = document.hidden ? 'false' : 'true';
            return;
        }
        if (step) step.textContent = st.type === 'touch' ? 'Touch the scanner'
            : st.type === 'lift' ? 'Lift your finger'
            : st.type === 'success' ? 'Enrollment complete'
            : st.type === 'error' ? 'Enrollment stopped'
            : st.type === 'retry' ? 'Try again' : 'Secure sensor session';
        if (inst) inst.textContent = st.type === 'touch' ? 'Touch and hold the scanner'
            : st.type === 'lift' ? 'Lift your finger'
            : st.type === 'success' ? 'Fingerprint enrolled'
            : st.type === 'error' ? 'Enrollment not completed'
            : st.type === 'retry' ? 'Touch was not accepted'
            : (st.message || 'Secure sensor session');
        if (detail) detail.textContent = st.type === 'touch'
            ? 'Keep your finger on the physical QBT2000 sensor until instructed to lift.'
            : st.type === 'lift' ? 'The secure sensor accepted this touch. Lift and wait.'
            : st.type === 'success' ? 'The secure service confirmed a genuine enrollment.'
            : st.type === 'retry' ? (st.message || 'Lift and try again using the QBT2000 scanner.')
            : (st.message || 'Follow the physical QBT2000 scanner.');
        sensor.dataset.state = st.type === 'state' ? '' : (st.type || '');
        // Blue Pulse (presentation only): map the Settings-owned genuine
        // backend-derived event onto the .nuxel-fp-pulse visual lifecycle.
        // Never manufactures acquisition/contact/match locally.
        const fpVisual = st.type === 'touch' ? 'acquiring'
          : st.type === 'lift' ? 'processing'
          : st.type === 'success' ? 'matched'
          : st.type === 'error' ? 'rejected'
          : st.type === 'retry' ? 'rejected'
          : st.type === 'cancelled' ? 'cancelled'
          : st.type === 'timeout' ? 'timeout'
          : 'ready';
        sensor.dataset.fpVisual = fpVisual;
        sensor.dataset.fpVisible = 'true';
        if (term) {
            if (st.type === 'success') {
                term.hidden = false; term.className = 'fp-glass-terminal success';
                term.textContent = 'Fingerprint enrolled in secure storage. Production unlock remains disabled until separately qualified.';
            } else if (st.type === 'error') {
                term.hidden = false; term.className = 'fp-glass-terminal error';
                term.textContent = st.message || 'Enrollment did not complete. Your existing PIN is unchanged.';
            } else if (st.type === 'cancelled') {
                term.hidden = false; term.className = 'fp-glass-terminal';
                term.textContent = 'Enrollment cancelled. Nothing was enrolled.';
            } else {
                term.hidden = true; term.textContent = '';
            }
        }
        const p = st.progress;
        if (prog && Number.isFinite(Number(p)) && Number(p) >= 0 && Number(p) <= 100) {
            prog.hidden = false;
            const fill = el('fp-glass-progress-fill');
            if (fill) fill.style.width = Math.max(0, Math.min(100, Math.round(Number(p)))) + '%';
            const lbl = el('fp-glass-progress-label');
            if (lbl) lbl.textContent = Math.round(Number(p)) + '%';
        } else if (prog) {
            prog.hidden = true;
        }
    }
    function open() {
        const o = el('fp-glass-overlay');
        if (!o) return;
        active = true;
        o.hidden = false;
        document.documentElement.classList.add('fp-glass-locked');
        try { if (window.NuxelImmersive && window.NuxelImmersive.setImmersive) window.NuxelImmersive.setImmersive(true); } catch (e) {}
        try { if (window.nuxel && window.nuxel.setImmersive) window.nuxel.setImmersive(true); } catch (e) {}
    }
    function close() {
        const o = el('fp-glass-overlay');
        active = false;
        frameSource = null;
        if (o) o.hidden = true;
        const sensor = el('fp-glass-sensor');
        if (sensor) {
          try {
            sensor.dataset.state = '';
            sensor.dataset.fpVisual = 'unavailable';
            sensor.dataset.fpVisible = 'false';
          } catch (e) {}
        }
        document.documentElement.classList.remove('fp-glass-locked');
        // Returning to normal app chrome is a restartable launcher state.
        try { if (window.NuxelImmersive && window.NuxelImmersive.setImmersive) window.NuxelImmersive.setImmersive(false); } catch (e) {}
        try { if (window.nuxel && window.nuxel.setImmersive) window.nuxel.setImmersive(false); } catch (e) {}
    }
    function accepts(source) {
        // Only the registered foreground app iframe may drive the mirror.
        const session = window.nuxel && window.nuxel.appSession;
        if (!session || session.state !== 'ACTIVE' || !session.frame || !session.frame.contentWindow) return false;
        if (source !== session.frame.contentWindow) return false;
        try {
            const f = session.frame;
            if (f.hidden || f.__nuxelBackgrounded) return false;
            const ok = /\/nuxel-apps\/settings\//.test(f.src || '') || f.dataset.nuxelAppId === 'nuxel-settings';
            return ok;
        } catch (e) { return false; }
    }
    window.addEventListener('message', function (event) {
        if (event.origin !== window.location.origin || !event.data) return;
        const data = event.data;
        if (data.type === 'nuxel-fp-overlay') {
            if (!accepts(event.source)) return;
            frameSource = event.source;
            if (data.open) { open(); applyGeometry(data.geometry); }
            else close();
            return;
        }
        if (data.type === 'nuxel-fp-overlay-geometry') {
            if (!active || event.source !== frameSource) return;
            applyGeometry(data.geometry);
            return;
        }
        if (data.type === 'nuxel-fp-overlay-state') {
            if (!active || event.source !== frameSource) return;
            applyState(data.state || {});
        }
    });
    window.addEventListener('resize', function () {
        if (!active) return;
        try {
            const frame = window.nuxel && window.nuxel.appSession && window.nuxel.appSession.frame;
            if (frame && frame.contentWindow) {
                frame.contentWindow.postMessage({ type: 'nuxel-fp-overlay-redraw' }, window.location.origin);
            }
        } catch (e) {}
    });
    return { close: close, active: function () { return active; } };
}());

class NuxelHome {
    constructor() {
        this.initialized = false;
        this.components = {};
        this.appGeneration = 0;
        this.appSession = { state: 'CLOSED', app: null, frame: null };
        // A Home press backgrounds an app; it must not tear down its document.
        // Keep one surface per app id so Recents can resume the exact session.
        this.appSurfaces = new Map();
        this.sessions = window.NuxelAppSessions ? new window.NuxelAppSessions() : null;
        // Input de-duplication: the native nav dock can deliver a long-press
        // as back-long AND a release/click back for the same gesture, and the
        // nuxel:action event is registered on both window and document.  A
        // single physical action must resolve to a single logical action.
        this._lastAction = null;
        this._lastActionAt = 0;
        this._suppressBackUntil = 0;
        this._backBusy = false;
        this._backRequestId = 0;
        this._suspendNonce = 0;
        this._backApplyGeneration = 0;
        this._pwaBackStrikes = 0;
        this._fgInvisibleCount = 0;
        this._keyboardLikelyOpen = false;
        this._nativeKeyboardVisible = false;
        // v0.7.7-beta: every cold boot starts in portrait while the lockscreen
        // is up.  The previous orientation mode is remembered and restored only
        // after a successful unlock, so rotation becomes available again once
        // the owner is past the lockscreen.
        this._bootOrientationActive = false;
        this._bootOrientationPrevious = null;
        this._init();
    }

    _setAppState(state, app = this.appSession.app, frame = this.appSession.frame) {
        const allowed = ['CLOSED', 'LAUNCHING', 'ACTIVE', 'BACKGROUND', 'CLOSING', 'FAILED'];
        if (!allowed.includes(state)) throw new Error(`Invalid app lifecycle state: ${state}`);
        this.appSession = { state, app: app || null, frame: frame || null };
        document.body.dataset.appState = state;
        document.dispatchEvent(new CustomEvent('app:lifecycle', {
            detail: { state, appId: app && app.id ? app.id : null },
        }));
        // Native Home watchdog truth.  The host can read this even when the
        // WebProcess is saturated by a foreground app; if Home does not move
        // this out of ACTIVE within its bounded window, the host reloads a
        // clean Home instead of leaving an unresponsive surface on the glass.
        try {
            const host = window.NuxelHost;
            if (host && host.available && host.configSet) {
                host.configSet('launcher-app', JSON.stringify({
                    schema_version: 1,
                    state: state,
                    app_id: app && app.id ? app.id : null,
                    updated: Date.now(),
                })).catch(() => {});
            }
        } catch (e) {}
        this._inputTrace(`app:lifecycle id=${app && app.id || 'home'} state=${state}`);
    }

    /* Foreground visibility truth, independent of the ACTIVE string.  A PWA
       that is ACTIVE but whose iframe is hidden/backgrounded/zero-sized must
       never block the Applications drawer or hold the glass invisibly. */
    _foregroundSurfaceVisible() {
        const { app, frame, state } = this.appSession;
        if (state !== 'ACTIVE' || !app) return false;
        if (frame) {
            try {
                if (frame.__nuxelBackgrounded) return false;
                if (frame.getAttribute && frame.getAttribute('data-nuxel-backgrounded') === 'true') return false;
                if (frame.hidden) return false;
                const rect = frame.getBoundingClientRect();
                const vw = window.innerWidth || 360;
                const vh = window.innerHeight || 760;
                if (!rect || rect.width < 1 || rect.height < 1) return false;
                if (rect.right <= 0 || rect.bottom <= 0 || rect.left >= vw || rect.top >= vh) return false;
                const cs = window.getComputedStyle(frame);
                if (cs.display === 'none' || cs.visibility === 'hidden' || Number(cs.opacity) === 0) return false;
                const doc = frame.contentDocument;
                if (doc && doc.hidden) return false;
                return true;
            } catch (e) {
                // Cross-origin frames cannot be inspected; treat as visible so a
                // healthy foreign app is never destroyed by mistake.
                return true;
            }
        }
        // Native/flatpak apps own a separate Wayland surface that cannot be
        // inspected synchronously; the native Back reconciliation path is the
        // authority for those.
        return true;
    }

    isForegroundVisible() {
        return this._foregroundSurfaceVisible();
    }

    /* Bounded watchdog: an invisible foreground PWA is backgrounded within 1-2 s
       so holding Back to force-kill is never the only recovery. */
    _watchForegroundVisibility() {
        if (this._fgWatchdog) return;
        this._fgWatchdog = setInterval(() => {
            if (this.appSession.state !== 'ACTIVE' || !this.appSession.app || !this.appSession.frame) {
                this._fgInvisibleCount = 0;
                return;
            }
            if (this._foregroundSurfaceVisible()) {
                this._fgInvisibleCount = 0;
                return;
            }
            this._fgInvisibleCount++;
            this._inputTrace('foreground-visibility invisible count=' + this._fgInvisibleCount);
            if (this._fgInvisibleCount >= 2) {
                this._fgInvisibleCount = 0;
                this._backgroundForegroundApp();
                this.home();
                this._inputTrace('foreground-visibility watchdog recovered invisible app');
            }
        }, 1000);
    }

    _inputTrace(message) {
        try {
            const handler = window.webkit && window.webkit.messageHandlers.nuxelDiag;
            if (handler) handler.postMessage(`EVT ${message} ts=${Date.now()}`);
        } catch (e) { /* observation must never change input delivery */ }
    }

    _observeAppFrame(frame, app) {
        // The native host observes only the top document. App events do not
        // bubble out of an iframe: observe the same-origin document separately.
        // Record hit targets and lifecycle, never field values or entered text.
        try {
            const doc = frame.contentDocument;
            if (!doc || doc.__nuxelObserved) return;
            if (window.NuxelTouchKeyboard) window.NuxelTouchKeyboard.attach(doc);
            if (window.NuxelImmersive) window.NuxelImmersive.attach(doc);
            doc.__nuxelObserved = true;
            const editable = el => {
                try {
                    const tag = String((el && el.tagName) || '').toUpperCase();
                    return !!(el && (el.isContentEditable || tag === 'TEXTAREA' ||
                        (tag === 'INPUT' && !/^(button|checkbox|radio|submit|reset|file|range|color)$/i.test(String(el.type || 'text')))));
                } catch (e) { return false; }
            };
            doc.addEventListener('focusin', event => { if (editable(event.target)) this._keyboardLikelyOpen = true; }, { capture: true, passive: true });
            doc.addEventListener('focusout', () => {
                setTimeout(() => {
                    try { this._keyboardLikelyOpen = editable(doc.activeElement); } catch (e) { this._keyboardLikelyOpen = false; }
                }, 80);
            }, { capture: true, passive: true });
            doc.addEventListener('contextmenu', event => event.preventDefault());
            let lastMove = 0;
            const label = el => el && ((el.id || el.tagName || '').replace(/[^a-zA-Z0-9_.:-]/g, '').slice(0, 80)) || '-';
            ['pointerdown', 'pointerup', 'pointercancel', 'touchstart', 'touchmove', 'touchend', 'click', 'focusin', 'input'].forEach(kind => {
                doc.addEventListener(kind, event => {
                    if (kind === 'touchmove' && Date.now() - lastMove < 250) return;
                    if (kind === 'touchmove') lastMove = Date.now();
                    const point = event.changedTouches && event.changedTouches[0] || event;
                    const x = Number.isFinite(point.clientX) ? Math.round(point.clientX) : -1;
                    const y = Number.isFinite(point.clientY) ? Math.round(point.clientY) : -1;
                    const hit = x >= 0 && y >= 0 ? doc.elementFromPoint(x, y) : null;
                    const path = event.composedPath ? event.composedPath().slice(0, 5).map(label).join(':') : label(event.target);
                    this._inputTrace(`${kind} app=${app.id} x=${x} y=${y} id=${label(event.target)} hit=${label(hit)} path=${path} trusted=${event.isTrusted ? 1 : 0} state=${this.appSession.state}`);
                }, { passive: true, capture: true });
            });
        } catch (e) { /* cross-origin applications are deliberately not inspected */ }
    }

    _removeAppSurface(appId = null) {
        const ids = appId ? [appId] : Array.from(this.appSurfaces.keys());
        for (const id of ids) {
            const surface = this.appSurfaces.get(id);
            if (!surface) continue;
            try { if (surface.frame && surface.frame.contentWindow) surface.frame.contentWindow.stop(); } catch (e) {}
            [surface.frame, surface.bar, surface.status].forEach(el => {
                if (!el) return;
                try { el.remove(); } catch (e) {}
            });
            this.appSurfaces.delete(id);
        }
        this._sweepOrphanSurfaces();
        try {
            if (document.exitPointerLock) document.exitPointerLock();
            if (document.activeElement && document.activeElement.blur) document.activeElement.blur();
        } catch (e) {}
    }

    /* PWNAGE-94000: .pwa-frame is created with an INLINE `display:block
       !important`.  An author stylesheet can never override an inline
       !important declaration, so the old `hidden`/attribute CSS hide left a
       backgrounded frame painted over Home and still hit-testable.  Hide/show
       must write the same inline declaration. */
    _setSurfaceDisplay(el, visible) {
        if (!el) return;
        try {
            if (el.style) {
                el.style.setProperty('display', visible ? 'block' : 'none', 'important');
                el.style.setProperty('visibility', visible ? 'visible' : 'hidden', 'important');
                el.style.setProperty('pointer-events', visible ? 'auto' : 'none', 'important');
            }
            el.hidden = !visible;
        } catch (e) {}
    }

    /* A stale node that lost its Map entry is still a full-screen iframe and
       can keep an invisible modal/input layer alive.  Remove only nodes that
       are no longer owned by a live background session; removing every
       surface here would silently destroy every tab in Recents. */
    _sweepOrphanSurfaces() {
        try {
            const live = new Set();
            this.appSurfaces.forEach(surface => {
                [surface.frame, surface.bar, surface.status].forEach(el => { if (el) live.add(el); });
            });
            document.querySelectorAll('.pwa-frame,.pwa-app-status,.pwa-app-bar').forEach(el => {
                if (!live.has(el)) el.remove();
            });
        } catch (e) {}
    }

    _closeAppSurface(reason) {
        const app = this.appSession.app;
        const appId = app && app.id;
        this.appGeneration++;
        if (app && app.id === 'org.nuxel.Terminal' &&
            !this.appSession.frame && window.NuxelHost && window.NuxelHost.available) {
            Promise.resolve(window.NuxelHost.action('close-terminal')).catch(error => {
                console.error('[Nuxel] Terminal close failed:', error);
            });
        }
        // Keyboard/IME focus, pointer grabs and transient overlays belong to the
        // closing app.  Release them before the compositor is asked to repaint.
        try { this._dismissKeyboard(); } catch (e) {}
        if (this.appSession.state !== 'CLOSED') this._setAppState('CLOSING', app, this.appSession.frame);
        this._removeAppSurface(appId || null);
        ['#nuxel-power-menu'].forEach(sel => {
            try { document.querySelectorAll(sel).forEach(el => el.remove()); } catch (e) {}
        });
        this._setAppState('CLOSED', null, null);
        this._nativeKeyboardVisible = false;
        this._keyboardLikelyOpen = false;
        if (this.sessions) {
            if (appId) this.sessions.close(appId);
            else this.sessions.home();
        }
        try {
            window.dispatchEvent(new CustomEvent('nuxel:app-closed', {
                detail: { appId: appId || null, reason: reason || 'close' },
            }));
        } catch (e) {}
        try {
            if (window.NuxelZoomPolicy && window.NuxelZoomPolicy.reset) window.NuxelZoomPolicy.reset(window);
        } catch (e) {}
        try {
            const host = window.NuxelHost;
            if (host && host.available && typeof host.action === 'function') {
                Promise.resolve(host.action('after-app-close')).catch(() => {});
            }
        } catch (e) {}
        this._inputTrace(`app:closed id=${appId || 'none'} reason=${reason || 'close'}`);
    }

    _notifyAppFrame(type, reason) {
        const frame = this.appSession.frame;
        if (!frame || !frame.contentWindow) return;
        try {
            frame.contentWindow.postMessage({ type, reason: reason || type }, window.location.origin);
        } catch (e) { /* a cross-origin or torn-down frame is ignored */ }
    }

    _retireCameraPreviewAfterSuspend(app, frame) {
        // WebKit can keep the multipart preview request alive after the iframe
        // clears its image URL.  Home owns this background event, but the
        // iframe must first process nuxel:suspend (suspended=true / stopStream)
        // or a stale policy tick could re-attach the preview after the helper
        // was retired.  The Camera Web app acknowledges suspend with a nonce;
        // retire only after the ack (bounded), then kill the MJPEG helper.
        if (!app || app.id !== 'org.nuxel.CameraPWA') return;
        const retire = () => {
            this._httpBridge('POST', '/api/v1/camera/live/retire-home',
                { app_id: 'org.nuxel.Home' }, 4000).then(result => {
                if (!result || result.success !== true)
                    this._inputTrace('camera-preview-retire failed');
            });
        };
        const win = frame && frame.contentWindow;
        if (!win || typeof win.postMessage !== 'function') { retire(); return; }
        const nonce = 's' + (++this._suspendNonce);
        let settled = false;
        const finish = () => {
            if (settled) return;
            settled = true;
            window.removeEventListener('message', onMessage, true);
            retire();
        };
        const onMessage = (event) => {
            if (event.source !== win || event.origin !== window.location.origin) return;
            const doc = event.data;
            if (!doc || doc.type !== 'nuxel:suspend-ack' || doc.nonce !== nonce) return;
            finish();
        };
        window.addEventListener('message', onMessage, true);
        try {
            win.postMessage({ type: 'nuxel:suspend', reason: 'background', nonce: nonce },
                window.location.origin);
        } catch (e) { finish(); return; }
        setTimeout(finish, 800);
    }

    _backgroundForegroundApp(replacing = false) {
        const { app, frame } = this.appSession;
        if (!app || this.appSession.state === 'CLOSED') return false;
        // A new foreground intent invalidates callbacks from the app being
        // backgrounded (a slow launch acknowledgement must not steal ACTIVE).
        this.appGeneration++;
        // Tell a same-origin app to suspend its runtime before the surface is
        // removed from hit-testing.  Doom uses this to pause the WASM loop;
        // document.visibilitychange alone was not delivered while the parent
        // lockscreen covered a still-ACTIVE iframe (measured 136% CPU).
        this._notifyAppFrame('nuxel:suspend', 'background');
        // The enrollment mirror belongs to the foreground Settings session.
        // Once that session is backgrounded or replaced it must never stay
        // painted on the glass: close it here so Home can never be trapped.
        try { NuxelFpGlassOverlay.close(); } catch (e) {}
        this._retireCameraPreviewAfterSuspend(app, frame);
        // A native application owns a separate top-level Wayland surface, not a
        // DOM iframe.  Home/lock must only MINIMIZE it: calling
        // _closeAppSurface() retired the launcher session (and a Terminal PTY)
        // even though the owner merely pressed Power or Home.  Keep the process
        // and its session alive so it is still running after unlock and the
        // same window can be resumed instead of spawning a second copy.
        if (!frame) {
            // When another app is taking the glass, retire Terminal's native
            // GTK/WebKit window instead of merely minimizing it: a top-level
            // Wayland surface would otherwise stay above the launcher/PWA
            // frame.  Home, lock and recents pass replacing=false and must
            // preserve the running Terminal PTY.
            if (replacing && app.id === 'org.nuxel.Terminal' &&
                window.NuxelHost && window.NuxelHost.available) {
                Promise.resolve(window.NuxelHost.action('close-terminal')).catch(error => {
                    console.error('[Nuxel] Terminal close failed:', error);
                });
            }
            this._setAppState('BACKGROUND', app, null);
            if (this.sessions && app) this.sessions.home();
            // PWNAGE-93000: one authoritative Home request.  The previous path
            // posted /apps/home here AND again from home(), racing two
            // minimize/raise sequences.  Only a replacing transition (another
            // app is taking the glass) needs an early minimize; ordinary
            // Back/Home/lock transitions let home()/the lock watcher own it.
            if (replacing) {
                this._httpBridge('POST', '/api/v1/apps/home', { app_id: 'org.nuxel.Home' }, 4000);
            }
            this._inputTrace(`app:backgrounded id=${app.id} native=1 preserved=1`);
            return true;
        }
        const surface = this.appSurfaces.get(app.id);
        const owned = surface ? [surface.frame, surface.bar, surface.status] : [frame];
        owned.forEach(el => this._setSurfaceDisplay(el, false));
        // Returning to the launcher always restores the ordinary chrome.  A
        // fullscreen game must not leave the top bar or the nav strip hidden.
        if (window.NuxelImmersive) window.NuxelImmersive.reset();
        this._setNavDock(true);
        // Remember the user's intent for an app that is still loading.  Its
        // load handler must not flip an intentionally backgrounded surface back
        // to ACTIVE and paint over Home.  The data attribute is the CSS hook:
        // .pwa-frame carries an author-level `display: block !important`, so
        // the boolean `hidden` property alone cannot win against it.  Setting
        // both is what actually removes the app iframe from the glass and from
        // hit-testing before Home's dock is shown.
        frame.__nuxelBackgrounded = true;
        if (typeof frame.setAttribute === 'function') frame.setAttribute('data-nuxel-backgrounded', 'true');
        this._setAppState('BACKGROUND', app, frame);
        if (this.sessions && app) this.sessions.home();
        try {
            const host = window.NuxelHost;
            if (host && host.available && typeof host.action === 'function') {
                Promise.resolve(host.action('force-redraw')).catch(() => {});
            }
        } catch (e) {}
        return true;
    }

    // OPERATION XXXVIII A73/27000: open Nuxel Settings on a named tab
    // (Quick Settings Location long-press).  Launches or resumes the Settings
    // surface then posts the tab selection to its frame; the Settings PWA
    // selects the tab exactly as if the user clicked it.
    openSettingsTab(tab) {
        const app = (window.appRegistry && window.appRegistry.getApp)
            ? window.appRegistry.getApp('nuxel-settings') : null;
        if (!app) return false;
        const deliver = () => {
            const surface = this.appSurfaces.get(app.id);
            const target = surface && surface.frame;
            if (!target || !target.contentWindow) return false;
            try {
                target.contentWindow.postMessage({ type: 'nuxel:open-settings-tab', tab: tab || 'location' },
                                                 window.location.origin);
                return true;
            } catch (e) { return false; }
        };
        const existing = this.appSurfaces.get(app.id);
        if (existing && existing.frame) {
            this._resumeApp(app);
            deliver();
            return true;
        }
        try { window.appRegistry.launchApp(app.id); } catch (e) { return false; }
        let tries = 0;
        const timer = setInterval(() => {
            if (deliver() || ++tries > 60) clearInterval(timer);
        }, 100);
        return true;
    }

    _resumeApp(app) {
        const surface = app && this.appSurfaces.get(app.id);
        if (!surface) return false;
        if (this.appSession.app && this.appSession.app.id !== app.id) this._backgroundForegroundApp(true);
        [surface.frame, surface.bar, surface.status].forEach(el => this._setSurfaceDisplay(el, true));
        this._sweepOrphanSurfaces();
        // A PWA owns the glass: its triple buttons start hidden and the bottom
        // edge gesture reveals them.  Native apps still use their own dock.
        this._setNavDock(false);
        if (surface.frame) {
            try { this._installPwaHistoryProbe(surface.frame); } catch (e) {}
            surface.frame.__nuxelBackgrounded = false;
            if (typeof surface.frame.removeAttribute === 'function') surface.frame.removeAttribute('data-nuxel-backgrounded');
            this._observeAppFrame(surface.frame, app);
        }
        this._setAppState('ACTIVE', app, surface.frame);
        // The surface is visible again; let the app resume a paused runtime.
        this._notifyAppFrame('nuxel:resume', 'resume');
        // A game or any app may gain focus without owning an editable field.
        // Never let a stale IME surface ride along with the app launch.
        this._dismissKeyboard();
        if (this.sessions) this.sessions.activate(app.id);
        return true;
    }

    async _init() {
        console.log('[Nuxel] Initializing Nuxel Home...');

        // Initialize all components
        this.components = {
            bridge: bridge,
            statusBar: window.statusBar,
            launcher: window.launcher,
            search: window.search || null,
            recents: null,
            qs: window.qs || null,
        };
        // The native host publishes the actual OSK visibility, including for
        // native toplevels and frames this controller cannot inspect directly.
        // Back's first precedence rule therefore remains truthful everywhere.
        try {
            if (window.NuxelHost && typeof window.NuxelHost.onEvent === 'function') {
                window.NuxelHost.onEvent((name, detail) => {
                    if (name !== 'keyboard-visible' || !detail) return;
                    this._nativeKeyboardVisible = detail.visible === true ||
                        detail.visible === 1 || detail.visible === '1';
                    if (this._nativeKeyboardVisible) this._keyboardLikelyOpen = true;
                });
            }
        } catch (e) {}

        // Bind global events
        this._bindGlobalEvents();

        // A45 Penguin lockscreen + boot lock + display-off re-lock.
        try {
            document.addEventListener('nuxel:security-mode-changed', () => {
                this.refreshLockscreenAuth();
            });
            window.addEventListener('message', (ev) => {
                try {
                    if (ev.origin !== window.location.origin) return;
                    if (ev.data && ev.data.type === 'nuxel-security-mode-changed') {
                        this.refreshLockscreenAuth();
                    }
                } catch (e) { /* observation only */ }
            });
        } catch (e) { /* observation only */ }
        this._initLockscreen();

        this.initialized = true;
        console.log('[Nuxel] Nuxel Home initialized');

        // PWNAGE-45000: the canonical registry file is authoritative.  Merge it
        // after first paint so NuxTore-installed local apps appear without a
        // reboot and static fallback entries cannot drift from the device.
        try {
            if (window.appRegistry && window.appRegistry.refreshFromBridge) {
                window.appRegistry.refreshFromBridge();
                if (window.appRegistry.startBridgeWatch) window.appRegistry.startBridgeWatch(30000);
            }
        } catch (e) { /* first paint must not depend on the bridge */ }

        // Boot animation splash: fade out once the app is ready (see below)
        this._finishBootSplash();

        // App navigation must work even while an optional backend or service
        // worker is unavailable. Neither request owns the splash or input.
        this._registerServiceWorker();
        this._requestCoreCapabilities().catch(error => {
            console.warn('[Nuxel] Core capabilities unavailable:', error);
        });
        this._warmLauncherChrome();
    }

    /* Optional launcher prewarm must never steal a frame from real input.
       Build the hidden drawer once, decode one image per genuine idle slice,
       and never force synchronous layout or reveal hidden surfaces. */
    _warmLauncherChrome() {
        if (typeof window.requestIdleCallback !== 'function') return;
        const interacting = () => {
            const launcher = window.launcher;
            return !launcher || launcher.drawerOpen || launcher.isDragging ||
                launcher.pressedPointer != null ||
                document.body.classList.contains('lockscreen-active') ||
                document.body.classList.contains('display-off') ||
                document.visibilityState !== 'visible' ||
                (this.appSession && ['ACTIVE', 'LAUNCHING', 'CLOSING'].includes(this.appSession.state));
        };
        // No idle timeout: a forced deadline turns optional work into jank.
        window.requestIdleCallback((deadline) => {
            if (interacting() || deadline.timeRemaining() < 5) return;
            const launcher = window.launcher;
            if (launcher._renderDrawerApps) launcher._renderDrawerApps();
            const roots = ['app-list', 'dock', 'drawer-list'].map(id => document.getElementById(id));
            const images = roots.flatMap(root => root ? Array.from(root.querySelectorAll('img')) : []);
            const next = (idle) => {
                if (interacting()) return;
                if (idle.timeRemaining() < 5) {
                    window.requestIdleCallback(next);
                    return;
                }
                const img = images.shift();
                if (!img) return;
                const schedule = () => window.requestIdleCallback(next);
                if (!img.isConnected || typeof img.decode !== 'function') { schedule(); return; }
                try { Promise.resolve(img.decode()).then(schedule, schedule); }
                catch (_) { schedule(); }
            };
            window.requestIdleCallback(next);
        });
    }

    _finishBootSplash() {
        // PWNAGE-90000: an ordinary owner-requested launcher reload is NOT a
        // boot.  It must never replay the boot animation,
        // power-menu overlay or the dark-blue splash rectangle.  reloadLauncher
        // leaves a one-shot sessionStorage marker for exactly this transition.
        let launcherReload = false;
        try {
            launcherReload = !!window.sessionStorage.getItem('nuxel:launcher-reload');
            if (launcherReload) window.sessionStorage.removeItem('nuxel:launcher-reload');
        } catch (e) {}
        if (launcherReload) {
            const splash = document.getElementById('boot-splash');
            if (splash && splash.parentNode) splash.parentNode.removeChild(splash);

            document.querySelectorAll('.nuxel-reboot-overlay, #nuxel-reboot-overlay, .toast').forEach((el) => {
                try { el.remove(); } catch (e) {}
            });
            try { document.documentElement.classList.remove('nuxel-boot-os'); } catch (e) {}

            document.body.classList.add('ready');
            this._inputTrace('reload:clean-document-first-frame');
            return;
        }
        // The nuxel-boot-animation.mp4 plays as a fullscreen splash while the
        // app boots. Fade it out once the app is initialized AND the animation
        // has had a chance to play (full playthrough or ~3s minimum), so the
        // animation is actually seen without delaying the UI. Safety timeout
        // guarantees the splash can never outlive 12s.
        const hide = () => document.body.classList.add('ready');

        // BOOT-ANIMATION OWNERSHIP (?boot=os).
        // On the S10+ the OS has already played the authoritative boot animation
        // from the initramfs before this document exists, so a second fullscreen
        // animation here would (a) show the animation twice and (b) put an
        // opaque, pointer-events:auto element above the launcher for up to 12 s.
        // In that launch mode the splash is REMOVED from the DOM (not merely
        // faded), so it can neither flash over the launcher nor intercept a
        // touch. The VM/desktop launch has no such parameter and is unchanged.
        try {
            if (new URLSearchParams(window.location.search).get('boot') === 'os') {
                const splash = document.getElementById('boot-splash');
                if (splash && splash.parentNode) splash.parentNode.removeChild(splash);
                hide();

                return;
            }
        } catch (e) { /* URLSearchParams unavailable: fall through to normal path */ }

        const video = document.getElementById('boot-splash-video');
        if (!video || window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
            hide();
            return;
        }
        const started = Date.now();
        let minPlayed = false;
        const maybeHide = () => {
            if (minPlayed && Date.now() - started >= 3000) {
                hide();
            }
        };
        video.addEventListener('ended', () => { minPlayed = true; maybeHide(); });
        video.addEventListener('timeupdate', () => {
            if (video.currentTime >= 3) { minPlayed = true; maybeHide(); }
        });
        video.addEventListener('error', hide);
        setTimeout(hide, 12000);
    }

    async _registerServiceWorker() {
        if ('serviceWorker' in navigator) {
            try {
                const registration = await navigator.serviceWorker.register('/pwa/nuxel-home/sw.js', {
                    // Scope must be within the SW script directory (/pwa/nuxel-home/).
                    // '/', the previous value, is rejected by browsers (SecurityError:
                    // scope not under max allowed scope) so the worker never installed.
                    scope: '/pwa/nuxel-home/',
                });
                console.log('[Nuxel] Service worker registered:', registration.scope);

                // Handle service worker updates
                registration.addEventListener('updatefound', () => {
                    const newWorker = registration.installing;
                    newWorker.addEventListener('statechange', () => {
                        if (newWorker.state === 'installed' && navigator.serviceWorker.controller) {
                            // New version available
                            this._showUpdateNotification();
                        }
                    });
                });

                // Listen for messages from service worker
                navigator.serviceWorker.addEventListener('message', (event) => {
                    this._handleServiceWorkerMessage(event.data);
                });

            } catch (e) {
                console.warn('[Nuxel] Service worker registration failed:', e);
            }
        } else {
            console.warn('[Nuxel] Service workers not supported');
        }
    }

    async _requestCoreCapabilities() {
        const coreCapabilities = ['phone:status', 'notifications:receive'];
        for (const cap of coreCapabilities) {
            await bridge.requestCapability(cap);
        }
    }

    _bindGlobalEvents() {
        const topEditable = el => {
            try {
                const tag = String((el && el.tagName) || '').toUpperCase();
                return !!(el && (el.isContentEditable || tag === 'TEXTAREA' ||
                    (tag === 'INPUT' && !/^(button|checkbox|radio|submit|reset|file|range|color)$/i.test(String(el.type || 'text')))));
            } catch (e) { return false; }
        };
        document.addEventListener('focusin', e => { if (topEditable(e.target)) this._keyboardLikelyOpen = true; }, { capture: true, passive: true });
        document.addEventListener('focusout', () => {
            setTimeout(() => { this._keyboardLikelyOpen = topEditable(document.activeElement); }, 80);
        }, { capture: true, passive: true });

        // Handle incoming calls
        document.addEventListener('call:incoming', (event) => {
            this._showIncomingCall(event.detail);
        });

        // Handle app launch events from search or recents
        document.addEventListener('app:launch', (event) => {
            console.log(`[Nuxel] Launching app: ${event.detail.app.name}`);
            // A69-13: dismiss launcher chrome (app drawer, search, recents,
            // folder sheet, edit mode) BEFORE the app surface is created, so the
            // chosen app can never be raised behind the Applications drawer.
            this._dismissLauncherChrome();
        });

        // Handle PWA open events
        document.addEventListener('pwa:open', (event) => {
            const { app, url } = event.detail;
            this._openPwa(app, url);
        });

        // Deep link into a Settings tab (Quick Settings Location long-press).
        document.addEventListener('nuxel:open-settings-tab', (event) => {
            if (event && event.detail && event.detail.tab) this.openSettingsTab(event.detail.tab);
        });

        // Handle native launch events
        document.addEventListener('native:launch', (event) => {
            const { app, url } = event.detail;
            this._launchNative(app, url);
        });

        // A32 — logical actions from the Nuxel hardware buttons / host API.
        // The button manager and the Settings app never poke the DOM directly:
        // they emit the same logical action, which is resolved here.
        // A34 TOUCHDOWN: nuxel-pwa-host delivers host actions with
        // `window.dispatchEvent(new CustomEvent('nuxel:action', ...))`.  An
        // event dispatched on window does NOT bubble down to document, so the
        // document-only listener here never saw the host's `home` / `search` /
        // `settings` actions (measured: launch Mail, then host `action home`
        // left the Mail iframe on the glass).  Listen on both targets; the same
        // handler is idempotent.
        const onNuxelAction = (event) => {
            const action = event.detail && event.detail.action;
            console.log('[Nuxel] logical action:', action);
            if (!action) return;
            this._inputTrace('nav:action ' + action + ' locked=' + (this._isLocked() ? 1 : 0));
            const _now = Date.now();
            // Coalesce the same logical action that arrives twice from the two
            // registered targets or from the nav dock's pointerup + click.  The
            // window is far shorter than any deliberate double-press.
            if (action === this._lastAction && _now - this._lastActionAt < 250) {
                this._inputTrace('nav:dedupe action=' + action);
                return;
            }
            this._lastAction = action;
            this._lastActionAt = _now;
            // A long-press Back terminates the foreground app; the nav dock's
            // release then emits a short Back for the same gesture.  Swallow it
            // so one held Back never also performs a second navigation.
            if (action === 'back' && _now < this._suppressBackUntil) {
                this._inputTrace('nav:suppress-back-after-long');
                return;
            }
            if (action === 'lock') { this._lock('host'); return; }
            if (action === 'unlock') {
                if (this._isLocked()) {
                    // PWNAGE-52000: a host/dock unlock must pass the SAME
                    // authoritative credential check as the penguin gesture.
                    // Otherwise the visible overlay hid while
                    // /run/nuxel/security/lock-state.json stayed locked, and
                    // the native dock correctly refused to map.
                    // A85: a host/dock unlock is a user gesture too, but it
                    // carries no credential.  direct:true lets the gate
                    // release a SWIPE lock; on a PIN/pattern/fingerprint lock
                    // the provider refuses (invalid_credential) and the
                    // overlay keeps its credential surface.
                    const verify = (window.NuxelSecurityLock && window.NuxelSecurityLock.verifyUnlock)
                        ? Promise.resolve(window.NuxelSecurityLock.verifyUnlock({ direct: true }))
                        : Promise.resolve({ ok: true, legacy: true });
                    verify.then((v) => {
                        if (v && v.ok === true) this._unlock('host-verified');
                        else this._inputTrace('unlock:host-rejected ' + ((v && (v.error || v.detail)) || 'unknown'));
                    }).catch((e) => this._inputTrace('unlock:host-error ' + (e && e.message ? e.message : e)));
                    return;
                }
                // A45 pwa-host bug: the native nav dock's long-press Back
                // ("back-long") is dispatched as "unlock" (its js_action map
                // never added a back-long entry).  A session that is already
                // unlocked can only receive that misrouted long-press, so honour
                // the owner's real intent: terminate ONLY the foreground app.
                this.terminateForeground();
                return;
            }
            if (this._isLocked()) {
                // The local lockscreen is only a cache.  If a host/dock action
                // arrives while it still says locked, reconcile with the
                // authoritative security provider and replay the action ONLY
                // after the provider confirms unlocked.  A real lock returns
                // true and nothing is replayed.
                this._inputTrace('nav:locked-reconcile action=' + action);
                if (this._reconcileLockThenRetry(() => {
                    this._lastAction = null;
                    try { window.dispatchEvent(new CustomEvent('nuxel:action', { detail: { action } })); } catch (e) {}
                })) return;
                return;
            }
            if (action === 'home') this.home();
            else if (action === 'quick-settings') this.openQuickSettings();
            else if (action === 'quick-settings-close') this.closeQuickSettings();
            else if (action === 'back') this.back();
            else if (action === 'back-long' || action === 'terminate') this.terminateForeground();
            else if (action === 'forward') this.forward();
            else if (action === 'stop') this.stopLoading();
            else if (action === 'reload-launcher') this.reloadLauncher();
            else if (action === 'recents') this.recentsToggle();
            else if (action === 'all-apps') {
                this._dismissLauncherChrome();
                if (window.launcher) window.launcher.openDrawer();
            }
            else if (action === 'notifications-panel') {
                // The notification indicator now lives in the extended Quick
                // Settings reminder list, below every control/status row.
                // `openQuickSettings()` only reaches level 2 (tiles); the
                // notification list is level 3, so extend explicitly.
                this._dismissLauncherChrome();
                if (window.NuxelImmersive) window.NuxelImmersive.revealStatus();
                const qs = this.components.qs;
                if (qs && typeof qs.extend === 'function') qs.extend();
                else this.openQuickSettings();
            }
            else if (action === 'search' && this.components.search) this.components.search.open();
            else if (action === 'settings') appRegistry.launchApp('nuxel-settings');
        };
        document.addEventListener('nuxel:action', onNuxelAction);
        window.addEventListener('nuxel:action', onNuxelAction);

        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            // Ctrl+F or / for search
            if ((e.ctrlKey && e.key === 'f') || e.key === '/') {
                e.preventDefault();
                if (this.components.search) {
                    this.components.search.open();
                }
            }
            // Escape to close overlays
            if (e.key === 'Escape') {
                this._closeOverlays();
            }
        });
        // Long press is reserved for launcher editing and never opens WebKit's
        // generic Back/Forward/Stop/Reload context menu.
        document.addEventListener('contextmenu', event => event.preventDefault());

        // Keep lifecycle truth aligned with WebKit visibility.  BACKGROUND is
        // descriptive only: it never creates another surface or input owner.
        document.addEventListener('visibilitychange', () => {
            if (document.hidden && this.appSession.state === 'ACTIVE') {
                this._setAppState('BACKGROUND');
            } else if (!document.hidden && this.appSession.state === 'BACKGROUND') {
                this._setAppState('ACTIVE');
            }
        });
    }

    _showIncomingCall(detail) {
        const statusBar = document.getElementById('phone-status');
        if (statusBar) {
            statusBar.classList.remove('hidden');
            document.getElementById('call-status-text').textContent = 
                `Incoming call from ${detail.number || 'Unknown'}`;
            
            document.getElementById('call-status-end').onclick = () => {
                bridge.endCall();
                statusBar.classList.add('hidden');
            };
        }
    }

    _applyAppOrientation(appId) {
        // The bridge is the single owner of the compositor transform.  This
        // covers PWA and native launches/resumes from the launcher; the bridge
        // also applies it on /apps/exec and /windows/activate for other paths.
        try {
            if (typeof bridge !== 'undefined' && bridge && typeof bridge.call === 'function') {
                Promise.resolve(bridge.call('apps', 'apply-orientation', { app_id: appId }))
                    .catch(() => {});
            }
        } catch (e) { /* orientation must never block a launch */ }
    }

    _openPwa(app, url) {
        console.log(`Opening PWA: ${app.name} at ${url}`);
        /* A live deploy can replace a PWA's JavaScript while the launcher page
           stays alive.  The shared service worker revalidates code, but the
           existing iframe document keeps its old scripts and closures.  Append
           a per-launch freshness token for local apps so the foreground
           document is always loaded from the server, never the prior page. */
        try {
            if (app && app.type === 'pwa' && url && /^(\/|https?:\/\/127\.0\.0\.1(:\d+)?\/)/.test(url)) {
                const u = new URL(url, window.location.origin);
                if (!u.searchParams.has('fresh')) u.searchParams.set('fresh', String(Date.now()));
                url = /^https?:/.test(url) ? u.href : (u.pathname + u.search + u.hash);
            }
        } catch (e) { /* keep the original URL if parsing fails */ }
        // A deep link, manifest shortcut or late startup callback must never
        // build an app surface over the lockscreen.  The user can launch it
        // again after the boot unlock, which always lands on Home.
        if (this._isLocked()) {
            this._inputTrace(`launch:blocked-locked app=${app.id}`);
            if (this._reconcileLockThenRetry(() => this._openPwa(app, url))) return;
            return;
        }
        this._applyAppOrientation(app.id);
        this._dismissLauncherChrome();
        if (this._resumeApp(app)) return;
        this._backgroundForegroundApp(true);
        // A new foreground app invalidates every in-flight launch callback
        // (for example a slow Terminal acknowledgement) before it can claim
        // ACTIVE over the app the owner actually opened.
        const generation = ++this.appGeneration;
        this._setAppState('LAUNCHING', app, null);

        // A34 TOUCHDOWN: the terminal is a real PTY rendered in a SEPARATE
        // native GTK/WebKit window (one instance, driven by nuxel-pwa-host).
        // Opening an iframe as well produced two terminal surfaces: closing the
        // native window revealed a second, non-functional one, and home could
        // not dismiss the native surface.  Launch it through the host instead.
        if (app.id === 'org.nuxel.Terminal' &&
            window.NuxelHost && window.NuxelHost.available) {
            Promise.resolve(window.NuxelHost.action('open-terminal')).then((result) => {
                if (generation !== this.appGeneration) return;
                if (!result || !result.ok) throw new Error((result && (result.error || (result.timeout && 'timeout'))) || 'host refused terminal launch');
            this._setAppState('ACTIVE', app, null);
                if (this.sessions) this.sessions.register(app, null);
            }).catch((error) => {
                if (generation !== this.appGeneration) return;
                console.error('[Nuxel] Terminal launch failed:', error);
                this._setAppState('FAILED', app, null);
            });
            return;
        }

        const frame = document.createElement('iframe');
        frame.src = url;
        frame.className = 'pwa-frame';
        frame.dataset.nuxelAppId = app.id;
        frame.setAttribute('title', app.name);
        frame.style.cssText = `
            position: fixed !important;
            top: var(--status-bar-height, 36px) !important;
            left: 0 !important;
            right: 0 !important;
            width: 100vw !important;
            bottom: var(--system-nav-height) !important;
            height: calc(100dvh - var(--status-bar-height, 36px) - var(--system-nav-height)) !important;
            min-height: 0 !important;
            border: 0 !important;
            margin: 0 !important;
            padding: 0 !important;
            z-index: 60 !important;
            background: #071426 !important;
            display: block !important;
        `;
        document.body.appendChild(frame);
        try { NuxelKeyringRelay.attach(frame, app.id); } catch (e) {}
        // PWA chrome is immersive by default: no native dock over the app.  The
        // bottom swipe reveals it (immersive.js -> nuxel.setNavVisible).
        // Calendar is a normal app with persistent Nuxel navigation.  Every
        // other PWA is immersive by default.  The native dock reserves its
        // exclusive zone, so the OSK sits above the three buttons.
        const persistentNav = app.id === 'org.nuxel.Calendar';
        this._setNavDock(persistentNav);
        this._setAppState('LAUNCHING', app, frame);

        const status = document.createElement('div');
        status.className = 'pwa-app-status';
        status.setAttribute('role', 'status');
        status.textContent = `Opening ${app.name}…`;
        status.style.cssText = `
            position: fixed !important; inset: auto 16px 24px 16px !important;
            z-index: 62 !important; padding: 12px 16px !important;
            border-radius: 12px !important; background: rgba(0,0,0,.82) !important;
            color: white !important; text-align: center !important;
        `;
        document.body.appendChild(status);

        frame.addEventListener('load', () => {
            if (this.appSession.frame !== frame) return;
            status.remove();
            try { this._installPwaHistoryProbe(frame); } catch (e) {}
            if (frame.__nuxelBackgrounded || this.appSession.state === 'BACKGROUND') {
                // Home was pressed while this document was loading.  Keep it
                // hidden; Recents can still resume the completed session.
                this._observeAppFrame(frame, app);
                return;
            }
            this._setAppState('ACTIVE', app, frame);
            this._observeAppFrame(frame, app);
            this._setNavDock(app.id === 'org.nuxel.Calendar');
            this._dismissKeyboard();
        }, { once: true });
        frame.addEventListener('error', () => {
            if (this.appSession.frame !== frame) return;
            status.textContent = `${app.name} could not load. Close it to return Home.`;
            this._setAppState('FAILED', app, frame);
        }, { once: true });

        // PWNAGE-43000: no second in-app title bar.  The status bar above and
        // the native Back/Home/Recents layer are the only chrome; an app-owned
        // "Home + app name" strip is redundant and cost 56 px of every app.
        // The surface record keeps `bar: null` so lifecycle hiding is uniform.
        this.appSurfaces.set(app.id, { frame, bar: null, status });
        if (this.sessions) this.sessions.register(app, this.appSurfaces.get(app.id));
    }

    _launchNative(app, url) {
        console.log(`Launching native app: ${app.name} (${url})`);
        // Same lock gate for registry/host deep links as _openPwa().
        if (this._isLocked()) {
            this._inputTrace(`launch:blocked-locked app=${app.id}`);
            if (this._reconcileLockThenRetry(() => this._launchNative(app, url))) return;
            return;
        }
        this._applyAppOrientation(app.id);
        this._dismissLauncherChrome();
        // Native applications are fullscreen top-level Wayland clients.  The
        // global contract is the same as for PWAs: no visible triple buttons
        // over the app.  nuxel-navdock keeps a 14 px bottom gesture strip
        // mapped instead; an upward swipe reveals Back/Home/Recents and then
        // auto-hides them.  Home and the lockscreen are the only exceptions.
        this._backgroundForegroundApp(true);
        this._setNavDock(false);
        const generation = ++this.appGeneration;
        const target = app.nativeAppId || app.id;
        this._setAppState('LAUNCHING', app, null);

        // Installed state check for apps that may not be present (e.g. Snapshot).
        if (app.installed === false || app.status === 'unsupported') {
            this._setAppState('FAILED', app, null);
            const toast = document.createElement('div');
            toast.className = 'toast';
            toast.textContent = app.status === 'unsupported'
                ? `${app.name}: not supported on this device (${app.description || 'unavailable'})`
                : `${app.name} is not installed on this device`;
            document.body.appendChild(toast);
            setTimeout(() => toast.remove(), 5000);
            return;
        }

        // Lock/Home/minimize never terminate a native process.  Before
        // spawning anything, ask the compositor for its real toplevel inventory
        // and activate that exact window if it is still alive.  This is what
        // makes "lock, unlock, tap the icon again" resume the running app
        // instead of creating a second instance (and a second window).
        this._findLiveNativeWindow(app).then((win) => {
            if (generation !== this.appGeneration) return;
            if (!win) return this._execNativeLaunch(app, target, generation);
            const surfaceTarget = win.app_id || target;
            return this._httpBridge('POST', '/api/v1/windows/activate', {
                app_id: surfaceTarget,
            }, 6000).then((res) => {
                if (generation !== this.appGeneration) return;
                if (!res || res.success === false) return this._execNativeLaunch(app, target, generation);
                if (this.appSession.app && this.appSession.app.id !== app.id) return;
                console.log('[Nuxel] native resumed:', surfaceTarget);
                this._setAppState('ACTIVE', app, null);
                if (this.sessions) this.sessions.register(app, null);
                this._inputTrace('native:resumed id=' + app.id + ' surface=' + surfaceTarget);
            });
        }).catch(() => {
            if (generation === this.appGeneration) this._execNativeLaunch(app, target, generation);
        });
    }

    _findLiveNativeWindow(app) {
        const target = app.nativeAppId || app.flatpak_id || app.id;
        const ids = [target, app.id, app.nativeAppId, app.flatpak_id].filter(Boolean);
        const wantedTitle = String(app.name || '').trim().toLowerCase();
        return this._httpBridge('GET', '/api/v1/windows/list', null, 4000).then((list) => {
            const windows = (list && Array.isArray(list.windows)) ? list.windows : [];
            return windows.find((win) => {
                if (!win || win.home) return false;
                if (ids.indexOf(win.app_id) >= 0) return true;
                const title = String(win.title || '').toLowerCase();
                return !!(wantedTitle && title.indexOf(wantedTitle) >= 0);
            }) || null;
        });
    }

    _execNativeLaunch(app, target, generation = null) {
        // The authoritative launch authority is the HTTP bridge's CLOSED-verb
        // /apps/exec endpoint: it resolves the target from its fixed allowlist /
        // canonical registry and never executes a client-supplied path.
        this._httpBridge('POST', '/api/v1/apps/exec', {
            target: target,
            app_id: 'org.nuxel.Home',
            source: 'launcher',
        }, 30000).then((res) => {
            if (generation !== null && generation !== this.appGeneration) return;
            if (!res || res.success !== true) {
                const err = new Error((res && (res.error || res.detail)) || 'launch refused');
                err.detail = (res && res.detail) || null;
                try {
                    window.__nuxelLastLaunchRefusal = {
                        target: target, error: (res && res.error) || null,
                        detail: (res && res.detail) || null,
                        status: (res && res.status) || null,
                        at: Date.now(),
                    };
                } catch (e2) {}
                throw err;
            }
            if (this.appSession.app && this.appSession.app.id !== app.id) return;
            console.log('[Nuxel] native launched:', target, res.pid || '');
            // Native apps own a separate top-level Wayland surface, so the
            // launcher records the session without an iframe.
            this._setAppState('ACTIVE', app, null);
            if (this.sessions) this.sessions.register(app, null);
        }).catch((error) => {
            if (generation !== null && generation !== this.appGeneration) return;
            console.error('[Nuxel] native launch failed:', error);
            if (this.appSession.app && this.appSession.app.id !== app.id) return;
            this._setAppState('FAILED', app, null);
            const detail = error && (error.detail || error.message);
            const toast = document.createElement('div');
            toast.className = 'toast';
            toast.textContent = detail ? `${app.name}: ${detail}` : `Could not open ${app.name}`;
            document.body.appendChild(toast);
            setTimeout(() => toast.remove(), 4000);
        });
    }

    _httpBridge(method, path, body, timeoutMs) {
        // Minimal, bounded client for the local HTTP bridge (dev mode on
        // 127.0.0.1). The launcher origin (http://127.0.0.1:8000) is on the
        // bridge's explicit CORS allowlist. Never a general-purpose proxy.
        // Native launches legitimately take several seconds: the bridge starts
        // a transient unit and waits for a real Wayland surface.  The old 8 s
        // ceiling reported a false "timeout" for VLC/Firefox while the app was
        // still mapping.
        return new Promise((resolve) => {
            const timeout = setTimeout(() => resolve({ success: false, error: 'timeout' }), timeoutMs || 8000);
            const options = { method: method, headers: { 'Content-Type': 'application/json' } };
            if (body) options.body = JSON.stringify(body);
            // Send the Home-bound session token.  Loopback alone is not
            // authentication (PenGuru G0): the bridge binds app_id to token.
            const shared = window.NuxelBridge;
            const request = (shared && typeof shared.bridgeFetch === 'function')
                ? shared.bridgeFetch(path.replace(/^\/api\/v1/, ''), options)
                : fetch('http://127.0.0.1:8080' + path, options);
            request
                .then((r) => r.json().catch(() => ({})))
                .then((data) => { clearTimeout(timeout); resolve(data); })
                .catch((e) => { clearTimeout(timeout); resolve({ success: false, error: String(e) }); });
        });
    }

    _showUpdateNotification() {
        console.log('[Nuxel] New version available');
        // Show a toast or banner that a new version is available
        const toast = document.createElement('div');
        toast.className = 'toast';
        toast.innerHTML = 'Update available. <a href="#" onclick="location.reload()">Refresh</a>';
        document.body.appendChild(toast);
        setTimeout(() => toast.remove(), 10000);
    }

    _handleServiceWorkerMessage(data) {
        if (!data) return;
        
        switch (data.type) {
            case 'notification':
                this._handleNotification(data);
                break;
            case 'sync':
                console.log('[Nuxel] Background sync triggered');
                break;
            case 'push':
                console.log('[Nuxel] Push notification received:', data);
                break;
        }
    }

    _handleNotification(data) {
        console.log('[Nuxel] Notification:', data.title, data.body);
        // Could show in-app notification or update badge
    }

    _closeOverlays() {
        if (this.components.search) {
            this.components.search.close();
        }
        if (this.components.qs) {
            this.components.qs.close();
        }
        if (window.recents) window.recents.close('home');
        if (window.launcher) { window.launcher.closeDrawer(); window.launcher.exitEditMode(); }
        if (window.NuxelTouchKeyboard) window.NuxelTouchKeyboard.hide();
        document.querySelectorAll('.folder-sheet').forEach(el => el.remove());
        this._backgroundForegroundApp();
    }

    // A69-13: dismiss launcher chrome without touching the foreground app. This
    // is the launch-time counterpart of _closeOverlays(): close the Applications
    // drawer, search, recents, folder sheet and edit mode so the app surface the
    // launcher is about to create owns the foreground (and body[data-app-state]
    // hides the dock/drawer chrome once ACTIVE/LAUNCHING is set).
    _dismissLauncherChrome() {
        if (this.components.search) this.components.search.close();
        if (window.recents) window.recents.close('launch');
        if (window.launcher) { window.launcher.closeDrawer(); window.launcher.exitEditMode(); }
        document.querySelectorAll('.folder-sheet').forEach(el => el.remove());
    }

    // Public system-navigation contract.  Keep these methods on the Home
    // controller rather than making the button bar reach into individual app
    // iframes: Back/Home/Recents must work identically for every PWA.

    /* An app-declared Back state is the most precise source of truth.  Apps
       opt in with window.NuxelBack={canGoBack,back}; Calendar and Doom use it
       so a hidden editor/pause control can never be clicked by mistake. */
    _pwaExplicitBack(win) {
        try {
            const api = win && win.NuxelBack;
            if (!api || typeof api.canGoBack !== 'function') return null;
            const can = api.canGoBack() === true;
            if (!can) return 'root';
            if (typeof api.back !== 'function') return 'root';
            const handled = api.back();
            return handled === false ? 'root' : 'handled';
        } catch (e) { return null; }
    }

    /* Only a genuinely visible, enabled Back control counts.  The old
       querySelector() selected Calendar's hidden editor Back and Doom's hidden
       in-game MENU button, making a single Back appear to do nothing. */
    _visibleBackControl(doc) {
        try {
            const win = doc && doc.defaultView;
            const nodes = doc.querySelectorAll('[data-action="back"], [data-nav="back"], .settings-back');
            for (const el of nodes) {
                if (!el || el.disabled) continue;
                if (el.closest('[hidden], [aria-hidden="true"]')) continue;
                if (el.getAttribute('aria-hidden') === 'true') continue;
                const cs = win && win.getComputedStyle ? win.getComputedStyle(el) : null;
                if (cs && (cs.display === 'none' || cs.visibility === 'hidden' || Number(cs.opacity) === 0)) continue;
                const rect = typeof el.getBoundingClientRect === 'function' ? el.getBoundingClientRect() : null;
                if (!rect || rect.width <= 0 || rect.height <= 0) continue;
                return el;
            }
        } catch (e) {}
        return null;
    }

    /* Same-document history entries are the real Back stack for a WebKit PWA.
       A bare history.length is monotonic (and therefore sticky after one Back),
       so track depth through pushState/replaceState and popstate instead. */
    _installPwaHistoryProbe(frame) {
        try {
            const win = frame && frame.contentWindow;
            const hist = win && win.history;
            if (!win || !hist || typeof hist.pushState !== 'function' || win.__nuxelHistoryProbe) return;
            win.__nuxelHistoryProbe = true;
            frame.__nuxelNavDepth = 0;
            const marker = state => (state && typeof state === 'object' && Number.isFinite(Number(state.__nuxelDepth)))
                ? Math.max(0, Number(state.__nuxelDepth)) : null;
            const withDepth = (state, depth) => (state && typeof state === 'object' && !Array.isArray(state))
                ? Object.assign({}, state, { __nuxelDepth: depth })
                : { __nuxelValue: state, __nuxelDepth: depth };
            try {
                hist.replaceState(withDepth(hist.state, 0), '', win.location.href);
            } catch (e) {}
            const push = hist.pushState;
            const replace = hist.replaceState;
            hist.pushState = function (state, title, url) {
                const depth = (frame.__nuxelNavDepth || 0) + 1;
                const result = push.call(hist, withDepth(state, depth), title, url);
                frame.__nuxelNavDepth = depth;
                return result;
            };
            hist.replaceState = function (state, title, url) {
                const depth = frame.__nuxelNavDepth || 0;
                return replace.call(hist, withDepth(state, depth), title, url);
            };
            win.addEventListener('popstate', event => {
                const depth = marker(event && event.state);
                if (depth !== null) frame.__nuxelNavDepth = depth;
                else if (frame.__nuxelBackPending) frame.__nuxelNavDepth = Math.max(0, (frame.__nuxelNavDepth || 0) - 1);
                frame.__nuxelBackPending = false;
            }, true);
        } catch (e) { /* cross-origin frames are deliberately not inspected */ }
    }

    /* PWNAGE-90000 truthful PWA Back protocol.
       An app may expose window.NuxelBack {canGoBack(), back()} or answer the
       correlated `nuxel:back-request` postMessage.  Absence of a response is
       NOT an at-root claim.  Only a real navigation stack (Navigation API /
       tracked same-document depth) or an explicit at_root declaration returns
       at_root; anything else returns unsupported so the app stays foreground. */
    _pwaBackProtocol(frame) {
        const win = frame && frame.contentWindow;
        if (!win) return Promise.resolve(null);
        const origin = window.location.origin;
        const requestId = ++this._backRequestId;
        return new Promise((resolve) => {
            let settled = false;
            const finish = (value) => {
                if (settled) return;
                settled = true;
                window.removeEventListener('message', onMessage, true);
                resolve(value);
            };
            const onMessage = (event) => {
                if (event.source !== win || event.origin !== origin) return;
                const doc = event.data;
                if (!doc || doc.type !== 'nuxel:back-result' || doc.requestId !== requestId) return;
                if (doc.status === 'handled') finish('handled');
                else if (doc.status === 'at_root') finish('at_root');
                else finish('unsupported');
            };
            window.addEventListener('message', onMessage, true);
            try {
                win.postMessage({ type: 'nuxel:back-request', requestId: requestId,
                                  session: this.appGeneration }, origin);
            } catch (e) { finish(null); return; }
            setTimeout(() => finish(null), 320);
        });
    }

    async _pwaBack(frame) {
        try {
            const win = frame && frame.contentWindow;
            const doc = frame && frame.contentDocument;
            if (!win || !doc) return 'unsupported';
            this._installPwaHistoryProbe(frame);
            const explicit = this._pwaExplicitBack(win);
            if (explicit === 'handled') return 'handled';
            if (explicit === 'root') return 'at_root';
            const declared = await this._pwaBackProtocol(frame);
            if (declared) return declared;
            // Navigation API is real history state, not a guess.
            try {
                if (win.navigation && typeof win.navigation.canGoBack === 'boolean') {
                    if (win.navigation.canGoBack) { win.navigation.back(); return 'handled'; }
                    return 'at_root';
                }
            } catch (e) {}
            if ((frame.__nuxelNavDepth || 0) > 0) {
                frame.__nuxelBackPending = true;
                win.history.back();
                return 'handled';
            }
            // Migration aid for existing apps that render a real Back control.
            // This is still evidence of an in-app action, not a root claim.
            const control = this._visibleBackControl(doc);
            if (control) { control.click(); return 'handled'; }
            // Confirmed initial document: same URL that was loaded and no
            // tracked pushState.  This is real evidence of root (not a guess),
            // and keeps simple static PWAs from becoming trapped foreground.
            try {
                const initial = String(frame.src || '');
                if (initial && win.location.href === initial &&
                    (frame.__nuxelNavDepth || 0) === 0) {
                    return 'at_root';
                }
            } catch (e) {}
            // Cross-origin or navigated documents with no readable stack are
            // honestly unsupported, not a confirmed root.
            return 'unsupported';
        } catch (e) { return 'unsupported'; }
    }

    _backNotice(text) {
        try {
            document.querySelectorAll('.nuxel-back-notice').forEach((el) => el.remove());
            const t = document.createElement('div');
            t.className = 'toast nuxel-back-notice';
            t.textContent = text;
            document.body.appendChild(t);
            setTimeout(() => t.remove(), 2600);
        } catch (e) {}
    }

    /* One authoritative Home transition used by short Back at a confirmed app
       root and by the Penguin/Home button.  It preserves the app process and
       its document/session, releases every pointer/timer owned by the departing
       foreground surface, and makes Home touchable immediately. */
    /* A CLOSED session must not keep its app pointer/state flag: the next
     * native launch must create a fresh foreground session instead of adopting
     * the old one ("Back didn't close it").  When no app is foreground the
     * per-app chrome (status bar / dock bands) is hidden exactly like the app
     * overlay path does. */
    _resetSessionOverlay() {
        if (this.appSession) {
            this.appSession.app = null;
            this.appSession.frame = null;
            this.appSession.state = 'CLOSED';
        }
        try {
            document.body.classList.remove('pwa-app-active', 'app-active');
        } catch (e) {}
    }

    _returnToHome(reason) {
        this.appGeneration++;
        /* Visible evidence for a native Back (short or long): which app the
         * launcher considered foreground and the compositor's answer. */
        this._inputTrace('home:return reason=' + (reason || 'back') +
                         ' app=' + ((this.appSession.app && this.appSession.app.id) || 'none') +
                         ' state=' + ((this.appSession && this.appSession.state) || '?'));
        try { this._dismissKeyboard(); } catch (e) {}
        try { if (document.exitPointerLock) document.exitPointerLock(); } catch (e) {}
        try {
            if (document.activeElement && document.activeElement.blur) document.activeElement.blur();
        } catch (e) {}
        try { this._backgroundForegroundApp(); } catch (e) {}
        try { if (window.NuxelImmersive) window.NuxelImmersive.reset(); } catch (e) {}
        this.home();
        const raf = window.requestAnimationFrame || ((fn) => setTimeout(fn, 0));
        raf(() => {
            try { this._setNavDock(true); } catch (e) {}
            try { this.restoreGeometry('return-to-home:' + (reason || 'back')); } catch (e) {}
        });
        this._inputTrace('home:transition reason=' + (reason || 'back'));
    }

    /* PWNAGE-94000: ONE desktop geometry authority.  Every return-to-Home path
       calls this function.  It removes stale immersive/panel/transform state,
       restores the desktop scroll origin and measures the real viewport.  The
       CSS variables remain the single source of the top-bar/dock/nav bands;
       this reset never invents a second set of insets. */
    restoreGeometry(reason) {
        const report = { reason: reason || 'unspecified', before: null, after: null,
                         appState: this.appSession ? this.appSession.state : 'unknown' };
        // A viewport resize while an app or the OSK owns the glass is a normal
        // event, not a Home restore.  Never tear down foreground chrome from a
        // resize observer; only Home/BACKGROUND/CLOSED transitions reset it.
        const st = this.appSession ? this.appSession.state : 'CLOSED';
        if (st !== 'CLOSED' && st !== 'BACKGROUND') {
            this._inputTrace('geometry:skip state=' + st + ' reason=' + report.reason);
            return report;
        }
        try { if (this._keyboardVisible && this._keyboardVisible()) {
            this._inputTrace('geometry:skip keyboard-open reason=' + report.reason);
            return report;
        } } catch (e) {}
        try {
            const sb = document.getElementById('status-bar');
            const nav = document.getElementById('system-navigation');
            const dock = document.getElementById('dock');
            const grid = document.getElementById('app-grid');
            const read = (el) => {
                if (!el) return null;
                const r = el.getBoundingClientRect();
                const cs = window.getComputedStyle(el);
                return { x: Math.round(r.x), y: Math.round(r.y),
                         w: Math.round(r.width), h: Math.round(r.height),
                         transform: cs.transform, display: cs.display,
                         visibility: cs.visibility, opacity: cs.opacity };
            };
            report.before = { scrollY: window.scrollY || 0,
                              visualOffsetTop: window.visualViewport ? window.visualViewport.offsetTop : 0,
                              statusBar: read(sb), dock: read(dock), nav: read(nav) };

            // 1. End every app/panel transition state in the canonical order.
            try { if (window.NuxelImmersive) window.NuxelImmersive.reset(); } catch (e) {}
            try {
                const qs = this.components && this.components.qs;
                if (qs && typeof qs.closeAll === 'function' && qs.level > 0) qs.closeAll('geometry-reset');
            } catch (e) {}
            // 2. Stale keyboard/drag/root transforms are UI state, never layout.
            document.body.classList.remove('touch-keyboard-open', 'launcher-dragging');
            document.body.classList.remove('app-immersive', 'app-status-hidden', 'app-status-revealed',
                                           'app-nav-hidden', 'app-nav-revealed');
            try {
                document.documentElement.style.transform = '';
                document.body.style.transform = '';
                if (sb) { sb.style.transform = ''; sb.style.webkitTransform = ''; }
                if (nav) { nav.style.transform = ''; nav.style.webkitTransform = ''; }
                if (dock) { dock.style.transform = ''; dock.style.webkitTransform = ''; }
            } catch (e) {}
            // 3. One deterministic scroll origin.  WebKit can retain a
            //    keyboard pan after the focused field is gone; both the
            //    document and the visual viewport return to zero here.
            try { window.scrollTo(0, 0); } catch (e) {}
            try { document.documentElement.scrollTop = 0; } catch (e) {}
            try { document.body.scrollTop = 0; } catch (e) {}
            // 4. Force one layout/paint at the restored origin.
            try { void document.body.offsetHeight; } catch (e) {}
            report.after = { scrollY: window.scrollY || 0,
                             visualOffsetTop: window.visualViewport ? window.visualViewport.offsetTop : 0,
                             innerWidth: window.innerWidth || 0,
                             innerHeight: window.innerHeight || 0,
                             statusBar: read(sb), dock: read(dock), nav: read(nav),
                             grid: read(grid) };
            this._inputTrace('geometry:restored ' + JSON.stringify(report));
            try {
                document.dispatchEvent(new CustomEvent('nuxel:geometry-restored', { detail: report }));
            } catch (e) {}
        } catch (e) {
            this._inputTrace('geometry:error ' + (e && e.message ? e.message : e));
        }
        return report;
    }

    geometryReport() {
        const rect = (id) => {
            const el = document.getElementById(id);
            if (!el) return null;
            const r = el.getBoundingClientRect();
            return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) };
        };
        return {
            innerWidth: window.innerWidth || 0,
            innerHeight: window.innerHeight || 0,
            dpr: window.devicePixelRatio || 1,
            scrollX: window.scrollX || 0, scrollY: window.scrollY || 0,
            visualViewport: window.visualViewport ? {
                width: window.visualViewport.width, height: window.visualViewport.height,
                offsetTop: window.visualViewport.offsetTop, offsetLeft: window.visualViewport.offsetLeft,
                scale: window.visualViewport.scale,
            } : null,
            statusBar: rect('status-bar'), dock: rect('dock'),
            navigation: rect('system-navigation'), appGrid: rect('app-grid'),
            bodyClass: document.body.className,
            topState: window.NuxelImmersive ? window.NuxelImmersive.topState : null,
        };
    }

    /* Bounded, read-only post-transition evidence.  A hidden DOM overlay with
       `pointer-events:auto` is diagnosed (never silently removed) so a future
       regression is visible in the host log instead of being mistaken for a
       compositor input grab. */
    _verifyHomeInput() {
        try {
            const offenders = [];
            const cx = Math.max(1, Math.round((window.innerWidth || 360) / 2));
            const cy = Math.max(1, Math.round((window.innerHeight || 760) / 2));
            const hit = document.elementFromPoint(cx, cy);
            if (hit && hit.closest && hit.closest('.pwa-frame:not([hidden])')) {
                offenders.push('iframe:' + (hit.id || hit.className));
            }
            document.querySelectorAll('.search-overlay,.recents-view,.folder-sheet,.pwa-app-status,.pwa-app-bar,#nuxel-reboot-overlay,.nuxel-reboot-overlay').forEach((el) => {
                if (!el || el.hidden) return;
                const cs = window.getComputedStyle ? window.getComputedStyle(el) : null;
                if (cs && cs.display !== 'none' && cs.visibility !== 'hidden' && cs.pointerEvents !== 'none') {
                    offenders.push(el.id || el.className || el.tagName);
                }
            });
            const geo = this.geometryReport();
            const topEdge = document.elementFromPoint(cx, 2);
            const bottomEdge = document.elementFromPoint(cx, Math.max(1, (window.innerHeight || 760) - 2));
            this._inputTrace('home:input-check hit=' + (hit ? (hit.id || hit.tagName) : 'none') +
                             ' top=' + (topEdge ? (topEdge.id || topEdge.tagName) : 'none') +
                             ' bottom=' + (bottomEdge ? (bottomEdge.id || bottomEdge.tagName) : 'none') +
                             ' focused=' + (document.hasFocus ? document.hasFocus() : '?') +
                             ' offenders=' + (offenders.length ? offenders.join(',') : 'none') +
                             ' geometry=' + JSON.stringify(geo));
            return offenders;
        } catch (e) { return []; }
    }

    back() {
        if (this._isLocked()) return;
        // PWNAGE-90000 precedence: system overlays -> keyboard -> in-app Back
        // -> confirmed app root -> Home.  A short Back never force-closes an
        // app, and an unknown app capability is never reported as root.
        if (this._keyboardVisible()) {
            this._inputTrace('back:keyboard-dismiss');
            this._dismissKeyboard();
            return;
        }
        if (this.components.search && this.components.search.isOpen) { this.components.search.close(); return; }
        if (this.components.qs && this.components.qs.level > 0) {
            // Back is an upward-dismiss equivalent: close the whole panel in
            // one transition instead of walking levels backwards.
            this.components.qs.closeAll('back');
            return;
        }
        if (window.recents && window.recents.isOpen) { window.recents.close('back'); return; }
        const folder = document.querySelector('.folder-sheet'); if (folder) { folder.remove(); return; }
        if (window.launcher && window.launcher.drawerOpen) { window.launcher.closeDrawer(); return; }

        const frame = this.appSession.frame;
        if (frame && this.appSession.state === 'ACTIVE') {
            const generation = this.appGeneration;
            this._pwaBack(frame).then((status) => {
                if (generation !== this.appGeneration) return;
                if (status === 'handled') {
                    this._inputTrace('back:pwa-handled');
                    return;
                }
                if (status === 'at_root') {
                    this._inputTrace('back:pwa-at-root-home');
                    this._returnToHome('back-pwa-root');
                    return;
                }
                this._inputTrace('back:pwa-unsupported-home');
                // PWNAGE-93000: an app with no readable navigation stack can
                // never be allowed to trap the user.  Return Home (preserving
                // the iframe/session) instead of leaving an invisible ACTIVE
                // surface over the desktop.
                this._returnToHome('back-pwa-unsupported');
            }).catch(() => {
                if (generation === this.appGeneration) {
                    this._inputTrace('back:pwa-error');
                    this._backNotice("Back isn't supported in this app");
                }
            });
            return;
        }
        if (!frame && this.appSession.app && this.appSession.state === 'ACTIVE' &&
            (this.appSession.app.type === 'native' || this.appSession.app.type === 'flatpak')) {
            if (this._backBusy) return;
            this._backBusy = true;
            const generation = this.appGeneration;
            const requestId = 'back-' + Date.now() + '-' + (++this._backRequestId);
            this._inputTrace('back:native-request');
            this._httpBridge('POST', '/api/v1/apps/back', {
                app_id: 'org.nuxel.Home', source: 'short-back',
                request_id: requestId, session: generation,
            }, 4000).then((res) => {
                this._backBusy = false;
                if (generation !== this.appGeneration) return;
                const status = res && (res.status ||
                    (res.handled ? 'handled' : (res.at_root ? 'at_root' : 'unsupported')));
                if (status === 'handled' && res.handled !== false) {
                    this._inputTrace('back:native-handled method=' + (res.method || '?'));
                    return;
                }
                if (status === 'at_root') {
                    // Confirmed app root: preserve the process, show Home.
                    this._inputTrace('back:native-at-root-home');
                    this._returnToHome('back-native-root');
                    return;
                }
                if (status === 'unsupported' || status === 'failed') {
                    // No verified in-app adapter exists.  Minimize the app and
                    // return Home; never kill it.  This is the single-Back
                    // guarantee that prevents a fullscreen native surface from
                    // staying mapped and swallowing the app-drawer gesture.
                    this._inputTrace('back:native-' + status + '-home');
                    this._returnToHome('back-native-' + status);
                    return;
                }
                if (status === 'pending') {
                    this._inputTrace('back:native-pending');
                    this._backNotice(res && res.detail
                        ? String(res.detail).slice(0, 120)
                        : 'Back is already in progress');
                    return;
                }
                this._inputTrace('back:native-no-foreground');
                this._returnToHome('back-no-foreground');
            }).catch(() => {
                this._backBusy = false;
                if (generation === this.appGeneration) {
                    this._inputTrace('back:native-error');
                    this._backNotice("Back isn't supported in this app");
                }
            });
            return;
        }
        this._returnToHome('back-home');
    }

    home() {
        if (this._isLocked()) return;
        try { NuxelFpGlassOverlay.close(); } catch (e) {}
        /* Backing the phone apps reaches Home with appSession already CLOSED
         * (and can retain a stale `app`).  Finalize first: the overlay's
         * dismiss handler zeroes the app, then the /home below minimizes the
         * still-mapped native toplevel and Home becomes visible.  Without this
         * a reopened app could keep the old session and look "not closed". */
        try {
            if (this.appSession && (this.appSession.state === 'CLOSED' || !this.appSession.app)) {
                this._resetSessionOverlay();
            }
        } catch (e) {}
        // PWNAGE-43000: Home is a real navigation action, so the active IME
        // must be dismissed FIRST.  Merely hiding the Home overlay left an
        // invisible Stevia/DOM keyboard intercepting the next touch.  Blur the
        // focused control (which asks the compositor's text-input to close),
        // hide the DOM fallback, then continue the normal Home transition.
        this._dismissKeyboard();
        this._setNavDock(true);
        if (window.NuxelImmersive) window.NuxelImmersive.reset();
        try {
            this._closeOverlays();
        } catch (error) {
            this._inputTrace(`home:overlay-error ${error && error.message ? error.message : error}`);
        }
        this._sweepOrphanSurfaces();
        try {
            // System Home always navigates to Desktop 1, never to the current
            // page.  It must work with no app, a loading app, a PWA iframe and
            // a native top-level app (Terminal) alike.
            if (window.launcher) window.launcher.mainDesktop();
            // Authoritative compositor-level Home: minimize any external native
            // toplevel (browser/camera/Firefox/…) WITHOUT killing it, then raise
            // the Home window. The pwa-host already closed the Terminal surface
            // on this path; this covers every other native window.
            const generation = this.appGeneration;
            const homeResult = this._httpBridge('POST', '/api/v1/apps/home', { app_id: 'org.nuxel.Home' });
            Promise.resolve(homeResult).then((res) => {
                if (generation !== this.appGeneration) return;
                const converged = !res || res.converged !== false;
                this._inputTrace(`home:backend converged=${converged ? 1 : 0} ` +
                    `attempts=${res && res.attempts !== undefined ? res.attempts : '?'}`);
                if (!converged) {
                    // The backend already retried.  Do not claim an interactive
                    // desktop: surface the truthful state and leave a notice.
                    this._backNotice('Home surface is still busy; press Home again');
                    return;
                }
                try {
                    document.dispatchEvent(new CustomEvent('nuxel:home-ready', {
                        detail: { reason: 'home-action', converged: true },
                    }));
                } catch (e) {}
                this.restoreGeometry('home-ready');
                this._verifyHomeInput();
            }).catch(() => {
                this._inputTrace('home:backend-error');
            });
            this._inputTrace(`home:complete state=${this.appSession.state} page=${window.launcher ? window.launcher.currentPage : '?'}`);
        } catch (error) {
            this._inputTrace(`home:error ${error && error.message ? error.message : error}`);
            console.error('[Nuxel] Home failed:', error);
        }
    }

    /* Native top-edge second pull (nuxel-statusbar -> pwa-host) and the PWA
       top-edge state machine both land here.  The Quick Settings controller
       stays the single owner of the shade. */
    openQuickSettings() {
        if (this._isLocked()) return;
        if (window.NuxelImmersive) window.NuxelImmersive.revealStatus();
        const qs = this.components.qs;
        if (!qs) return;
        qs.open();                 // LEVEL_EXPANDED
        this._inputTrace('qs:open-expanded source=native-top-edge');
    }

    closeQuickSettings() {
        const qs = this.components.qs;
        if (!qs || !qs.isOpen) return;
        qs.close();
        this._inputTrace('qs:closed source=native-top-edge');
    }

    recentsToggle() {
        if (this._isLocked()) return;
        if (this.components.search && this.components.search.isOpen) this.components.search.close();
        if (this.components.qs && this.components.qs.isOpen) this.components.qs.close();
        if (window.launcher) { window.launcher.closeDrawer(); window.launcher.exitEditMode(); }
        if (!window.recents) return;
        if (window.recents.isOpen) { window.recents.close('system-nav'); return; }
        // Recents lives in Home's WebKit surface, behind external Wayland apps.
        this._backgroundForegroundApp();
        this.home();
        if (!this._isLocked()) window.recents.open('system-nav');
    }

    _isLocked() { return !!(this.lockscreen && this.lockscreen.isLocked()); }

    /* The local LockScreen instance is a cache.  A WebKit reload/resume can
       leave it at locked while the root Bridge (the authority) has already
       accepted the unlock, which produced the false "unlock the phone first"
       refusal for native apps while Archive Manager still opened.  Reconcile
       once and retry the exact launch; a genuinely locked session stays
       blocked.  Never clears the gate without a success from the provider. */
    _reconcileLockThenRetry(retry) {
        if (this._lockReconcileInFlight || this._lockWritePending) return true;
        const sec = window.NuxelSecurityLock;
        if (!sec || typeof sec.status !== 'function') return false;
        this._lockReconcileInFlight = true;
        const epoch = this._lockStateEpoch || 0;
        const ask = (attempt) => Promise.resolve(sec.status()).then((st) => {
            const definitive = st && st.success !== false && typeof st.locked === 'boolean';
            if (!definitive && attempt < 4) {
                return new Promise((r) => setTimeout(r, 250)).then(() => ask(attempt + 1));
            }
            return st;
        });
        ask(0).then((st) => {
            this._lockReconcileInFlight = false;
            if (epoch !== (this._lockStateEpoch || 0) || this._lockWritePending) return;
            if (st && st.success === true && st.locked === false) {
                this._inputTrace('launch:lock-authority-unlocked-stale-local');
                this._unlock('lock-authority-refresh');
                try { retry(); } catch (e) {}
            } else {
                this._inputTrace('launch:blocked-locked-confirmed');
            }
        }).catch(() => { this._lockReconcileInFlight = false; });
        return true;
    }

    _lock(reason) {
        try { NuxelFpGlassOverlay.close(); } catch (e) {}
        const authorityAlreadyLocked = reason === 'provider-authority';
        this._clearDisplayOffLock();
        this._lockStateEpoch = (this._lockStateEpoch || 0) + 1;
        // An explicit new lock is not a stale post-unlock redraw.
        window.__nuxelUnlockCommittedAt = 0;
        window.__nuxelUnlockConfirmedAt = 0;
        this._lockReconcileIgnoreUntil = 0;
        this._inputTrace(`lock reason=${reason}`);
        // PWNAGE-52000 order is deliberate: hide every chrome layer (top bar,
        // DOM nav, Home content) AND unmap the native layer-shell dock BEFORE
        // the lockscreen surface is revealed.  CSS alone cannot hide the
        // native dock; z-index alone cannot prevent a one-frame flash.
        try {
            document.body.classList.add('lockscreen-active');
            document.documentElement.classList.add('nuxel-boot-locked');
        } catch (e) {}
        this._blurActiveField();
        if (window.NuxelTouchKeyboard) window.NuxelTouchKeyboard.hide();
        // Locking must suspend a foreground game/app.  The lockscreen is only
        // a visual overlay; leaving the app ACTIVE kept Doom's main loop and
        // WebKit's compositor running behind it.  Backgrounding preserves the
        // iframe/session so unlocking can resume the exact game state.
        try { this._backgroundForegroundApp(); } catch (e) {}
        this._setNavDock(false);
        // Persist the authoritative locked state in the root bridge; the JS
        // overlay is only the presentation of that decision.
        try {
            if (!authorityAlreadyLocked && window.NuxelSecurityLock && window.NuxelSecurityLock.lock) {
                const epoch = this._lockStateEpoch;
                this._lockWritePending = true;
                Promise.resolve(window.NuxelSecurityLock.lock(reason || 'screen-lock')).then((st) => {
                    if (epoch === this._lockStateEpoch && st && st.success === true && st.locked === true) {
                        this._lockWritePending = false;
                    }
                }).catch(() => {});
            }
        } catch (e) { /* fail closed: the overlay remains */ }
        // A83: show only after the lock is persisted.  Showing first started an
        // async security status read that often resolved only AFTER the lock
        // write, so `show()` saw locked:false and painted the SWIPE penguin
        // while the device was really in PIN mode (the owner had to swipe up
        // before the keypad appeared).  The overlay is revealed here in the
        // same task as the (now ordered) mode read.
        // v0.8.5: a transient OSD/menu card must never survive into the lock
        // screen (it painted a blue-bordered rectangle at the top centre for
        // a few seconds after the owner locked from the power menu).
        try { if (window.NuxelOSD && window.NuxelOSD.hideAll) window.NuxelOSD.hideAll(); } catch (e) {}
        if (this.lockscreen) {
            const shown = this.lockscreen.show(reason);
            Promise.resolve(shown).catch(() => {});
        }
        /* A lock always blanks the panel: idempotent for a display-off lock.
         * Ask for a full compositor/framebuffer frame as well, so a stale app
         * surface cannot leave a coloured band above the lockscreen. */
        const host = window.NuxelHost;
        if (host && host.available && typeof host.action === 'function') {
            Promise.resolve(host.action('force-redraw')).catch(() => {});
            // A provider-authority observation is presentation only. The
            // panel may have just woken to show authentication; do not blank it.
            if (!authorityAlreadyLocked) Promise.resolve(host.action('screen-off')).catch(() => {});
        }
    }

    _unlock(reason) {
        const ls = this.lockscreen;
        this._inputTrace(`unlock reason=${reason || 'host'}`);
        if (!ls) return { ok: false, error: 'no-lockscreen' };
        if (!ls.isLocked()) return { ok: true, already: true, state: ls.state };
        this._clearDisplayOffLock();
        this._lockStateEpoch = (this._lockStateEpoch || 0) + 1;
        this._lockWritePending = false;
        /* Release the visible overlay AND its local lock flag.  hide() alone
           left this.locked === true, so the next launch was gated
           `launch:blocked-locked` even though the provider had verified the
           credential (the "Back didn't close / app won't open" class). */
        if (typeof ls.unlockCommit === 'function') ls.unlockCommit(); else ls.hide();
        try { window.__nuxelUnlockCommittedAt = Date.now(); } catch (e) {}
        // The local flag is presentation state; the verified unlock above is
        // the proof.  Mark it synchronously so callers observe UNLOCKED in the
        // same turn even while hide() animates.
        try { document.documentElement.classList.remove('nuxel-boot-locked'); } catch (e) {}
        // Boot/unlock navigation contract: a successful unlock is an explicit
        // transition to the canonical Home desktop.  Hiding the overlay alone
        // revealed whatever route was underneath it (notably the Applications
        // drawer kept open before locking).  Do this synchronously with hide()
        // so there is no frame in which stale chrome can paint.
        this._enterHomeAfterUnlock(reason || 'unlock');
        // The native dock is restored only after authentication succeeded and
        // the Home surface has been requested.  One animation frame lets the
        // lockscreen removal commit before the layer-shell surface maps.
        const raf = window.requestAnimationFrame || ((fn) => setTimeout(fn, 0));
        raf(() => {
            this._setNavDock(true);
            try {
                const host = window.NuxelHost;
                if (host && host.available && typeof host.action === 'function') {
                    Promise.resolve(host.action('force-redraw')).catch(() => {});
                }
            } catch (e) {}
        });
        /* The system monitor pauses while the panel is locked or display-off.
           The boot-lock path never passed through a display ON transition, so
           its poll loop stayed stopped after unlock (a real startup race).
           Re-arm it here: the call is idempotent and a no-op when Home is not
           actually visible. */
        try {
            if (window.NuxelSystemMonitor && window.NuxelSystemMonitor.configure) window.NuxelSystemMonitor.configure();
        } catch (e) { /* a monitor misstep must never block unlock */ }
        /* The display watcher has already consumed the OFF sample that
           caused this lock. Keep that edge recorded so the next observed
           display-on -> display-off transition schedules a fresh lock. A
           later stale OFF sample is consumed by the display watcher as
           unobserved, while _unlock advances _lockStateEpoch so in-flight
           reads cannot commit a stale transition. */
        this._lastDisplayOff = true;
        this._unlockGeneration = (this._unlockGeneration || 0) + 1;
        // Settle window: provider status may still echo the pre-unlock state
        // once (see _reconcileLockFromProvider).  A genuine lock inside this
        // window still shows because it is produced by the same page.
        this._lockReconcileIgnoreUntil = Date.now() + 4000;
        this._inputTrace(`unlock:complete gen=${this._unlockGeneration} locked=${ls.isLocked() ? 1 : 0} ` +
                         `visible=${ls.el && !ls.el.hidden ? 1 : 0}`);
        return { ok: true, state: 'UNLOCKED', generation: this._unlockGeneration };
    }

    /* Canonical post-unlock destination.  Kept separate from home() so the
       contract is testable and so a failed unlock can never call it. */
    _enterHomeAfterUnlock(reason) {
        this._inputTrace(`unlock:home reason=${reason}`);
        // The boot pose ends here, not before: portrait is held through the
        // lockscreen and the previously selected mode may rotate only now.
        this._releaseBootOrientation();
        // A stale #app=<id> is a route from before the lock; clear it so a
        // later hashchange/reload cannot reopen the Applications window.
        try {
            if (typeof history !== 'undefined' && history.replaceState && /(?:^#|&)app=/.test(location.hash || '')) {
                history.replaceState(null, '', location.pathname + location.search);
            }
        } catch (e) { /* history is best-effort; the explicit Home call is authoritative */ }
        try {
            this.home();
        } catch (error) {
            this._inputTrace(`unlock:home-error ${error && error.message ? error.message : error}`);
            console.error('[Nuxel] post-unlock Home failed:', error);
        }
    }

    /* A80: the credential surface (pattern/PIN/fingerprint) already verified
       against the root bridge.  Commit the same unlock transition the penguin
       path uses, and only after the bridge said the session is unlocked. */
    completeCredentialUnlock(instance, request) {
        return this._commitVerifiedUnlock(instance, request, (request && request.via) || 'credential');
    }

    /* A80: Settings can switch the lock mode or set a pattern while Home is
       locked; re-render the credential surface from the bridge truth. */
    refreshLockscreenAuth() {
        if (this.lockscreen && typeof this.lockscreen.refreshAuthMode === 'function') {
            return this.lockscreen.refreshAuthMode();
        }
        return Promise.resolve(null);
    }

    /* The ONLY path from the penguin gesture into the authoritative lock state.
       The active lockscreen instance consumes a one-shot gesture id, then this
       controller asks the native host for its acknowledgement before hiding the
       overlay.  A rejected/missing backend leaves the session locked. */
    unlockFromLockscreen(instance, request) {
        const ls = this.lockscreen;
        if (!ls || ls !== instance) {
            return Promise.resolve({ ok: false, error: 'inactive-lockscreen' });
        }
        if (!ls.acceptGestureUnlock || !ls.acceptGestureUnlock(request)) {
            return Promise.resolve({ ok: false, error: 'invalid-or-replayed-gesture' });
        }
        const via = (request && request.direct) ? 'swipe-direct' : 'penguin-gesture';
        return this._commitVerifiedUnlock(ls, request, via);
    }

    /* A84: the provider is the authority for the lock state, so the launcher
       must notice when it becomes locked without a local gesture (Settings,
       a console kill-lock, the native lock watcher).  Without this the two
       disagreed: the provider said locked while Home kept showing the desktop,
       and the next swipe was judged by a lock screen that was not up. */
    _reconcileLockFromProvider() {
        if (!this.lockscreen || this._lockReconcileRunning) return Promise.resolve(null);
        this._lockReconcileRunning = true;
        const epoch = this._lockStateEpoch || 0;
        const sec = window.NuxelSecurityLock;
        if (!sec || typeof sec.status !== 'function') {
            this._lockReconcileRunning = false;
            return Promise.resolve(null);
        }
        return Promise.resolve(sec.status()).then((st) => {
            this._lockReconcileRunning = false;
            if (epoch !== (this._lockStateEpoch || 0)) return null;
            if (!st || st.success !== true || typeof st.locked !== 'boolean') return null;
            // A native lock helper can commit even if the Home RPC reply is
            // lost. A confirmed locked observation settles the pending write;
            // an unlocked observation never cancels a requested local lock.
            if (this._lockWritePending) {
                if (st.locked === true) this._lockWritePending = false;
                return st;
            }
            /* The status RPC is released while the credential/keyring is still
               committing and can answer the previous (pre-unlock) state.  Do
               not re-lock the desktop from an answer that predates a verified
               unlock in this page: only a lock observed STARTING after the
               unlock may raise the overlay again. */
            if (this._lockReconcileIgnoreUntil && Date.now() < this._lockReconcileIgnoreUntil) return st;
            /* A provider "locked" alone must not raise the overlay: the panel
               may be off (the edge panel does not show the lockscreen), and
               the trusted native host can transiently publish locked:true
               (boot publication).  Require a KNOWN display=on before locking.
               A verified in-page unlock is already proof and is never
               overridden here; the reverse reconcile below handles the
               provider-unlocked case. */
            if (st.locked === true && !this._isLocked() &&
                this._lastDisplayOff === false &&
                !(window.__nuxelUnlockCommittedAt &&
                  Date.now() - window.__nuxelUnlockCommittedAt < 6000)) {
                this._inputTrace('lock:provider-locked-reconcile mode=' + (st.mode || '?'));
                this._lock('provider-authority');
            }
            if (typeof this._reconcileUnlocked === 'function') this._reconcileUnlocked(st);
            return st;
        }).catch(() => { this._lockReconcileRunning = false; return null; });
    }

    _startLockReconcile() {
        if (this._lockReconcileTimer) return;
        /* The overlay's local `locked` flag is presentation state.  If the root
           provider says the device is UNLOCKED (a verified credential already
           committed) while the overlay is still up, release the overlay.  This
           is the reverse of the re-lock reconcile above and the only recovery
           from a stale local flag. */
        const reconcileUnlocked = (st) => {
            this._lastProviderStatus = st;
            if (!st || st.success !== true || st.locked !== false || this._lockWritePending) return;
            const ls = this.lockscreen;
            if (!ls || !ls.isLocked()) return;
            if (this._lockReconcileIgnoreUntil && Date.now() < this._lockReconcileIgnoreUntil) {
                /* a fresh unlock may still be settling; check again next tick */
                return;
            }
            /* A slow credential submission is still in flight: releasing now
               would skip its commit.  Wait for it; a stuck busy from an older
               attempt must not block recovery forever. */
            if (!this._credentialBusySettled()) {
                const first = this._busyFirstSeen || (this._busyFirstSeen = Date.now());
                if (Date.now() - first < 12000) return;
            }
            this._busyFirstSeen = 0;
            this._inputTrace('lock:provider-unlocked-reconcile');
            this._unlock('provider-authority-unlocked');
        };
        this._reconcileUnlocked = reconcileUnlocked;
        this._credentialBusySettled = () => {
            const a = this.lockscreen && this.lockscreen.auth;
            return !(a && a.busy === true);
        };
        this._lockReconcileTimer = setInterval(() => {
            if (typeof document !== 'undefined' && document.body &&
                document.body.classList.contains('display-off')) return;
            this._reconcileLockFromProvider();
        }, 4000);
    }

    /* A84: ONE commit path for every verified unlock (direct swipe, PIN,
       pattern, fingerprint).  The credential/preset decision was already
       verified by the root bridge; this releases the native lock surface and
       performs the launcher transition, and never unlocks on a rejection. */
    _commitVerifiedUnlock(ls, request, via) {
        if (!ls || ls !== this.lockscreen) return Promise.resolve({ ok: false, error: 'inactive-lockscreen' });
        if (!ls.isLocked()) {
            return Promise.resolve({ ok: true, state: 'UNLOCKED', via: via });
        }
        const res = request && request.result;
        if (via !== 'swipe-direct' && (!res || res.unlocked !== true)) {
            return Promise.resolve({ ok: false, error: 'credential-not-verified' });
        }
        const commit = () => {
            if (this.lockscreen !== ls) return { ok: false, error: 'lockscreen-changed' };
            /* A verified credential (earlier attempt) may still show busy on
               the keypad; the commit must not be skipped because of it. */
            try { if (ls.auth) ls.auth.busy = false; } catch (e) {}
            if (!ls.isLocked()) {
                // The native host may already have released its own lock view.
                // The launcher still owns the visible Home transition.
                this._enterHomeAfterUnlock('penguin-host-event');
                return { ok: true, state: 'UNLOCKED', via: 'host-event' };
            }
            return this._unlock(via + '-verified');
        };
        /* A85: only the DIRECT lockhead swipe may release a swipe-mode lock.
           PIN/pattern/fingerprint already verified (res.unlocked === true)
           before this function runs, so they pass direct:false and the gate
           only confirms the provider's authoritative state. */
        const verify = () => {
            if (window.NuxelSecurityLock && window.NuxelSecurityLock.verifyUnlock) {
                return Promise.resolve(window.NuxelSecurityLock.verifyUnlock({
                    direct: via === 'swipe-direct',
                }));
            }
            return Promise.resolve({ ok: true, legacy: true });
        };
        /* The provider just verified this PIN/pattern/fingerprint, and the
           lock-state file it writes is the authority.  A single follow-up
           "locked:true" answer must not veto it: the bridge's own unlock
           status RPC legitimately rewrites locked:true while the lock surface
           is still up (the visible overlay's state GATES the native lock
           surface, see PIN unlock design), and an earlier "rate_limited" can
           linger from an attempt seconds ago.  So for a credentialed success
           the verified result (res.unlocked === true) is the proof; the
           provider is asked once for observation, and only a definitive
           non-rate-limit rejection of the CREDENTIAL (which cannot happen
           after res.unlocked === true) would veto. */
        /* The credential was verified by the root provider in THIS request
           (res.unlocked === true).  Confirm the provider wrote its authority
           file and release; never veto with a status read that is still
           settling (that made a correct PIN appear ignored and left Home
           gated). */
        const verifyCredential = async () => {
            /* The unlock request that produced res ALREADY verified and released
               the lock in the provider.  The follow-up status is an independent
               read that can itself rewrite the lock state while the keyring
               finishes, so it is used only as observation, never as a veto. */
            let observed = null;
            if (!(res && res.unlocked === true)) {
                observed = await verify().catch(() => null);
                if (observed && observed.ok !== true) {
                    for (let i = 0; i < 3 && !(observed && observed.ok === true); i++) {
                        await new Promise((r) => setTimeout(r, 350));
                        observed = await verify().catch(() => null);
                    }
                }
            }
            /* The credential RPC returned unlocked:true - the root provider
               itself verified and released the lock in that request.  The
               status RPC is a separate read that can itself rewrite the lock
               state while the keyring/commit finishes, so it may answer
               "locked" AFTER a verified unlock and must not veto it. */
            if (via !== 'swipe-direct' && res && res.unlocked === true) {
                this._inputTrace('unlock:verify-authoritative via=' + via +
                                 ' observed=' + ((observed && (observed.error || observed.detail)) || '-'));
                return { ok: true, via: 'credential-proof' };
            }
            return observed || { ok: false, error: 'credential-rejected' };
        };
        const nost = window.NuxelHost;
        if (nost && nost.available && typeof nost.action === 'function') {
            return verifyCredential().then((v) => {
                if (!v || v.ok !== true) {
                    this._inputTrace(`unlock:credential-rejected ${(v && (v.error || v.detail)) || 'unknown'}`);
                    return v || { ok: false, error: 'credential-rejected' };
                }
                return Promise.resolve(nost.action('unlock')).then((hr) => {
                    if (!hr || hr.ok === false) {
                        this._inputTrace(`unlock:backend-rejected ${(hr && (hr.error || hr.timeout)) || 'unknown'}`);
                        return { ok: false, error: 'backend-unlock-failed', backend: hr || null };
                    }
                    return commit();
                });
            }).catch((err) => {
                this._inputTrace(`unlock:backend-error ${err && err.message ? err.message : err}`);
                return { ok: false, error: 'backend-unlock-error' };
            });
        }
        /* VM/desktop launcher: there is no native lock surface to release. */
        return verifyCredential().then((v) => (v && v.ok === true) ? commit() : v);
    }

    _initLockscreen() {
        if (window.NuxelLockscreen) this.lockscreen = new window.NuxelLockscreen();
        /* Boot lock: the inline HTML gate left #lockscreen visible in phone
           launch mode (?boot=os), so mark the session locked. */
        if (this.lockscreen && this.lockscreen.el && !this.lockscreen.el.hidden) {
            this.lockscreen.show('boot');
        }
        // The provider initializes missing state on cold boot. A warm
        // WebView reload must not issue an explicit security/lock and undo a
        // previously authenticated session.
        const sec = window.NuxelSecurityLock;
        const bootEpoch = this._lockStateEpoch || 0;
        if (sec && typeof sec.call === 'function') {
            this._inputTrace('lockscreen:boot-ensure-state');
            const ask = (n) => Promise.resolve(sec.call('security', 'ensure-state', {})).then((st) => {
                if (st && st.success === true && typeof st.locked === 'boolean') return st;
                if (n <= 0 || bootEpoch !== (this._lockStateEpoch || 0)) return null;
                return new Promise((r) => setTimeout(r, 400)).then(() => ask(n - 1));
            });
            ask(10).then((st) => {
                if (bootEpoch !== (this._lockStateEpoch || 0)) return;
                if (!st || st.success !== true || typeof st.locked !== 'boolean') {
                    this._inputTrace('lockscreen:boot-authority-no-answer');
                    return;
                }
                const ls = this.lockscreen;
                if (!ls) return;
                if (st.locked === false) {
                    if (ls.isLocked() && !(ls.auth && ls.auth.busy === true)) {
                        this._unlock('boot-authority-unlocked');
                        this._inputTrace('lockscreen:boot-authority-unlocked');
                    }
                    return;
                }
                if (!ls.isLocked()) {
                    // Show provider truth without issuing another lock write.
                    this._setNavDock(false);
                    ls.show('boot-locked');
                }
                this._inputTrace('lockscreen:boot-locked mode=' + (st.mode || '?'));
            }).catch(() => {});
        }
        this._inputTrace(`lockscreen-controller version=a45.1 device=${window.NuxelHost && window.NuxelHost.available ? 'phone' : 'local'}`);
        if (this._isLocked()) this._setNavDock(false);
        // Portrait is the boot pose.  This runs only while the lockscreen is
        // actually up; a warm launcher reload does not rotate a live session.
        const bootLocked = !!(document.documentElement &&
            document.documentElement.classList &&
            document.documentElement.classList.contains('nuxel-boot-locked'));
        if (this._isLocked() || bootLocked) {
            this._applyBootOrientation();
        }
        this._watchDisplayForLock();
        this._watchForegroundVisibility();
        this._startLockReconcile();
        /* A84: the lock overlay is the boot state.  Its status read is async
           and was the ONLY thing consulted, so a slow/failed answer left the
           freshly booted launcher showing the desktop (silently unlocked)
           until something else locked it.  Once that read settles, the
           provider decides: still locked -> make sure the overlay is up;
           unlocked -> leave Home alone. */
        this._reconcileLockFromProvider();
    }

    /* Boot orientation contract (v0.7.7-beta).
       The owner asked for Nuxel to ALWAYS come up in portrait, up to and
       including the lockscreen; only after a successful unlock may the saved
       orientation mode take over again.  The bridge is the one owner of the
       compositor transform, so this only asks it to apply portrait and later
       restores the exact mode that was selected before boot. */
    _applyBootOrientation() {
        if (this._bootOrientationActive) return Promise.resolve(false);
        this._bootOrientationActive = true;
        this._bootOrientationPrevious = null;
        const b = (typeof bridge !== 'undefined' && bridge && typeof bridge.call === 'function')
            ? bridge : null;
        if (!b) return Promise.resolve(false);
        let current = null;
        return Promise.resolve(b.call('orientation', 'get', {})).then((st) => {
            if (st && st.success !== false) {
                current = st.mode || (st.state && st.state.mode) || null;
                // The daemon may already have applied the cold-boot portrait
                // hold and recorded the owner's pre-boot mode.  Prefer that
                // record over the now-portrait current mode.
                const recorded = st.boot_previous_mode || null;
                if (recorded && recorded !== 'portrait') this._bootOrientationPrevious = recorded;
                else if (current && current !== 'portrait') this._bootOrientationPrevious = current;
            }
            return b.call('orientation', 'set', { mode: 'portrait' });
        }).then((res) => {
            const display = (res && (res.display || res.compositor)) || {};
            const applied = !!(res && (res.applied === true || display.applied === true));
            this._inputTrace('boot-orientation portrait applied=' + (applied ? 1 : 0));
            return applied;
        }).catch((e) => {
            this._inputTrace('boot-orientation error ' + (e && e.message ? e.message : e));
            return false;
        });
    }

    _releaseBootOrientation() {
        if (!this._bootOrientationActive) return Promise.resolve(false);
        this._bootOrientationActive = false;
        const previous = this._bootOrientationPrevious;
        this._bootOrientationPrevious = null;
        if (!previous || previous === 'portrait') return Promise.resolve(false);
        const b = (typeof bridge !== 'undefined' && bridge && typeof bridge.call === 'function')
            ? bridge : null;
        if (!b) return Promise.resolve(false);
        return Promise.resolve(b.call('orientation', 'set', { mode: previous }))
            .then((res) => {
                this._inputTrace('boot-orientation released mode=' + previous +
                    ' success=' + (res && res.success === true ? 1 : 0));
                return !!(res && res.success === true);
            })
            .catch((e) => {
                this._inputTrace('boot-orientation release-error ' +
                    (e && e.message ? e.message : e));
                return false;
            });
    }

    /* Re-lock when the display actually powers down (idle timeout or Power),
       so waking always shows the lockscreen.  The ON->OFF transition locks;
       an unknown/stale OFF sample never does. */
    /* Owner-configurable "Lock after screen turns off" delay.  The canonical
       value lives in the display-timeout config document (lock_after_off_ms),
       the SAME document the Home Settings selector writes.  The secure default
       is 5 seconds: when the panel powers off it locks after this delay unless
       it wakes first.  Absent/unparseable config falls back to 5000 ms. */
    /* A failed/empty/ambiguous host reply is UNKNOWN, not DISPLAY_ON.
       Keep the last confirmed state; never toggle the desktop from an error. */
    _parseDisplayOff(r) {
        if (!r || r.ok !== true) return null;
        const t = r.text || r.value;
        if (typeof t !== 'string') return null;
        const off = /(^|[\s;])display=off([\s;]|$)/i.test(t) || /^DISPLAY_OFF\b/m.test(t);
        const on = /(^|[\s;])display=on([\s;]|$)/i.test(t) || /^DISPLAY_ON\b/m.test(t);
        return off === on ? null : off;
    }

    _scheduleDisplayOffLock() {
        this._clearDisplayOffLock();
        const generation = this._displayOffLockGeneration;
        const epoch = this._lockStateEpoch || 0;
        const now = () => typeof performance !== 'undefined' ? performance.now() : Date.now();
        const started = now();
        const current = () => generation === this._displayOffLockGeneration &&
            epoch === (this._lockStateEpoch || 0) && this._lastDisplayOff === true && !this._isLocked();
        const host = window.NuxelHost;
        const expire = async () => {
            this._displayOffLockTimer = null;
            if (!current()) return;
            // Do not commit an OFF timer after a wake that has not yet been
            // sampled by the periodic watcher. On read failure, a confirmed
            // OFF interval remains a fail-closed lock request.
            let off = null;
            if (host && host.available && typeof host.statusRead === 'function') {
                try { off = this._parseDisplayOff(await host.statusRead('wlfb-state')); } catch (e) {}
            }
            if (!current()) return;
            if (off === false) {
                this._clearDisplayOffLock();
                return;
            }
            this._lock('display-off');
        };
        const apply = (ms) => {
            if (!current()) return;
            const delay = typeof ms === 'number' && isFinite(ms) && ms >= 0 ? ms : 5000;
            this._inputTrace('lock:display-off-scheduled delay=' + delay);
            this._displayOffLockTimer = setTimeout(expire, Math.max(0, delay - (now() - started)));
        };
        if (host && host.available && typeof host.configGet === 'function') {
            let settled = false;
            const finish = (delay) => {
                if (settled) return;
                settled = true;
                clearTimeout(fallbackTimer);
                apply(delay);
            };
            const fallbackTimer = setTimeout(() => finish(5000), 1500);
            Promise.resolve().then(() => host.configGet('display-timeout')).then((r) => {
                if (!r || r.ok !== true) return finish(5000);
                try {
                    const doc = JSON.parse((r.text || r.value) || '{}');
                    finish(doc.lock_after_off_ms);
                } catch (e) { finish(5000); }
            }).catch(() => finish(5000));
        } else {
            apply(5000);
        }
    }

    _clearDisplayOffLock() {
        // Invalidate outstanding config reads AND an expiry read already in
        // flight. Clearing only the timer lets a late reply re-arm it.
        this._displayOffLockGeneration = (this._displayOffLockGeneration || 0) + 1;
        if (this._displayOffLockTimer != null) {
            clearTimeout(this._displayOffLockTimer);
            this._displayOffLockTimer = null;
        }
    }

    _watchDisplayForLock() {
        if (this._displayWatchStarted) return;
        this._displayWatchStarted = true;
        this._lastDisplayOff = null;
        this._wakeFromOff = false;
        // One periodic request at a time: an older OFF reply must never arrive
        // after a newer ON reply and hide the desktop again. Continue observing
        // while locked so a real wake can clear display-off CSS and resume
        // lockscreen indicators; this is not an authentication decision.
        const read = async () => {
            const epoch = this._lockStateEpoch || 0;
            try {
                const host = window.NuxelHost;
                if (!host || !host.available || typeof host.statusRead !== 'function') return;
                const off = this._parseDisplayOff(await host.statusRead('wlfb-state'));
                if (off === null) return;
                const previous = this._lastDisplayOff;
                /* A lock from the display edge leaves `previous` true
                 * across an explicit unlock. Consume one stale OFF sample
                 * after unlock so the next observed ON -> OFF transition
                 * can schedule a fresh lock. */
                if (off === true && !this._isLocked() && previous === true) {
                    this._lastDisplayOff = null;
                    this._clearDisplayOffLock();
                    return;
                }
                this._lastDisplayOff = off;
                document.body.classList.toggle('display-off', off);
                document.body.dataset.displayOff = off ? '1' : '0';
                if (!off) this._clearDisplayOffLock();
                if (off && previous !== true) {
                    this._wakeFromOff = false;
                    this._blurActiveField();
                    if (window.NuxelTouchKeyboard) window.NuxelTouchKeyboard.hide();
                    if (window.NuxelSystemMonitor && window.NuxelSystemMonitor.stop) window.NuxelSystemMonitor.stop();
                } else if (!off && previous === true && !this._isLocked() &&
                    window.NuxelSystemMonitor && window.NuxelSystemMonitor.configure) {
                    window.NuxelSystemMonitor.configure();
                }
                const woke = (previous === true && !off) ||
                    (previous !== false && !off && this._wakeFromOff === true);
                if (woke) {
                    this._wakeFromOff = false;
                    try {
                        document.dispatchEvent(new CustomEvent('nuxel:display-on'));
                        if (this.lockscreen && typeof this.lockscreen.refreshIndicators === 'function') {
                            this.lockscreen.refreshIndicators();
                        }
                        if (this._isLocked() && this.lockscreen && typeof this.lockscreen.show === 'function') {
                            this.lockscreen.show('display-on');
                        }
                        if (host.available && typeof host.action === 'function') {
                            Promise.resolve(host.action('force-redraw')).catch(() => {});
                        }
                    } catch (e) {}
                }
                // A verified, new ON->OFF edge starts the owner's delay,
                // including while an editable is focused. Epoch fencing
                // rejects a read begun before a newer lock/unlock.
                if (previous === false && off && !this._isLocked()) this._scheduleDisplayOffLock();
            } catch (e) {
                // Transport errors are not display transitions.
            } finally {
                // Retry even if the initial read failed; never overlap polls.
                this._displayWatchTimer = setTimeout(read,
                    this._lastDisplayOff === true ? 500 : 5000);
            }
        };
        read();
    }

    forward() {
        const frame = this.appSession.frame;
        try { if (frame && frame.contentWindow) frame.contentWindow.history.forward(); } catch (e) {}
    }

    stopLoading() {
        const frame = this.appSession.frame;
        try { if (frame && frame.contentWindow) frame.contentWindow.stop(); } catch (e) {}
    }

    reloadLauncher() {
        // PWNAGE-90000: one explicit reload lifecycle.  Mark the reload (so the
        // new document does not replay boot chrome), synchronously retire every
        // transient overlay that belongs to the old document, release input
        // capture, then reload after one frame.
        try { window.sessionStorage.setItem('nuxel:launcher-reload', String(Date.now())); } catch (e) {}
        try {
            this._dismissKeyboard();
            this._closeOverlays();
        } catch (e) {}
        try {
            document.querySelectorAll('#nuxel-reboot-overlay, .nuxel-reboot-overlay, #boot-splash, .toast, .pwa-app-status')
                .forEach((el) => { try { el.remove(); } catch (e) {} });

            if (window.NuxelImmersive) window.NuxelImmersive.reset();
            if (document.exitPointerLock) document.exitPointerLock();
            if (document.activeElement && document.activeElement.blur) document.activeElement.blur();
            document.body.classList.add('launcher-reloading');
        } catch (e) {}
        try {
            const host = window.NuxelHost;
            if (host && host.available && typeof host.action === 'function') {
                Promise.resolve(host.action('force-redraw')).catch(() => {});
            }
        } catch (e) {}
        const raf = window.requestAnimationFrame || ((fn) => setTimeout(fn, 16));
        raf(() => { try { window.location.reload(); } catch (e) {} });
    }

    /* Graceful close: ask the app/compositor to close, bound the wait, and
     * leave a CLOSING state visible in Recents when it refuses.  This never
     * force-kills. */
    gracefulCloseForeground(reason) {
        const app = this.appSession.app;
        if (!app) { this.home(); return Promise.resolve(false); }
        return this.gracefulCloseApp(app.id, reason || 'back-root');
    }

    gracefulCloseApp(appId, reason) {
        const app = (this.appSession.app && this.appSession.app.id === appId)
            ? this.appSession.app : (appRegistry.getApp(appId) || { id: appId, name: appId });
        const isForeground = !!(this.appSession.app && this.appSession.app.id === appId &&
            ['ACTIVE', 'LAUNCHING', 'CLOSING'].indexOf(this.appSession.state) >= 0);
        const surface = this.appSurfaces.get(appId);
        const frame = isForeground ? this.appSession.frame : (surface && surface.frame) || null;
        const session = this.sessions && this.sessions.get(appId);
        if (session) session.state = 'closing';
        if (isForeground) this._setAppState('CLOSING', app, frame);
        this._dismissKeyboard();
        /* A background PWA is not a native app merely because appSession does
           not currently point at its iframe.  Classify by the app contract and
           keep the stored surface so Recents can tear the PWA down correctly. */
        const native = app.type === 'native' || app.type === 'flatpak' || (isForeground && !frame);
        this._inputTrace(`app:graceful-start id=${appId} native=${native ? 1 : 0} reason=${reason || 'close'}`);
        if (native) {
            /* Exec/close take the launcher id: the bridge owns the id ->
               surface mapping (org.nuxel.Messages) in one place. */
            const target = app.id;
            const endpoint = isForeground ? '/api/v1/apps/close-foreground' : '/api/v1/apps/close';
            const payload = isForeground
                ? { app_id: 'org.nuxel.Home', source: reason || 'graceful-close' }
                : { app_id: target, source: reason || 'graceful-close' };
            return this._httpBridge('POST', endpoint, payload, 4000)
              .then(() => new Promise(resolve => setTimeout(resolve, 1200)))
              .then(() => this._httpBridge('GET', '/api/v1/windows/list', null, 3000))
              .then((list) => {
                const still = !!(list && Array.isArray(list.windows) && list.windows.some(w =>
                    w && !w.home && (w.app_id === target || w.app_id === app.id)));
                if (still) {
                    if (session) session.state = 'closing';
                    this._inputTrace(`app:graceful-timeout id=${appId} (swipe right to force-kill)`);
                    this._notifySessions();
                    return false;
                }
                this._finishGracefulClose(appId, reason);
                return true;
            }).catch(() => {
                if (session) session.state = 'closing';
                this._notifySessions();
                return false;
            });
        }
        // PWA: give the document one bounded turn to flush/cancel, then remove
        // the iframe.  There is no native process to leave hung in this case.
        try {
            if (frame && frame.contentWindow) {
                frame.contentWindow.postMessage({ type: 'nuxel:close-request' }, window.location.origin);
            }
        } catch (e) {}
        return new Promise(resolve => setTimeout(() => {
            this._finishGracefulClose(appId, reason);
            resolve(true);
        }, 250));
    }

    _finishGracefulClose(appId, reason) {
        if (this.appSession.app && this.appSession.app.id === appId) {
            this._closeAppSurface('graceful:' + (reason || 'close'));
            this.home();
        } else {
            if (this.sessions) this.sessions.close(appId);
            this._removeAppSurface(appId);
            this._notifySessions();
        }
    }

    _notifySessions() {
        try { document.dispatchEvent(new CustomEvent('nuxel:sessions-changed', { detail: this.sessions ? this.sessions.list() : [] })); } catch (e) {}
        try { if (window.recents && window.recents.isOpen && window.recents._render) window.recents._render(); } catch (e) {}
    }

    /* Force-kill is exactly the long-Back behaviour: release every keyboard,
     * focus, modal and compositor resource, then stop the app (never Home or a
     * daemon).  It is the explicit second-stage action in Recents. */
    forceKillForeground(reason) {
        const app = this.appSession.app;
        if (!app) return false;
        this._suppressBackUntil = Date.now() + 500;
        this._dismissKeyboard();
        const appId = app.id;
        const native = !this.appSession.frame || app.type === 'native' || app.type === 'flatpak';
        this._closeAppSurface('force:' + (reason || 'long-back'));
        if (native) {
            const target = app.nativeAppId || app.id;
            this._httpBridge('POST', '/api/v1/apps/force-close', {
                app_id: target, source: reason || 'long-back',
            }, 5000).catch(() => {});
        }
        this.home();
        this._inputTrace(`app:force-killed id=${appId} reason=${reason || 'long-back'}`);
        return true;
    }

    forceKillApp(appId, reason) {
        if (this.appSession.app && this.appSession.app.id === appId) return this.forceKillForeground(reason);
        const app = appRegistry.getApp(appId) || { id: appId };
        if (this.sessions) this.sessions.close(appId);
        this._removeAppSurface(appId);
        const target = appId;
        this._httpBridge('POST', '/api/v1/apps/force-close', {
            app_id: target, source: reason || 'recents-force',
        }, 5000).catch(() => {});
        this._notifySessions();
        this._inputTrace(`app:force-killed-background id=${appId}`);
        return true;
    }

    terminateForeground() {
        return this.forceKillForeground('long-back');
    }

    /* Public chrome controls used by immersive.js.  A PWA can hide the native
       dock as well as the DOM fallback; desktop/VM runs simply have no host. */
    setNavVisible(visible) {
        if (!this.appSession.app) { this._setNavDock(true); return; }
        this._setNavDock(!!visible);
    }

    /* Requested by a same-origin foreground app (Nuxel Doom).  The app remains
       the owner of its own content; this only changes launcher chrome. */
    setImmersive(on) {
        if (window.NuxelImmersive) window.NuxelImmersive.setImmersive(!!on);
    }

    /* Public, non-destructive keyboard dismissal for apps that never use text
       input.  Doom calls this on start/focus so the system OSK cannot linger. */
    dismissKeyboard() {
        this._dismissKeyboard();
    }

    isLocked() {
        return this._isLocked();
    }

    _setNavDock(visible) {
        // Fail closed: never map the native dock while the lockscreen is
        // active, even if a caller passes true during a race.
        if (visible && this._isLocked()) return;
        const host = window.NuxelHost;
        if (!host || !host.available || typeof host.action !== 'function') return;
        try { Promise.resolve(host.action(visible ? 'nav-show' : 'nav-hide')).catch(() => {}); }
        catch (e) { /* the native dock FIFO may not exist yet; next lock retries */ }
    }

    _keyboardVisible() {
        if (this._nativeKeyboardVisible) return true;
        try { if (window.NuxelTouchKeyboard && window.NuxelTouchKeyboard.visible()) return true; } catch (e) {}
        if (document.body && document.body.classList && document.body.classList.contains('touch-keyboard-open')) return true;
        const field = this._activeEditable();
        return !!(field && this._keyboardLikelyOpen);
    }

    _activeEditable() {
        let doc = document;
        for (let depth = 0; depth < 3; depth++) {
            const active = doc.activeElement;
            if (!active) return null;
            const tag = String(active.tagName || '').toUpperCase();
            if (tag === 'IFRAME') {
                try { doc = active.contentDocument; continue; } catch (e) { return null; }
            }
            if (active.isContentEditable) return active;
            if (tag === 'TEXTAREA') return active;
            if (tag === 'INPUT' && !/^(button|checkbox|radio|submit|reset|file|range|color)$/i.test(String(active.type || 'text'))) return active;
            return null;
        }
        return null;
    }

    _blurActiveField() {
        try {
            const field = this._activeEditable();
            if (field && typeof field.blur === 'function') field.blur();
            const sel = window.getSelection && window.getSelection();
            if (sel && sel.removeAllRanges) sel.removeAllRanges();
        } catch (e) { /* losing focus is best-effort and must never break lock */ }
    }

    _dismissKeyboard() {
        // Preserve the typed value: blur only, never clear the field.  This is
        // intentionally synchronous so Home cannot raise the desktop in the
        // same frame as an still-focused input surface.
        try { this._blurActiveField(); } catch (e) {}
        try {
            const active = document.activeElement;
            if (active && active !== document.body && typeof active.blur === 'function') active.blur();
        } catch (e) {}
        try {
            if (window.NuxelTouchKeyboard && typeof window.NuxelTouchKeyboard.hide === 'function') {
                window.NuxelTouchKeyboard.hide();
            }
        } catch (e) {}
        this._keyboardLikelyOpen = false;
        this._nativeKeyboardVisible = false;
        // A PWA/Home keyboard is closed by the blur above.  Only a native
        // top-level app needs the compositor focus bounce, and that helper now
        // restores the same app instead of raising Home over it.
        try {
            const app = this.appSession.app;
            const nativeForeground = !!(app && !this.appSession.frame &&
                (app.type === 'native' || app.type === 'flatpak'));
            const host = window.NuxelHost;
            if (nativeForeground && host && host.available && typeof host.action === 'function') {
                Promise.resolve(host.action('hide-keyboard')).catch(() => {});
            }
        } catch (e) {}
        try { window.dispatchEvent(new CustomEvent('nuxel:dismiss-keyboard')); } catch (e) {}
    }

    openHomeSettings() {
        this._closeOverlays();
        if (window.NuxelHomeSettings) window.NuxelHomeSettings.open();
    }
}

// The offline regression harness instantiates this class without a browser.
try { window.NuxelHome = NuxelHome; } catch (e) { /* non-window test context */ }

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', () => {
    /* A fresh document after a compositor/session restart must not wait for
       the first security RPC to mint its page token: mint it as soon as the
       launcher (top frame) is live, so the first PIN/pattern attempt verifies
       instead of returning lock-provider-unavailable. */
    try {
        const nb = window.NuxelBridge;
        if (nb && typeof nb._appBoundToken === 'function') {
            /* Mint immediately AND after the version pin settles: the posted
               token is consumed by the native relay whose reply may race this
               document's own the init. */
            nb._appBoundToken().catch(() => {});
            setTimeout(() => { nb._appBoundToken().catch(() => {}); }, 2500);
        }
    } catch (e) {}
    window.nuxel = new NuxelHome();
    try { window.nuxelHome = window.nuxel; } catch (e) {}
    /* Same-origin PWA iframes (and hardware-button remapping) resolve the
       launcher controller through window.root in the Nuxel builds.  The
       native host's `launch <id>` hook runs window.appRegistry.launchApp(),
       whose native path dispatches `native:launch` on document - a listener
       only this controller has.  Without window.root a console/hardware
       launch reached the registry but never the launcher: the app did not
       start.  Expose the live controller (single instance above). */
    try { window.root = window.nuxel; } catch (e) {}
    /* Read-only evidence for the launch path: if a native launch fails, this
       shows the exact refusal the bridge returned (the toast alone was
       transient). */
    try {
        window.nuxelLastLaunch = function () {
            return { refused: window.__nuxelLastLaunchRefusal || null };
        };
    } catch (e) {}
    // Single-instance guard: a second app.js evaluation (host reload, WebKit
    // bfcache restore) must never leave two controllers fighting over the
    // foreground session; the last installed instance wins.
    try { window.nuxelHomeController = window.nuxel; } catch (e) {}
    /* Read-only health probe for the console: whether a credential result can
       actually reach the security provider right now. */
    try {
        window.nuxelSecurityProbe = function () {
            const sec = window.NuxelSecurityLock;
            if (!sec || typeof sec.status !== 'function') return Promise.resolve({ success: false, error: 'no-security-lock' });
            return Promise.resolve(sec.status()).then((st) => {
                const keep = st || {};
                return { success: keep.success !== false, locked: keep.locked === true,
                         mode: String(keep.mode || ''), error: String(keep.error || '') };
            });
        };
    } catch (e) {}
    /* Root-console unlock probe surface (same code path as the on-screen PIN
       keypad: onUnlock -> completeCredentialUnlock -> bridge verification).
       Extends the host's ui-eval grammar with '+'/'-' characters only; the
       launcher applies it. */
    try {
        window.nuxelPinUnlock = function (pin) {
            const ls = window.nuxel && window.nuxel.lockscreen;
            const auth = ls && ls.auth;
            if (!auth || typeof auth.unlockWithPin !== 'function') return Promise.resolve({ ok: false, error: 'no-auth' });
            return Promise.resolve(auth.unlockWithPin(String(pin || '')))
                .then((r) => ({ ok: !!(r && r.ok), error: (r && r.error) || null }))
                .catch((e) => ({ ok: false, error: String(e && e.message || e) }));
        };
        window.nuxelAuthPanelOpen = function () {
            const ls = window.nuxel && window.nuxel.lockscreen;
            return !!(ls && ls.auth && ls.auth.isPanelOpen && ls.auth.isPanelOpen());
        };
    } catch (e) {}
    // Geometry is restored on the event that proves Home is ready, not after
    // a guessed delay.  Orientation/resize are also first-class events because
    // WebKit can cache 100dvh across a rotation.
    document.addEventListener('nuxel:home-ready', (ev) => {
        try { window.nuxel.restoreGeometry('home-ready-event:' + ((ev && ev.detail && ev.detail.reason) || '')); } catch (e) {}
    });
    const onViewportChange = (why) => {
        const raf = window.requestAnimationFrame || ((fn) => setTimeout(fn, 0));
        raf(() => raf(() => { try { window.nuxel.restoreGeometry(why); } catch (e) {} }));
    };
    window.addEventListener('orientationchange', () => onViewportChange('orientationchange'));
    if (window.visualViewport) window.visualViewport.addEventListener('resize', () => onViewportChange('visual-viewport-resize'));
    window.addEventListener('resize', () => onViewportChange('window-resize'));
    // Same-origin app iframes (Settings, Cleanup, DevMgmt, Nuxtore, Root
    // Control) call this to return Home.  It did not exist anywhere, so their
    // own Close buttons fell through and did nothing (A34 owner test).
    window.NuxelLauncherClose = () => {
        if (window.nuxel) window.nuxel._closeOverlays();
    };
});
