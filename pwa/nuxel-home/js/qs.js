// Nuxel Home - Quick Settings Panel
// Manages the quick settings toggles: radios, privacy and connection state.
//
// Removed by owner request (2026-11-12):
//   * the Settings tile  -> Settings is launched from Home
//   * the Verbose boot tile -> the switch lives in Settings -> Developer
// The verbose-boot store/sync helpers below remain because the Settings panel
// writes the same durable document (`nuxelctl verbose-boot …`,
// /etc/nuxel/boot/verbose-boot.json); only the QS tile is gone.

// PWNAGE-96000: bounded, event-only diagnostics.  It emits one line per
// open/close/provider-sync transition through the existing nuxelDiag channel;
// there is no timer and no user data (no SSID, address, credential or path).
function nuxelPerfDiag(tag, fields) {
    try {
        const line = tag + ' ' + JSON.stringify(fields || {});
        const diag = window.webkit && window.webkit.messageHandlers &&
            window.webkit.messageHandlers.nuxelDiag;
        if (diag) diag.postMessage(line);
        else if (console && console.log) console.log('[perf] ' + line);
    } catch (e) { /* diagnostics must never break the panel */ }
}

class QuickSettings {
    // A missing Wi-Fi field is NOT evidence that the radio is off.  Only an
    // explicit NetworkManager WirelessEnabled false (or wifi_state=disabled)
    // may render OFF; everything else stays CHECKING/UNKNOWN.
    static wifiRadioState(network) {
        if (!network || typeof network !== 'object') return null;
        if (typeof network.wifi_enabled === 'boolean') return network.wifi_enabled;
        if (network.wifi_state === 'disabled') return false;
        if (network.wifi_connected === true) return true;
        if (['internet', 'connected', 'enabled_disconnected', 'connecting', 'associating']
            .includes(network.wifi_state)) return true;
        return null;
    }

    // Link state is deliberately separate from radio state.  A radio can be ON
    // while no network is connected, and that must not turn the tile OFF.
    static wifiLinkState(network) {
        if (!network || typeof network !== 'object') return null;
        if (['disabled', 'unavailable', 'unmanaged'].includes(network.wifi_state)) return false;
        if (['internet', 'connected'].includes(network.wifi_state)) return true;
        if (typeof network.wifi_connected === 'boolean') return network.wifi_connected;
        if (network.type === 'wifi' && network.connected === true) return true;
        return null;
    }

    // Serving-link quality 1..4 for the Wi-Fi arc fan.  Returns null for
    // unknown; callers fall back to the number of green rings the bar draws.
    // Without "green counts bars", a strong link at 1 bar looked disconnected.
    static wifiLevel(network) {
        if (!network || typeof network !== 'object') return null;
        if (QuickSettings.wifiLinkState(network) !== true) return null;
        // ?? (not ||) so an explicit null strength is treated as UNKNOWN
        // rather than falling through to the legacy `signal` placeholder.
        let raw = Number(network.wifi_strength ?? network.wifi_quality ?? network.signal);
        if (!Number.isFinite(raw) || raw < 0) return null;
        // NM Strength is 0..100.  Providers that report an integer bar LEVEL
        // instead use 0..4; scale those to a percentage before bucketing.
        if (raw <= 4) raw = raw * 25;
        return raw >= 75 ? 4 : raw >= 50 ? 3 : raw >= 25 ? 2 : 1;
    }

    // Cellular: CS registered OR IMS registered (LTE routinely denies CS and
    // carries voice + SMS over IMS).  `signal_bars` 1..4 comes from RSRP quality
    // when fresh.  Mirrors status-bar.js so both surfaces agree.
    static cellularState(status) {
        const cell = (status && status.cellular) || null;
        if (!cell) return { registered: null, bars: null, ims: null };
        const modem = (status && status.modem) || {};
        const ims = cell.ims_registered === true;
        const cs = cell.cs_registered === true;
        const modemOk = modem.connected === true;
        let registered = (cs || ims || modemOk);
        if (cell.connected === true) registered = true;
        if (modem.sim_present === false || modem.sim === 'absent') registered = false;
        let bars = null;
        if (registered) {
            const q = Number(cell.valid === false ? NaN : cell.quality);
            if (Number.isFinite(q) && q >= 0) bars = q >= 75 ? 4 : q >= 50 ? 3 : q >= 25 ? 2 : 1;
        }
        return { registered, bars, ims, cs };
    }

    constructor() {
        this.panel = document.getElementById('quick-settings');
        // PWNAGE-94000: ONE top-bar state machine.
        //   0 TOPBAR_HIDDEN   (no panel; an immersive app may also hide the bar)
        //   1 TOPBAR_STANDARD (desktop bar visible, panel closed)
        //   2 TOPBAR_EXPANDED (Quick Settings tiles)
        //   3 TOPBAR_EXTENDED (details + notification list)
        // Opening is progressive, closing is atomic: any upward gesture goes
        // straight to 0 (no per-level reverse walk).
        this.level = 0;
        this.expanded = false;
        this.extended = false;
        this.isOpen = false;
        this.shadeState = 'hidden';
        // The DOM-free machine is the single owner of level transitions.
        this.machine = (typeof window !== 'undefined' && window.NuxelTopBarMachine)
            ? new window.NuxelTopBarMachine() : null;
        // null means UNKNOWN/CHECKING, never a fabricated OFF.
        this.state = {
            wifi: null,
            bluetooth: false,
            mobile: false,
            location: false,
            dnd: null,
            flashlight: false,
            rotate: false,
            nfc: null,
            fingerprint: null,
            camera: null,
            microphone: null,
        };
        this.privacy = { nfc: null, fingerprint: null, camera: null, microphone: null };
        this._privacyGeneration = 0;
        this._privacyInFlight = false;
        this.wifiConnected = null;
        this._labelNames = {
            wifi: 'WiFi', bluetooth: 'Bluetooth', mobile: 'Mobile', location: 'Location',
            'usb-tether': 'USB Tether', 'bt-tether': 'BT Tether',
            hotspot: 'Hotspot', 'edge-lighting': 'Edge', dnd: 'DND', flashlight: 'Flash',
            rotate: 'Rotate', vpn: 'VPN', zerotier: 'ZT', penguru: 'PenGuru', tor: 'Tor', nfc: 'NFC',
            fingerprint: 'Finger', firewall: 'Firewall', camera: 'Cam',
            microphone: 'Mic', paranoid: 'Para'
        };
        this._init();
    }

    _init() {
        this._bindEvents();
        this._bindIconAssets();
        // Radios can come up a beat after the launcher.  Sync once at startup
        // so the Wi-Fi tile reflects live NetworkManager state without ever
        // inventing a false OFF from the pre-flight placeholder.
        this._syncState();
        // PWNAGE-110002: the Hotspot tile is normally mounted by _bindEvents;
        // this makes mounting independent of that incidental call so the tile
        // can never come up missing/greyed because a panel init path was
        // skipped.  It is idempotent (the builder has no addEventListener
        // duplicate guard, so _buildHotspotTile is only called once).
        this._mountConnectionTiles();
    }

    // Mount the USB/hotspot tiles exactly once.  _bindEvents also calls the USB
    // builder (which mounts the hotspot tile); guard with a private flag so a
    // second init cannot bind the click handler twice (the A44 duplicate-tile
    // regression).
    _mountConnectionTiles() {
        if (this._connectionTilesMounted) return;
        this._connectionTilesMounted = true;
        this._buildUsbTetherTile();
    }

    // One decode/error owner for custom tile artwork.  The label remains usable
    // if a PNG is missing, and the browser's broken-image glyph is suppressed.
    // Re-opening Quick Settings reuses these nodes, so no second renderer is
    // created (the A44 duplicate-icon regression).
    _bindIconAssets() {
        if (this._iconAssetsBound) return;
        this._iconAssetsBound = true;
        document.querySelectorAll('#quick-settings .qs-item img.qs-icon').forEach(img => {
            const mark = () => {
                img.dataset.iconState = 'failed';
                img.hidden = true;
            };
            img.addEventListener('load', () => { img.dataset.iconState = 'loaded'; img.hidden = false; });
            img.addEventListener('error', mark);
            if (img.complete) {
                if (img.naturalWidth > 0) img.dataset.iconState = 'loaded';
                else mark();
            }
        });
    }

    _bindEvents() {
        // Provider diagnostics belong in titles/toasts.  Tile labels remain a
        // stable one-word/two-word control surface while state is conveyed by
        // the blue glow and data-enabled styling.
        if (window.MutationObserver) {
            this._labelObserver = new MutationObserver(() => this._normalizeLabels());
            this._labelObserver.observe(this.panel, { childList: true, subtree: true, characterData: true });
        }
        // PWNAGE-90000 direction-aware contract:
        //   closed + down                 -> compact shade
        //   compact + down                -> expanded Quick Settings
        //   compact/expanded + up         -> closed (upward dismiss always)
        //   expanded + down               -> stays expanded; Show More alone
        //                                    reveals connection details
        // `revealed` means the compact status bar was already revealed by the
        // fullscreen top-edge gesture; the next down pull opens expanded QS.
        document.addEventListener('gesture:qs', (ev) => {
            const direction = ev && ev.detail && ev.detail.direction;
            const revealed = !!(ev && ev.detail && ev.detail.revealed);
            this.pull(direction, { revealed });
        });
        this._bindPullGesture();
        this._normalizeLabels();

        // Individual toggle clicks
        const toggles = ['wifi', 'bluetooth', 'mobile', 'location', 'dnd', 'flashlight', 'rotate',
                         'nfc', 'fingerprint', 'camera', 'microphone', 'vpn', 'zerotier', 'penguru',
                         'tor', 'paranoid'];
        toggles.forEach(id => {
            const el = document.getElementById(`qs-${id}`);
            if (el) {
                el.addEventListener('click', () => {
                    this._toggle(id);
                });
            }
        });

        // A49: long-press the rotate tile for the seven-mode menu.
        const rotateTile = document.getElementById('qs-rotate');
        if (rotateTile) {
            rotateTile.addEventListener('contextmenu', (ev) => { ev.preventDefault(); this._openRotateMenu(); });
            let rt = null, rf = false;
            rotateTile.addEventListener('pointerdown', () => { rf = false; rt = setTimeout(() => { rf = true; this._openRotateMenu(); }, 600); });
            rotateTile.addEventListener('pointerup', () => { if (rt) clearTimeout(rt); if (rf) { /* swallow the click after a long-press */ rotateTile.dataset.longpress = 'true'; setTimeout(() => delete rotateTile.dataset.longpress, 400); } });
            rotateTile.addEventListener('pointerleave', () => { if (rt) clearTimeout(rt); });
        }

        // The verbose-boot switch lives only in Settings -> Developer.  It is
        // deliberately NOT a Quick Settings tile (owner request): this panel is
        // for radios/privacy, not boot diagnostics.
        // PWNAGE-107000: USB networking / tethering tile.
        this._mountConnectionTiles();

        const expandBtn = document.getElementById('qs-expand-toggle');
        if (expandBtn) expandBtn.addEventListener('click', (ev) => {
            ev.stopPropagation();
            if (this.expanded) this.collapseOrClose(); else this.expand();
        });

        // PWNAGE-103000: Edge panel + Edge lighting.  Both are real surfaces:
        // the panel opens the canonical app/notification sidebar; the lighting
        // tile previews the display effect (long-press = on/off) and never
        // touches the torch or any notification state.
        const edgePanelTile = document.getElementById('qs-edge-panel');
        if (edgePanelTile) {
            edgePanelTile.addEventListener('click', () => {
                this.close();
                if (window.NuxelEdgeLighting && window.NuxelEdgeLighting.togglePanel) {
                    window.NuxelEdgeLighting.togglePanel('left');
                }
            });
        }
        this._buildEdgeLightingTile();

        // No Settings tile: the owner reaches Settings from the home screen.
    }

    _normalizeLabels() {
        Object.keys(this._labelNames).forEach((id) => {
            // The location tile's label is owned by _syncLocation (off / on /
            // GNSS fix / searching states carry a second line).  Normalizing it
            // here would stomp the state suffix on every mutation because the
            // panel-wide MutationObserver fires on our own write.
            if (id === 'location') return;
            const label = document.querySelector('#qs-' + id + ' .qs-label');
            if (label && label.textContent !== this._labelNames[id]) label.textContent = this._labelNames[id];
        });
    }

    // ---- A33: boot diagnostics --------------------------------------------
    // ONE tile drives the SAME durable document the Settings app and
    // `nuxelctl verbose-boot …` write:
    //   tap        -> verbose boot on/off   (show the boot log on the glass)
    //   long press -> cycle the animation policy  standard -> short -> off
    // The tile label always names the EFFECTIVE animation policy and its reason,
    // so the precedence rule (off > short > verbose_boot > standard) is visible
    // in the panel instead of being a surprise after a reboot.
    _buildVerboseBootTile() {
        // RETIRED from Quick Settings (owner request).  The toggle moved to
        // Settings -> Developer and the tile is no longer created; this method
        // is kept as the single documented no-op entry point so any older
        // caller cannot resurrect the tile by accident.
        return;
    }

    _buildEdgeLightingTile() {
        const tile = document.getElementById('qs-edge-lighting');
        const api = window.NuxelEdgeLighting;
        if (!tile || !api) return;
        const sync = () => {
            const st = api.status ? api.status() : null;
            const cfg = (st && st.settings) || api.getSettings();
            const on = !!cfg.enabled;
            tile.dataset.enabled = on ? 'true' : 'false';
            const label = tile.querySelector('.qs-label');
            if (label) label.textContent = 'Edge';
            tile.title = 'Edge lighting: ' + (api.EFFECT_LABELS[cfg.effect] || cfg.effect) +
                (on ? ' (tap = preview, long-press = off)' : ' (off; tap = preview, long-press = on)') +
                ' \u00b7 AMOLED display effect, not an LED';
        };
        tile.addEventListener('click', () => {
            if (this._elLongPressFired) { this._elLongPressFired = false; return; }
            const cfg = api.getSettings();
            api.preview(cfg.effect);
            this._osdNotice('Edge lighting preview: ' + (api.EFFECT_LABELS[cfg.effect] || cfg.effect));
        });
        this._bindLongPress(tile, () => {
            this._elLongPressFired = true;
            const cfg = api.getSettings();
            api.applySettings({ enabled: !cfg.enabled }).then((res) => {
                this._osdNotice(cfg.enabled ? 'Edge lighting off' : 'Edge lighting on');
                sync();
            });
        });
        sync();
        document.addEventListener('nuxel:edge-lighting-changed', sync);
    }

    // ---- PWNAGE-107000: USB networking / tethering ------------------------
    // One tile drives the dedicated /api/v1/usb-net helper:
    //   tap        -> toggles the current mode off/on (usbnet when turning on)
    //   long press -> cycles  off -> usbnet -> tether -> off
    // The label always reports the REAL helper state; a provider error or a
    // missing kernel function is shown honestly and never painted as ON.
    _buildUsbTetherTile() {
        // Two separate controls, because USB SSH and Internet tethering are
        // different features:
        //   #qs-usb-net    local USB Ethernet/SSH (gadget composition)
        //   #qs-usb-tether Internet sharing to the attached computer
        //   #qs-hotspot    Wi-Fi AP, only when the driver advertises AP mode
        // Every tile renders provider read-back; unsupported/unknown is never
        // painted as ON.
        this._buildUsbNetTile();
        this._buildUsbSharingTile();
        this._buildHotspotTile();
        this._buildBtTetherTile();
    }

    _usbTileDefaults(tile, checkingText) {
        const label = tile.querySelector('.qs-label');
        if (label) label.innerHTML = checkingText;
        tile.dataset.enabled = 'unknown';
    }

    _buildUsbNetTile() {
        const tile = document.getElementById('qs-usb-net');
        if (!tile) return;
        const LABELS = { off: 'USB Net', usbnet: 'USB Net', tether: 'USB Net' };
        const _setState = (st) => {
            const active = !!(st && st.active);
            tile.dataset.mode = active ? (st.mode || 'usb_network') : 'off';
            tile.dataset.enabled = active ? 'true' : 'false';
            const label = tile.querySelector('.qs-label');
            // Provider read-back only: a configfs composition is not "on"
            // unless the owner recorded a live interface; SSH is only shown
            // verified when the tri-link probe actually authenticated.
            const ssh = (st && st.ssh) || 'unverified';
            let text = active ? 'on' : 'off';
            if (active && ssh === 'authenticated') text = 'ssh';
            else if (active && ssh === 'link-up-unverified') text = 'link';
            if (label) label.innerHTML = 'USB Net<br>' + text;
            tile.title = active
                ? 'USB network active on ' + (st.interface || '?') + ' (' + (st.function || 'ecm') +
                  ', ACM preserved). SSH: ' + ssh + '. Tap = off.'
                : 'USB network off. Tap = enable local USB Ethernet/SSH. This does not share Internet.';
        };
        const _sync = async () => {
            this._usbTileDefaults(tile, 'USB Net<br>checking');
            try {
                const r = await bridge.call('usb-net', 'status', {});
                // Augment with the read-only tri-link probe; never invent SSH.
                try {
                    const tl = await bridge.call('system', 'tri-link', {});
                    const usb = (tl && ((tl.transports && tl.transports.usb) || tl.usb)) || {};
                    if (r && r.active && usb) {
                        r.ssh = usb.status === 'READY' ? 'authenticated'
                              : (usb.status === 'LINK_UP_UNVERIFIED' ? 'link-up-unverified' : 'unverified');
                    }
                } catch (e2) {}
                if (r && r.success === false) {
                    tile.dataset.enabled = 'unknown';
                    const l = tile.querySelector('.qs-label'); if (l) l.innerHTML = 'USB Net<br>error';
                    tile.title = 'USB network provider error: ' + ((r.error || r.detail) || 'unknown');
                    return;
                }
                _setState(r);
            } catch (e) {
                const l = tile.querySelector('.qs-label'); if (l) l.innerHTML = 'USB Net<br>unavail';
                tile.dataset.enabled = 'unknown';
            }
        };
        const _apply = async (mode) => {
            if (tile.dataset.enabled === 'busy') return;
            tile.dataset.enabled = 'busy';
            const l = tile.querySelector('.qs-label'); if (l) l.innerHTML = 'USB Net<br>busy';
            try {
                const r = await bridge.call('usb-net', 'set-mode', { mode: mode, function: 'ecm' });
                if (r && r.success) {
                    this._osdNotice(mode === 'off' ? 'USB networking off' : 'USB networking on');
                } else {
                    this._osdNotice('USB network ' + mode + ' failed: ' +
                        ((r && (r.error || r.last_error || r.detail)) || 'helper did not confirm'));
                }
            } catch (e) {
                this._osdNotice('USB network: provider unavailable');
            }
            await _sync();
        };
        tile.addEventListener('click', () => {
            if (this._utLongPressFired) { this._utLongPressFired = false; return; }
            _apply((tile.dataset.mode || 'off') === 'off' ? 'usbnet' : 'off');
        });
        _sync();
        document.addEventListener('nuxel:usb-net-changed', _sync);
    }

    _buildUsbSharingTile() {
        const tile = document.getElementById('qs-usb-tether');
        if (!tile) return;
        let enabled = false;
        // USB tether follows the SAME generic data-enabled colour contract as
        // every other Quick Settings toggle (theme accent ON, muted OFF).  The
        // blue/green treatment is reserved for the top status-bar glyph only.
        const _sync = async () => {
            tile.dataset.enabled = 'unknown';
            tile.dataset.tether = 'off';
            const l = tile.querySelector('.qs-label'); if (l) l.innerHTML = 'Tether<br>checking';
            try {
                const r = await bridge.call('usb-tether', 'status', {});
                if (!r || r.success === false) {
                    tile.dataset.enabled = 'unsupported';
                    tile.dataset.tether = 'off';
                    if (l) l.innerHTML = 'Tether<br>unknown';
                    tile.title = 'USB tether status unavailable: ' + ((r && (r.error || r.detail)) || 'provider error');
                    return;
                }
                enabled = !!r.enabled;
                tile.dataset.enabled = enabled ? 'true' : 'false';
                const connected = enabled && r.internet_verified === true;
                tile.dataset.tether = !enabled ? 'off' : (connected ? 'connected' : 'on');
                if (l) l.innerHTML = 'Tether<br>' + (!enabled ? 'off' : (connected ? 'linked' : 'on'));
                tile.title = enabled
                    ? 'Sharing ' + (r.upstream || '?') + ' over USB. Host Internet verified: ' +
                      (r.internet_verified ? 'yes' : 'no') + '. Tap = stop.'
                    : 'USB Internet tethering off. Tap = share the first usable upstream.';
            } catch (e) {
                tile.dataset.enabled = 'unknown';
                tile.dataset.tether = 'off';
                if (l) l.innerHTML = 'Tether<br>unavail';
            }
        };
        tile.addEventListener('click', async () => {
            if (tile.dataset.enabled === 'busy') return;
            tile.dataset.enabled = 'busy';
            const l = tile.querySelector('.qs-label'); if (l) l.innerHTML = 'Tether<br>busy';
            try {
                // Explicit tap.  When the local USB link is off, this is the one
                // owner action that enables the USB network composition AND the
                // Internet share; when sharing is on it only stops the share.
                const r = enabled
                    ? await bridge.call('usb-tether', 'stop', {})
                    : await bridge.call('usb-net', 'enable-for-host', {});
                if (!r || r.success === false) {
                    this._osdNotice('USB tether failed: ' +
                        ((r && (r.error || r.detail)) || 'provider did not confirm'));
                } else {
                    this._osdNotice(enabled ? 'USB tethering off' :
                        'USB tethering on' + (r.internet_verified ? ' (Internet verified)' : ' (not yet verified)'));
                }
            } catch (e) {
                this._osdNotice('USB tether: provider unavailable');
            }
            await _sync();
        });
        _sync();
    }

    _buildBtTetherTile() {
        const tile = document.getElementById('qs-bt-tether');
        if (!tile) return;
        /* Bluetooth tether follows the SAME generic data-enabled colour
         * contract as every other Quick Settings toggle (theme accent ON,
         * muted OFF).  The blue/green treatment is reserved for the top
         * status-bar glyph only. */
        let enabled = false, supported = null, confirmed = false, clients = 0;
        let tapInFlight = false, busySince = 0;
        const BUSY_STALE_MS = 25000, CALL_TIMEOUT_MS = 4000;
        const timed = (promise, ms) => new Promise((resolve) => {
            let done = false;
            const timer = setTimeout(() => { if (done) return; done = true;
                resolve({ success: false, error: 'bt-tether provider timeout', error_code: 'TIMEOUT' }); }, ms || CALL_TIMEOUT_MS);
            Promise.resolve(promise).then((v) => { if (done) return; done = true; clearTimeout(timer); resolve(v); },
                (e) => { if (done) return; done = true; clearTimeout(timer);
                    resolve({ success: false, error: String((e && e.message) || e), error_code: 'PROVIDER_ERROR' }); });
        });
        const paint = () => {
            const l = tile.querySelector('.qs-label'); if (!l) return;
            if (supported === false) {
                l.innerHTML = 'BT Tether<br>n/a';
                tile.dataset.enabled = 'unsupported';
                tile.dataset.tether = 'off';
                tile.title = 'Bluetooth tethering UNSUPPORTED';
                return;
            }
            const connected = enabled && clients > 0;
            tile.dataset.tether = !enabled ? 'off' : (connected ? 'connected' : 'on');
            l.innerHTML = 'BT Tether<br>' + (!enabled ? 'off'
                : connected ? (clients + (clients === 1 ? ' client' : ' clients')) : 'on');
            tile.dataset.enabled = enabled ? 'true' : 'false';
            tile.title = !enabled ? 'Tap to start Bluetooth tethering'
                : connected ? ('Bluetooth tethering active - ' + clients + ' client(s)')
                : 'Bluetooth tethering active - no client connected';
        };
        const _sync = async () => {
            const stale = tile.dataset.enabled === 'busy' && busySince && (Date.now() - busySince) > BUSY_STALE_MS;
            if (tapInFlight || (tile.dataset.enabled === 'busy' && !stale)) return;
            const l = tile.querySelector('.qs-label');
            if (!confirmed && l) l.innerHTML = 'BT Tether<br>checking';
            const r = await timed(bridge.call('network', 'bluetooth-tether-status', {}));
            if (r && r.success !== false) {
                supported = !!(r.supported !== false);
                if (supported) {
                    enabled = !!r.enabled;
                    confirmed = true;
                    const n = Number(r.clients);
                    clients = (enabled && Number.isFinite(n) && n > 0) ? n : 0;
                } else { enabled = false; clients = 0; }
                paint();
                return;
            }
            if (confirmed) paint();
            else if (l) l.innerHTML = 'BT Tether<br>off';
        };
        tile.addEventListener('click', async () => {
            if (!bridge || typeof bridge.call !== 'function') { this._osdNotice('BT tether: provider unavailable'); return; }
            if (tapInFlight) return;
            tapInFlight = true;
            busySince = Date.now();
            tile.dataset.enabled = 'busy';
            try {
                const res = enabled
                    ? await timed(bridge.call('network', 'bluetooth-tether-stop', {}))
                    : await timed(bridge.call('network', 'bluetooth-tether-start', {}));
                if (!res || res.success === false) {
                    this._osdNotice('BT tether failed: ' + ((res && (res.error || res.detail)) || 'provider refused'));
                } else {
                    if (enabled) clients = 0;
                    this._osdNotice(enabled ? 'BT tethering off' : 'BT tethering on');
                }
            } catch (e) {
                this._osdNotice('BT tether: provider unavailable');
            } finally {
                tapInFlight = false;
                busySince = 0;
                if (confirmed) paint();
                tile.dataset.enabled = confirmed ? (enabled ? 'true' : 'false') : 'unknown';
            }
            await _sync();
        });
        const loop = () => {
            _sync().then(() => {
                const ms = (supported === false) ? 5000 : (this.isOpen ? 5000 : 30000);
                setTimeout(loop, ms);
            });
        };
        _sync();
        setTimeout(_sync, 5000);
        setTimeout(loop, 1500);
        document.addEventListener('visibilitychange', () => { if (!document.hidden) _sync(); });
    }

    _buildHotspotTile() {
        const tile = document.getElementById('qs-hotspot');
        if (!tile) return;
        /* The tile uses the SAME generic data-enabled colour contract as
         * every other Quick Settings toggle (theme accent ON, muted OFF).
         * data-enabled is the icon contract read by status-bar.css; "off" is
         * the honest initial face so the muted icon is painted before the
         * first provider answer.
         *
         * This tile used to wedge forever on data-enabled="busy": a single
         * tap set busy and only the awaited provider call could clear it, so a
         * slow/hung RPC (or a stuck WebKit JS main loop) left a "busy" tile
         * that every later click and sync refused to touch.  Every provider
         * call is now bounded, the busy flag is always cleared in `finally`,
         * and the periodic sync may recover a stale busy marker on its own. */
        const BUSY_STALE_MS = 25000;
        // The helper's own status call is sub-second; 12 s only ever covered a
        // wedged bridge.  4 s keeps the first paint after opening Quick
        // Settings honest (an AP started at boot shows the theme-accent ON
        // face, not "checking").
        const CALL_TIMEOUT_MS = 4000;
        let enabled = false, supported = null, confirmed = false;
        let clients = 0;
        let busySince = 0, tapInFlight = false, revision = 0;
        const paint = () => {
            const l = tile.querySelector('.qs-label'); if (!l) return;
            if (supported === false) {
                l.innerHTML = 'Hotspot<br>n/a';
                tile.dataset.enabled = 'unsupported';
                tile.dataset.hotspot = 'off';
                tile.title = 'Wi-Fi hotspot UNSUPPORTED';
                return;
            }
            // theme-accent = on (with a real associated client), off = muted.
            const connected = enabled && clients > 0;
            tile.dataset.hotspot = !enabled ? 'off' : (connected ? 'connected' : 'on');
            l.innerHTML = 'Hotspot<br>' + (!enabled ? 'off'
                : connected ? (clients + (clients === 1 ? ' client' : ' clients')) : 'on');
            tile.dataset.enabled = enabled ? 'true' : 'false';
            tile.title = !enabled ? 'Tap to start the Wi-Fi hotspot'
                : connected ? ('Hotspot active - ' + clients + ' client(s) connected')
                : 'Hotspot active - no client connected';
        };
        /* Bound every provider call.  A bridge/helper that never answers must
         * degrade to "last confirmed face" (off on first boot), never to a
         * permanently busy tile. */
        const timed = (promise, ms) => new Promise((resolve) => {
            let done = false;
            const timer = setTimeout(() => {
                if (done) return;
                done = true;
                resolve({ success: false, error: 'hotspot provider timeout', error_code: 'TIMEOUT' });
            }, ms || CALL_TIMEOUT_MS);
            Promise.resolve(promise).then((v) => {
                if (done) return;
                done = true; clearTimeout(timer); resolve(v);
            }, (e) => {
                if (done) return;
                done = true; clearTimeout(timer);
                resolve({ success: false, error: String((e && e.message) || e),
                          error_code: 'PROVIDER_ERROR' });
            });
        });
        const _sync = async (opts) => {
            opts = opts || {};
            const stale = tile.dataset.enabled === 'busy' && busySince &&
                (Date.now() - busySince) > BUSY_STALE_MS;
            // A tap in flight owns the face; a STALE busy marker does not.
            if (tapInFlight || (tile.dataset.enabled === 'busy' && !stale)) return;
            const l = tile.querySelector('.qs-label');
            if (!confirmed && l) l.innerHTML = 'Hotspot<br>checking';
            const request = ++revision;
            const r = await timed(bridge.call('network', 'hotspot-status', {}));
            if (request !== revision || tapInFlight) return;
            if (r && r.success !== false) {
                // A capability probe that says "unsupported" is only accepted
                // once the helper has actually been asked; never latch "n/a"
                // from a transient probe.
                supported = !!(r && r.supported !== false);
                if (supported) {
                    enabled = !!r.enabled;
                    confirmed = true;
                    // Real associated-client count (0 when off/unknown).
                    const n = Number(r.clients);
                    clients = (enabled && Number.isFinite(n) && n > 0) ? n : 0;
                } else { enabled = false; clients = 0; }
                paint();
                return;
            }
            // Provider hiccup/timeout: keep the last confirmed face.
            if (confirmed) paint();
            else if (l) l.innerHTML = 'Hotspot<br>off';
        };
        tile.addEventListener('click', async () => {
            if (!bridge || typeof bridge.call !== 'function') {
                this._osdNotice('Hotspot: provider unavailable');
                return;
            }
            if (tapInFlight) return;
            /* No visual state change while the helper works: the tile keeps the
             * last confirmed on/off face and only flips when the provider
             * confirms.  The click never checks `supported === false`: a stale
             * capability face must not lock the owner out of a working helper;
             * the provider answers definitively. */
            tapInFlight = true;
            ++revision;
            busySince = Date.now();
            tile.dataset.enabled = 'busy';
            let res = null;
            try {
                /* No credential is embedded here.  The SSID/passphrase are
                 * owned by /etc/nuxel/hotspot/hotspot.env and persisted by the
                 * helper; the provider starts the hotspot from those values
                 * and only generates a fresh random passphrase for a first
                 * run (surfaced through the Quick Settings toast).  Never
                 * ship an owner secret in shipped JavaScript. */
                // Another surface or the watchdog may have changed the AP.
                const live = await timed(bridge.call('network', 'hotspot-status', {}));
                if (!live || live.success === false || typeof live.enabled !== 'boolean') {
                    this._osdNotice('Could not read hotspot state');
                    return;
                }
                enabled = live.enabled;
                confirmed = true;
                res = enabled
                    ? await timed(bridge.call('network', 'hotspot-stop', {}), 30000)
                    : await timed(bridge.call('network', 'hotspot-start', {}), 30000);
                const ok = !!(res && res.success !== false);
                if (!ok) {
                    this._osdNotice('Hotspot failed: ' + ((res && (res.error || res.detail)) || 'not confirmed'));
                } else {
                    if (enabled) clients = 0;
                    // A first run (no persisted passphrase) returns the random
                    // one the provider generated; show it ONCE so the owner can
                    // join.  It is never committed or logged server-side.
                    if (!enabled && res && res.generated_password) {
                        this._osdNotice('Hotspot on - password: ' + res.generated_password);
                    } else {
                        this._osdNotice(enabled ? 'Hotspot off' : 'Hotspot on');
                    }
                }
            } catch (e) {
                this._osdNotice('Hotspot: provider unavailable');
            } finally {
                tapInFlight = false;
                busySince = 0;
                if (res && res.success === true) {
                    enabled = !!res.enabled;
                    clients = Number(res.clients) || 0;
                    supported = true;
                    confirmed = true;
                    window.statusBar?._pollSharingLinks?.();
                }
                if (confirmed) paint();
                tile.dataset.enabled = confirmed ? (enabled ? 'true' : 'false') : 'unknown';
            }
            await _sync();
        });
        /* Keep the tile live (a client can associate at any moment and must
         * turn the icon to the theme-accent ON face without a re-open).  The
         * loop is BOUNDED and
         * idles to 30 s once Quick Settings is closed, and a not-yet-supported
         * probe retries at 5 s.  Every call inside _sync is timeout-bounded,
         * so this loop can never wedge the tile on "busy". */
        const loop = () => {
            _sync().then(() => {
                const ms = (supported === false) ? 5000
                    : (this.isOpen ? 5000 : 30000);
                setTimeout(loop, ms);
            });
        };
        // Not-yet-supported probes retry faster; the tile keeps polling even
        // if a provider call times out (the loop's promise always resolves).
        _sync();
        setTimeout(_sync, 5000);
        setTimeout(loop, 1500);
        document.addEventListener('visibilitychange', () => {
            if (!document.hidden) _sync();
        });
    }

    // A long press that cannot double-fire, cannot fire on a scroll and cannot
    // leave the timer running after a pointer release.  Same shape the hardware
    // button manager uses (debounce -> duration -> one action).
    _bindLongPress(tile, action) {
        let timer = null;
        let fired = false;
        const HOLD_MS = 600;
        const cancel = () => { if (timer) { clearTimeout(timer); timer = null; } };
        const start = (ev) => {
            fired = false;
            cancel();
            timer = setTimeout(() => {
                timer = null;
                fired = true;
                this._vbLongPressFired = true;
                action();
            }, HOLD_MS);
        };
        const end = () => {
            cancel();
            if (fired) this._vbLongPressFired = true;
        };
        tile.addEventListener('pointerdown', start);
        tile.addEventListener('pointerup', end);
        tile.addEventListener('pointercancel', () => { cancel(); fired = false; });
        tile.addEventListener('pointerleave', () => { cancel(); fired = false; });
        tile.addEventListener('contextmenu', (ev) => { ev.preventDefault(); action(); });
    }

    _syncVerboseBoot() {
        const tile = document.getElementById('qs-verbose-boot');
        const store = window.NuxelSettings;
        if (store && store.subscribe && !this._vbSubscribed) {
            this._vbSubscribed = true;
            store.subscribe((ev) => { if (ev && ev.name === 'verbose-boot') this._syncVerboseBoot(); });
        }
        if (!tile) return;
        const on = !!(store && store.verboseBoot && store.verboseBoot());
        const policy = (store && store.effectiveAnimation)
            ? store.effectiveAnimation()
            : { mode: 'standard', reason: 'store-unavailable' };
        const verbosity = (store && store.verbosityLevel) ? store.verbosityLevel() : 1;
        tile.dataset.enabled = on ? 'true' : 'false';
        tile.dataset.animation = policy.mode;
        tile.dataset.verbosity = String(verbosity);
        tile.title = 'Verbose boot: ' + (on ? 'ON' : 'off')
            + ' | animation: ' + policy.mode + ' (' + policy.reason + ')'
            + ' | verbosity: ' + verbosity
            + '\nTap = verbose boot on/off, long-press = cycle the animation policy';
    }

    _toggleVerboseBoot() {
        const store = window.NuxelSettings;
        if (!store) {
            this._osdNotice('Settings store unavailable');
            return;
        }
        const next = !store.verboseBoot();
        const res = store.setVerboseBoot(next);
        const settle = (r) => {
            this._syncVerboseBoot();
            const how = (r && r.transport) ? r.transport : 'localStorage';
            const policy = store.effectiveAnimation ? store.effectiveAnimation() : { mode: 'standard', reason: '?' };
            this._osdNotice((next ? 'Verbose boot ON' : 'Verbose boot OFF')
                + ' (' + how + ') — next boot: animation ' + policy.mode
                + ' (' + policy.reason + ')');
            if (next && window.NuxelBootLog) window.NuxelBootLog.show();
        };
        if (res && res.then) res.then(settle); else settle(res);
    }

    _cycleAnimationMode() {
        const store = window.NuxelSettings;
        if (!store || !store.setAnimationMode) {
            this._osdNotice('Animation policy needs the settings store');
            return;
        }
        const order = (store.ANIMATION_MODES && store.ANIMATION_MODES.length)
            ? store.ANIMATION_MODES : ['standard', 'short', 'off'];
        const cur = store.animationMode ? store.animationMode() : 'standard';
        const idx = Math.max(0, order.indexOf(cur));
        const next = order[(idx + 1) % order.length];
        const res = store.setAnimationMode(next);
        const settle = (r) => {
            this._syncVerboseBoot();
            const policy = store.effectiveAnimation ? store.effectiveAnimation() : { mode: next, reason: '?' };
            const how = (r && r.transport) ? r.transport : 'localStorage';
            this._osdNotice('Boot animation: ' + next + ' → effective ' + policy.mode
                + ' from the next boot (' + how + ')');
        };
        if (res && res.then) res.then(settle); else settle(res);
    }

    _osdNotice(text) {
        if (window.nuxel && window.nuxel.components && window.nuxel.components.osd) return;
        if (window.osd && window.osd.show) { window.osd.show(text); return; }
        if (window.NuxelOSD && window.NuxelOSD.show) { window.NuxelOSD.show(text); return; }
        const t = document.createElement('div');
        t.className = 'toast';
        t.textContent = text;
        document.body.appendChild(t);
        setTimeout(() => t.remove(), 2600);
    }

    // ---- progressive top-bar state machine --------------------------------
    // Level 0 is hidden, level 1 is the standard desktop bar, level 2 is the
    // expanded Quick Settings panel and level 3 is the extended panel.  The
    // model is intentionally asymmetric: advance() moves one step at a time,
    // while closeAll() removes every level at once.
    static get LEVEL_HIDDEN() { return 0; }
    static get LEVEL_STANDARD() { return 1; }
    static get LEVEL_EXPANDED() { return 2; }
    static get LEVEL_EXTENDED() { return 3; }

    get levelName() {
        return this.level <= 0 ? 'hidden'
            : this.level === 1 ? 'standard'
            : this.level === 2 ? 'expanded' : 'extended';
    }

    _setLevel(level, reason) {
        const t0 = (typeof performance !== 'undefined' ? performance.now() : Date.now());
        const wasOpen = this.isOpen;
        let next = Math.max(0, Math.min(3, Number(level) || 0));
        if (this.machine) {
            this.machine.set(next, reason);
            next = this.machine.level;
        }
        const changed = next !== this.level;
        this.level = next;
        this.expanded = next >= 2;
        this.extended = next >= 3;
        this.isOpen = next >= 2;
        if (this.panel) {
            this.panel.classList.toggle('hidden', next < 2);
            this.panel.classList.toggle('expanded', next >= 2);
            this.panel.classList.toggle('extended', next >= 3);
        }
        this._setExpandedUI(next);
        this._emitState(reason);
        if (next >= 2) {
            this._ensureVisibleRefresh();
            // Paint the cached tiles NOW (one synchronous, allocation-free
            // pass).  The old path only rendered after two animation frames,
            // so opening the panel anywhere near another rAF consumer (a
            // toggle, the location timer) could visibly lag.  Provider reads
            // still happen after paint, so this never blocks the gesture.
            this._paintCached();
            // PWNAGE-96000: this call was missing.  The panel's cache-first
            // renderer (and its bounded post-paint provider refresh) existed but
            // was never invoked on open, so a panel opened long after startup
            // showed stale tiles.  It is still cache-first: the DOM is painted
            // immediately and providers are refreshed after two animation frames.
            this._render();
        } else {
            this._stopVisibleRefresh();
        }
        const elapsed = (typeof performance !== 'undefined' ? performance.now() : Date.now()) - t0;
        if (next >= 2 && !wasOpen) {
            const raf = (window.requestAnimationFrame || (fn => setTimeout(fn, 0)));
            raf(() => raf(() => nuxelPerfDiag('QS_PERF', {
                event: 'open', ms: Math.round(((typeof performance !== 'undefined' ? performance.now() : Date.now()) - t0) * 10) / 10,
                sync_ms: this._lastSyncMs || null,
                level: next, reason: String(reason || ''),
                tiles: this.panel ? this.panel.querySelectorAll('.qs-item').length : 0,
                cache_first: true,
            })));
        } else if (next < 2 && wasOpen) {
            nuxelPerfDiag('QS_PERF', { event: 'close', ms: Math.round(elapsed * 10) / 10,
                                       level: next, reason: String(reason || '') });
        }
        return changed;
    }

    _ensureVisibleRefresh() {
        if (this._locationTimer) return;
        // Bounded refresh while the panel is visible.  Every timer is owned by
        // the panel and stopped in closeAll(); a hidden panel never polls.
        this._locationTimer = setInterval(() => {
            if (!this.isOpen) return;
            this._syncLocation();
            this._syncIndicators();
            this._syncPrivacy();
        }, 5000);
    }

    _stopVisibleRefresh() {
        if (this._locationTimer) { clearInterval(this._locationTimer); this._locationTimer = null; }
        // Stale indicator responses are ignored by the generation check.
        this._indicatorGeneration = (this._indicatorGeneration || 0) + 1;
        this._privacyGeneration = (this._privacyGeneration || 0) + 1;
    }

    advance(reason) {
        if (this.machine) {
            const target = this.machine.nextLevel();
            if (target === this.level) { this._emitState(reason || 'extended-hold'); return false; }
            return this._setLevel(target, reason || 'advance');
        }
        if (this.level >= 3) { this._emitState(reason || 'extended-hold'); return false; }
        if (this.level <= 0) return this._setLevel(1, reason || 'standard');
        return this._setLevel(this.level + 1, reason || 'advance');
    }

    showStandard(reason) { return this._setLevel(1, reason || 'standard'); }

    // Kept for callers that legitimately want the full panel at once (the
    // hardware Quick Settings button and the notification bell).
    open() {
        // PWNAGE-103000: the shade and the Edge panel are mutually exclusive
        // surfaces; whichever opens last owns the screen.
        if (window.NuxelEdgeLighting && window.NuxelEdgeLighting.isPanelOpen &&
            window.NuxelEdgeLighting.isPanelOpen()) {
            window.NuxelEdgeLighting.closePanel('quick-settings');
        }
        return this._setLevel(2, 'open');
    }
    expand() { return this._setLevel(Math.max(2, this.level + (this.level >= 2 ? 1 : 0)), 'expand'); }
    extend() { return this._setLevel(3, 'extend'); }

    // Atomic upward dismissal: every open level disappears in ONE transition.
    close() { return this.closeAll('close'); }
    closeAll(reason) {
        if (this.level === 0 && !this.isOpen) {
            if (this.machine) this.machine.closeAll(reason || 'close-all');
            if (this.panel) this.panel.classList.add('hidden');
            return false;
        }
        return this._setLevel(0, reason || 'close-all');
    }

    // `direction` is 'up', 'down' or undefined (legacy cyclic pull).
    //   hidden/standard + down -> standard / expanded (one step only)
    //   expanded + down         -> stays expanded (details require Show More)
    //   any level + up          -> hidden (atomic)
    pull(direction, options) {
        const desktopBarVisible = !document.body.classList.contains('app-immersive') &&
            !document.body.classList.contains('app-status-hidden');
        if (direction === 'up') { this.closeAll('up'); return; }
        if (direction === 'down') {
            if (this.level >= 2) return;
            if (this.level === 0 && desktopBarVisible) {
                // The desktop already shows the standard bar, so the first
                // physical pull there opens the panel instead of doing nothing.
                this._setLevel(2, 'desktop-first-pull');
                return;
            }
            this.advance('down');
            return;
        }
        // Legacy cyclic pull: advance until extended, then dismiss.
        if (this.level >= 3) this.closeAll('cyclic-close');
        else this.advance('cyclic');
    }

    // One state-change event keeps CSS, aria-expanded and native/Home chrome
    // observers in lockstep.  `state` remains the legacy compact/expanded
    // vocabulary for existing listeners; `level` is the authoritative value.
    _emitState(reason) {
        const state = this.levelName;
        this.shadeState = state;
        try {
            this.panel.setAttribute('data-shade-state', state);
            this.panel.setAttribute('data-shade-level', String(this.level));
            this.panel.setAttribute('aria-expanded', this.level >= 2 ? 'true' : 'false');
        } catch (e) {}
        try {
            document.dispatchEvent(new CustomEvent('nuxel:qs-state', {
                detail: { state, level: this.level, reason: reason || '' },
            }));
            document.dispatchEvent(new CustomEvent('nuxel:top-state', {
                detail: { state, level: this.level, reason: reason || '' },
            }));
        } catch (e) {}
        try { document.dispatchEvent(new CustomEvent('nuxel:overlay-changed')); } catch (e) {}
    }

    // Swiping the Quick Settings panel itself follows the same contract as a
    // pull on the status bar.  Pointer and touch are both observed because
    // WebKit cancels the pointer stream once a pan starts; the first stream to
    // cross the threshold wins and the other is ignored for a short settle
    // window.  A swipe never activates the tile under the finger.
    _bindPullGesture() {
        const panel = this.panel;
        if (!panel || this._pullGestureBound) return;
        this._pullGestureBound = true;
        const MIN_PULL = 42;
        const MAX_SKEW = 70;
        let start = null;
        let lastHandledAt = 0;
        const begin = (x, y, id, source) => {
            start = this.isOpen ? { x, y, id, source } : null;
        };
        const finish = (x, y, id, source) => {
            const gesture = start;
            if (!gesture || gesture.source !== source) return;
            if (id !== undefined && gesture.id !== undefined && id !== gesture.id) return;
            start = null;
            if (!this.isOpen) return;
            const dx = x - gesture.x;
            const dy = y - gesture.y;
            if (Math.abs(dy) < MIN_PULL || Math.abs(dx) > MAX_SKEW ||
                Math.abs(dx) > Math.abs(dy) * 1.1 + 8) return;
            // A down-swipe while reading scrolled details belongs to the
            // details scroller, not to the panel expansion gesture.
            if (dy > 0 && (panel.scrollTop || 0) > 0) return;
            const now = performance.now();
            if (now - lastHandledAt < 400) return;   // pointer+touch duplicate
            lastHandledAt = now;
            this._suppressSwipeClickUntil = now + 450;
            this.pull(dy > 0 ? 'down' : 'up');
        };
        panel.addEventListener('pointerdown', (ev) => {
            if (ev.button !== undefined && ev.button !== 0) return;
            begin(ev.clientX, ev.clientY, ev.pointerId, 'pointer');
        }, { passive: true });
        panel.addEventListener('pointerup', (ev) => finish(ev.clientX, ev.clientY, ev.pointerId, 'pointer'), { passive: true });
        panel.addEventListener('pointercancel', () => { if (start && start.source === 'pointer') start = null; }, { passive: true });
        panel.addEventListener('touchstart', (ev) => {
            const t = ev.changedTouches && ev.changedTouches[0];
            if (t) begin(t.clientX, t.clientY, t.identifier, 'touch');
        }, { passive: true });
        panel.addEventListener('touchend', (ev) => {
            if (!start || start.source !== 'touch') return;
            const t = Array.from(ev.changedTouches || []).find(x => x.identifier === start.id);
            if (t) finish(t.clientX, t.clientY, t.identifier, 'touch');
            else start = null;
        }, { passive: true });
        panel.addEventListener('touchcancel', () => { if (start && start.source === 'touch') start = null; }, { passive: true });
        // Swallow the compatibility click a swipe would otherwise deliver to
        // the tile it started on.
        panel.addEventListener('click', (ev) => {
            if (performance.now() < (this._suppressSwipeClickUntil || 0)) {
                ev.preventDefault();
                ev.stopPropagation();
            }
        }, true);
    }

    _setExpandedUI(level) {
        if (typeof level !== 'number') level = this.level;
        const details = document.getElementById('qs-details');
        const privacy = document.getElementById('qs-privacy-row');
        const notifications = document.getElementById('qs-notifications');
        const btn = document.getElementById('qs-expand-toggle');
        const wantDetails = level >= 3;
        const wantPrivacy = level >= 2;
        if (details) details.hidden = !wantDetails;
        if (privacy) privacy.hidden = !wantPrivacy;
        // PWNAGE-93000: the real notification reminder list is a bounded
        // section BELOW every control/status row, never part of the tiles.
        if (notifications) notifications.hidden = !wantDetails;
        if (btn) {
            btn.setAttribute('aria-expanded', level >= 3 ? 'true' : 'false');
            btn.textContent = level >= 3 ? 'Show Less' : 'Show More';
        }
        // PWNAGE-52000: privacy providers are read only while this row is
        // actually visible in the expanded panel.
        if (!wantPrivacy) {
            // Invalidates any in-flight result when the row is no longer shown.
            this._privacyGeneration = (this._privacyGeneration || 0) + 1;
        }
        // When the row is visible the reads are started by _render() after the
        // first paint, not synchronously in the open state transition.
        if (wantDetails && window.statusBar && window.statusBar._renderNotificationsPanel) {
            try { window.statusBar._renderNotificationsPanel(); } catch (e) {}
        }
    }

    collapseOrClose() {
        // The explicit button walks down one level; the upward gesture
        // (closeAll) remains the atomic full dismissal.
        if (this.level >= 3) this._setLevel(2, 'collapse');
        else if (this.level >= 2) this._setLevel(1, 'collapse');
        else this.closeAll('collapse');
    }

    toggle() {
        if (this.level >= 2) this.closeAll('toggle');
        else this.advance('toggle');
    }

    async _toggle(id) {
        if (id === 'wifi') {
            // Unknown is not OFF.  Resolve once before deciding; if the bridge
            // still cannot report the radio, request ON and let NetworkManager
            // confirm the resulting state.
            if (this.state.wifi === null) await this._syncState();
            await this._setWifiEnabled(this.state.wifi !== true);
            return;
        }
        if (id === 'rotate') {
            await this._toggleRotate();
            return;
        }
        if (id === 'bluetooth') {
            await this._setBluetoothEnabled(!this.state.bluetooth);
            return;
        }
        if (id === 'location') {
            await this._setLocationEnabled(!this.state.location);
            return;
        }
        if (id === 'dnd') {
            await this._toggleDnd();
            return;
        }
        if (id === 'mobile') {
            await this._toggleMobileData();
            return;
        }
        if (id === 'vpn' || id === 'zerotier') {
            await this._toggleNetworkTile(id);
            return;
        }
        if (id === 'penguru') {
            const tile = document.getElementById('qs-penguru');
            const on = tile && tile.dataset.enabled === 'true';
            if (tile) tile.dataset.enabled = on ? 'false' : 'true';
            this._osdNotice('PenGuru placeholder ' + (on ? 'off' : 'on'));
            return;
        }
        if (id === 'tor' || id === 'paranoid') {
            // Tor and Paranoid are intentionally fail-closed placeholders until
            // their privileged providers are installed.
            this._osdNotice(id === 'paranoid' ? 'Paranoid is reserved and remains off' : 'Tor provider unavailable');
            return;
        }
        if (id === 'flashlight') {
            await this._toggleFlashlight();
            return;
        }
        if (id === 'nfc' || id === 'fingerprint' || id === 'camera' || id === 'microphone') {
            await this._togglePrivacy(id);
            return;
        }
        // A tile must not become a decorative switch.  Keep unintegrated
        // controls honest until their hardware backend is landed.
        this._osdNotice(`${id} control is unavailable on this build`);
    }

    async _toggleNetworkTile(id) {
        const tile = document.getElementById('qs-' + id);
        const on = tile && tile.dataset.enabled === 'true';
        const request = id === 'vpn'
            ? (on ? ['vpn-down', {}] : ['vpn-up', {}])
            : ['zerotier-enabled', { enabled: !on }];
        try {
            const result = await bridge.call('network', request[0], request[1]);
            if (!result || result.success === false) throw new Error((result && (result.error || result.detail)) || 'provider refused');
            if (tile) tile.dataset.enabled = on ? 'false' : 'true';
            this._osdNotice(id + (on ? ' off' : ' on'));
        } catch (e) {
            this._osdNotice(id + ' failed: ' + (e && e.message ? e.message : e));
        }
    }

    // Mobile data (PWNAGE-110000): the tile calls the provider's
    // network.mobile-data-status / network.mobile-data-set verbs.  The provider
    // only switches the existing cellular Internet link; modem power, IMS,
    // SMS and VoLTE are never touched, and a refusal is shown, never faked.
    async _toggleMobileData() {
        const tile = document.getElementById('qs-mobile');
        if (tile && tile.dataset.pending === 'true') return;
        if (tile) tile.dataset.pending = 'true';
        try {
            const grant = await bridge.requestCapability('network:manage', 'Change mobile data');
            if (grant === false) throw new Error('Network control permission denied');
            const status = await bridge.call('network', 'mobile-data-status', {});
            if (!status || status.success !== true) {
                throw new Error((status && (status.error || status.detail)) || 'provider unavailable');
            }
            const want = status.enabled !== true;
            const result = await bridge.call('network', 'mobile-data-set', { enabled: want });
            const state = await bridge.call('network', 'mobile-data-status', {});
            const on = !!(state && state.enabled === true);
            if (tile) tile.dataset.enabled = on ? 'true' : 'false';
            this.state.mobile = on;
            if (tile) {
                tile.title = 'Mobile data ' + (on ? 'on' : 'off') +
                    (state && state.interface ? (' via ' + state.interface) : '') +
                    ' \u00b7 Internet only; calling/SMS/VoLTE are untouched';
            }
            if (result && result.success !== true) {
                this._osdNotice('Mobile data: ' + ((result.error) || 'not applied') +
                    ' \u00b7 modem/IMS/SMS untouched');
            } else {
                this._osdNotice('Mobile data ' + (on ? 'on' : 'off'));
            }
        } catch (e) {
            this._osdNotice('Mobile data failed: ' + (e && e.message ? e.message : e));
        } finally {
            if (tile) delete tile.dataset.pending;
        }
    }

    // ---- Mobile data (ordinary cellular Internet) ---------------------
    // Hydrate the Mobile tile from the real network.mobile-data-status
    // provider on every state sync, not only after a tap.  The provider is the
    // single truth: it reports `enabled` from the live cellular IPv6 link
    // (rmnet0 + CLAT) plus the persisted preference, so an LTE session that is
    // carrying real Internet shows the tile ON even before the owner ever
    // touches Quick Settings.  The previous code left this.state.mobile at its
    // constructor default (false), so an active LTE data link painted as OFF
    // until the tile was tapped (observer-reported 2026-12-01).
    async _syncMobileData() {
        const tile = document.getElementById('qs-mobile');
        if (!tile) return;
        try {
            const st = await bridge.call('network', 'mobile-data-status', {});
            if (!st || st.success === false) {
                // A provider failure is UNKNOWN, never a fabricated OFF.
                this.state.mobile = null;
                tile.dataset.enabled = 'unknown';
                tile.dataset.state = 'unavailable';
                const label = tile.querySelector('.qs-label');
                if (label) label.innerHTML = 'Mobile<br>unknown';
                tile.title = 'Mobile data status unavailable' +
                    (st && st.error ? (': ' + st.error) : '');
                return;
            }
            const on = st.enabled === true;
            this.state.mobile = on;
            tile.dataset.enabled = on ? 'true' : 'false';
            tile.dataset.state = st.preference ? st.preference : 'unknown';
            if (st.interface) tile.dataset.interface = st.interface;
            const label = tile.querySelector('.qs-label');
            if (label) {
                label.innerHTML = 'Mobile<br>' + (on ? 'on' : 'off');
            }
            tile.title = 'Mobile data ' + (on ? 'on' : 'off') +
                (st.interface ? (' via ' + st.interface) : '') +
                ' \u00b7 ' + (st.ipv4_clat ? 'IPv4+IPv6' : (st.ipv6_link ? 'IPv6' : 'no link')) +
                ' \u00b7 Internet only; calling/SMS/VoLTE are untouched';
        } catch (e) {
            // Never turn a failed status read into OFF.
            this.state.mobile = null;
            tile.dataset.enabled = 'unknown';
            tile.dataset.state = 'error';
            const label = tile.querySelector('.qs-label');
            if (label) label.innerHTML = 'Mobile<br>unknown';
            tile.title = 'Mobile data status read failed: ' +
                (e && e.message ? e.message : 'bridge error');
        }
    }

    // ---- PWNAGE-52000 privacy row --------------------------------------
    // Every tile is a real provider action.  UNSUPPORTED is rendered as a
    // disabled tile with the provider's blocker, never as a fake ON.
    _privacyCall(ns, verb, params, timeoutMs) {
        const ms = timeoutMs || 3500;
        let timer;
        const timeout = new Promise((resolve) => {
            timer = setTimeout(() => resolve({ success: false, timeout: true, state: 'timeout',
                error: 'provider did not answer within ' + Math.round(ms / 1000) + ' s' }), ms);
        });
        return Promise.race([bridge.call(ns, verb, params || {}), timeout]).then((r) => {
            if (timer) clearTimeout(timer);
            return r;
        }, (e) => {
            if (timer) clearTimeout(timer);
            return { success: false, error: String(e && e.message || e) };
        });
    }

    async _syncPrivacy() {
        if (!this.isOpen || !this.expanded) return;
        if (this._privacyInFlight) return;
        this._privacyInFlight = true;
        const gen = this._privacyGeneration || 0;
        try {
            const [nfc, fp, cam, mic, sec] = await Promise.all([
                this._privacyCall('nfc', 'status', {}),
                this._privacyCall('fingerprint', 'status', {}),
                this._privacyCall('privacy', 'camera-status', {}),
                this._privacyCall('privacy', 'microphone-status', {}),
                this._privacyCall('security', 'status', {}),
            ]);
            if (!this.isOpen || !this.expanded || gen !== (this._privacyGeneration || 0)) return;
            /* A transient provider error must not flip a confirmed tile to
             * "unknown"/grey (that flicker was visible on Mic/Cam/Hotspot/Finger).
             * Only a definite answer replaces the last confirmed one; mic and
             * camera are always supported on this device and a failed status
             * call keeps their last known on/off face. */
            const prev = this.privacy || {};
            this.privacy = {
                nfc: (nfc && nfc.success !== false) ? nfc : (prev.nfc || { supported: true, enabled: true }),
                fingerprint: (fp && fp.success !== false) ? fp : (prev.fingerprint || { supported: true, ready: true }),
                camera: (cam && cam.success !== false) ? cam : (prev.camera || { supported: true, blocked: false }),
                microphone: (mic && mic.success !== false) ? mic : (prev.microphone || { supported: true, muted: false }),
                security: (sec && sec.success !== false) ? sec : (prev.security || {}),
            };
            this._renderPrivacy();
        } finally {
            this._privacyInFlight = false;
        }
    }

    _setPrivacyTile(id, supported, on, label, title) {
        const el = document.getElementById(id);
        if (!el) return;
        el.dataset.supported = supported ? 'true' : (supported === false ? 'false' : 'unknown');
        el.dataset.enabled = on === true ? 'true' : (on === false ? 'false' : 'unknown');
        el.setAttribute('aria-disabled', supported === false ? 'true' : 'false');
        const lab = el.querySelector('.qs-label');
        if (lab) lab.innerHTML = label;
        el.title = title || label.replace(/<br>/g, ' ');
    }

    _renderPrivacy() {
        if (this._privacyInFlight) return;   // a toggle owns the tiles right now
        this._lastPrivacyRender = Date.now();
        const nfc = this.privacy.nfc || {};
        const nfcSupported = nfc.success !== false && nfc.supported === true;
        this._setPrivacyTile('qs-nfc', nfcSupported,
            nfcSupported && nfc.enabled === true,
            'NFC<br>' + (nfcSupported
                ? (nfc.enabled === true ? 'on' : (nfc.state === 'TAG_PRESENT' ? 'tag' : 'off'))
                : 'unsupported'),
            nfcSupported
                ? ('NFC ' + (nfc.state || (nfc.enabled ? 'on' : 'off')) +
                   '; tap to toggle. Tags are read in Settings.')
                : ('NFC unsupported/blocked: ' + (nfc.blocker || nfc.state || 'provider unavailable')));

        const fp = this.privacy.fingerprint || {};
        const sec = this.privacy.security || {};
        const fpReady = fp.success !== false && fp.ready === true && fp.supported === true;
        const bio = sec.biometric_unlock || sec.fingerprint_unlock || {};
        const fpPolicy = (bio && typeof bio === 'object') ? bio.enabled === true : bio === true;
        this._setPrivacyTile('qs-fingerprint', fpReady,
            fpReady && fpPolicy,
            'Finger',
            fpReady ? 'Biometric unlock policy; PIN fallback always retained' :
            ('Fingerprint unavailable: ' + (fp.blocker || fp.state || 'no secure provider')));

        const cam = this.privacy.camera || {};
        const camSupported = cam.success !== false && cam.supported !== false;
        const camBlocked = cam.blocked === true;
        this._setPrivacyTile('qs-camera', camSupported,
            camSupported && camBlocked,
            'Cam',
            camSupported ? ('Camera switch: ' + (camBlocked ? 'OFF (blocked for every app)' : 'ON (app may use it)') +
                '; tap to toggle') :
            ('Camera privacy unavailable: ' + (cam.error || cam.state || 'provider unavailable')));

        const mic = this.privacy.microphone || {};
        const micSupported = mic.success !== false && mic.supported !== false;
        const micMuted = mic.muted === true;
        /* The Mic tile is the system microphone switch: ON (lit) = every app
         * may capture, OFF = hard mute for every app.  A supported mic is
         * never rendered grey. */
        this._setPrivacyTile('qs-microphone', micSupported,
            micSupported && !micMuted,
            'Mic',
            micSupported ? ('Microphone switch: ' + (micMuted ? 'OFF (hard mute for every app)' : 'ON') +
                '; sources=' + (mic.source_count == null ? 'unknown' : mic.source_count) + '; tap to toggle') :
            ('Microphone privacy unavailable: ' + (mic.error || mic.state || 'provider unavailable')));
    }

    async _togglePrivacy(id) {
        const tile = document.getElementById('qs-' + id);
        if (!tile || tile.dataset.supported === 'false') {
            const provider = this.privacy && this.privacy[id === 'fingerprint' ? 'fingerprint' : id];
            this._osdNotice((provider && (provider.blocker || provider.error || provider.state)) ||
                (id + ' is unsupported on this device'));
            return;
        }
        const now = tile.dataset.enabled === 'true';
        // Own the tiles for the whole round trip: the 5 s poll must not paint
        // a half-applied state (that was the mic/cam flash) and the confirm
        // render below must still be allowed through.
        this._privacyGeneration = (this._privacyGeneration || 0) + 1;
        let res;
        if (id === 'nfc') {
            res = await this._privacyCall('nfc', 'set-enabled', { enabled: !now }, 6000);
        } else if (id === 'fingerprint') {
            res = await this._privacyCall('security', 'set-biometric-unlock', { enabled: !now });
        } else if (id === 'camera') {
            /* lit Cam = camera allowed; turn it off by BLOCKING. */
            res = await this._privacyCall('privacy', 'camera-set', { blocked: now }, 6000);
        } else {
            /* lit Mic = microphone allowed; turn it off by MUTING. */
            res = await this._privacyCall('privacy', 'microphone-set', { muted: now }, 8000);
        }
        if (!res || res.success === false) {
            this._osdNotice(id + ' failed: ' + ((res && (res.error || res.detail || res.blocker)) || 'provider did not confirm'));
        } else {
            this._osdNotice(id + ' ' + (now ? 'turned off' : 'turned on') + ' (provider confirmed)');
        }
        // Re-arm: the generation was bumped at the start of the toggle.
        this._privacyGeneration = (this._privacyGeneration || 0) + 1;
        await this._syncPrivacy();
    }

    // ---- expanded canonical connection indicators ---------------------
    async _syncIndicators() {
        if (!this.isOpen || !this.expanded) return;
        if (this._indicatorInFlight) return;
        this._indicatorInFlight = true;
        const gen = this._indicatorGeneration || 0;
        try {
            const ind = await bridge.call('system', 'indicators', {});
            if (!this.isOpen || !this.expanded || gen !== (this._indicatorGeneration || 0)) return;
            if (!ind || ind.success === false) {
                this._setDetail('qs-detail-charging', 'unknown', 'Power: unknown');
                this._setDetail('qs-detail-usb', 'unknown', 'USB: unknown');
                this._setDetail('qs-detail-file', 'unknown', 'File transfer: unknown');
                this._setDetail('qs-detail-console', 'unknown', 'Live console: unknown');
                this._setDetail('qs-detail-transports', 'unknown', 'Console transports: unknown');
                return;
            }
            const charging = ind.charging || {};
            const usb = ind.usb_data || {};
            const file = ind.file_transfer || {};
            const live = ind.live_console || {};
            const tr = ind.console_transports || {};
            if (charging.charging === true) this._setDetail('qs-detail-charging', 'active', 'Charging · ' + (charging.battery_level == null ? 'level unknown' : charging.battery_level + '%'));
            else if (charging.external_power === true) this._setDetail('qs-detail-charging', 'external', 'External power · not charging');
            else this._setDetail('qs-detail-charging', 'inactive', 'Battery');
            if (usb.pc_connected === true) this._setDetail('qs-detail-usb', 'active', 'USB data link to host');
            else this._setDetail('qs-detail-usb', 'inactive', 'No USB host link');
            if (file.active === true) this._setDetail('qs-detail-file', 'active', 'File transfer active');
            else if (file.selected === 'file_transfer') this._setDetail('qs-detail-file', 'selected', 'File transfer selected · inactive');
            else this._setDetail('qs-detail-file', 'inactive', 'File transfer inactive');
            if (live.active === true) this._setDetail('qs-detail-console', 'active', 'Live console connected');
            else if (live.service_armed === true) this._setDetail('qs-detail-console', 'armed', 'Live console armed · not connected');
            else this._setDetail('qs-detail-console', 'inactive', 'Live console inactive');
            const parts = [];
            if ((tr.usb || {}).active) parts.push('USB');
            if ((tr.serial || {}).active) parts.push('Serial');
            if ((tr.wlan || {}).active) parts.push('WLAN');
            this._setDetail('qs-detail-transports',
                parts.length ? 'active' : 'inactive',
                'Console transports: ' + (parts.length ? parts.join(' + ') : 'none active'));
        } catch (e) {
            if (this.isOpen && this.expanded) {
                this._setDetail('qs-detail-charging', 'unknown', 'Power: provider error');
                this._setDetail('qs-detail-usb', 'unknown', 'USB: provider error');
            }
        } finally {
            this._indicatorInFlight = false;
        }
    }

    _setDetail(id, state, text) {
        const el = document.getElementById(id);
        if (!el) return;
        el.dataset.state = state;
        const label = el.querySelector('.qs-detail-label');
        if (label) label.textContent = text;
        el.setAttribute('aria-label', text);
    }

    // ---- flashlight: one safe privileged owner ------------------------
    async _syncFlashlight() {
        const tile = document.getElementById('qs-flashlight');
        if (!tile) return;
        try {
            const st = await bridge.call('flashlight', 'status', {});
            if (!st || st.success === false) {
                this.state.flashlight = null;
                tile.dataset.enabled = 'unknown';
                tile.dataset.state = 'unavailable';
                const l = tile.querySelector('.qs-label'); if (l) l.innerHTML = 'Flash<br>unknown';
                tile.title = 'Flashlight status unavailable' + (st && st.error ? (': ' + st.error) : '');
                return;
            }
            const supported = st.supported === true || ['ON', 'OFF', 'BLOCKED_CAMERA', 'THERMAL_LIMIT'].includes(st.state);
            this.state.flashlight = st.state === 'ON';
            tile.dataset.state = st.state || 'UNKNOWN';
            tile.dataset.enabled = !supported ? 'unsupported' : (st.state === 'ON' ? 'true' : 'false');
            const l = tile.querySelector('.qs-label');
            if (l) l.innerHTML = !supported ? 'Flash<br>unsupported'
                : st.state === 'ON' ? 'Flash<br>on'
                : st.state === 'BLOCKED_CAMERA' ? 'Flash<br>camera busy'
                : st.state === 'THERMAL_LIMIT' ? 'Flash<br>thermal'
                : st.state === 'OFF' ? 'Flash<br>off' : 'Flash<br>unknown';
            tile.title = (st.reason || ('Flashlight: ' + (st.state || 'unknown')))
                + (st.max_on_seconds ? ('\nPolicy max on: ' + st.max_on_seconds + ' s') : '')
                + '\nTap = toggle through the privileged owner';
        } catch (e) {
            this.state.flashlight = null;
            tile.dataset.enabled = 'unknown';
            tile.dataset.state = 'error';
            const l = tile.querySelector('.qs-label'); if (l) l.innerHTML = 'Flash<br>unknown';
            tile.title = 'Flashlight provider error: ' + (e && e.message ? e.message : 'bridge error');
        }
    }

    async _toggleFlashlight() {
        const tile = document.getElementById('qs-flashlight');
        if (tile) tile.dataset.pending = 'true';
        try {
            // Always ask the owner; never paint ON optimistically.
            const res = await bridge.call('flashlight', 'toggle', {});
            if (!res || res.success === false) {
                throw new Error((res && (res.reason || res.error)) || 'flashlight owner unavailable');
            }
            if (res.state === 'UNSUPPORTED' || res.state === 'NOT_SUPPORTED_ON_DEVICE') {
                this._osdNotice('Flashlight not supported on this device');
            } else if (res.state === 'BLOCKED_CAMERA') {
                this._osdNotice('Flashlight blocked: camera owns the LED');
            } else if (res.state === 'THERMAL_LIMIT') {
                this._osdNotice('Flashlight blocked by the thermal policy');
            } else if (res.state === 'ON') {
                this._osdNotice('Flashlight on (bounded by the LED policy)');
                this._hapticSwitch();
            } else if (res.state === 'OFF') {
                this._osdNotice('Flashlight off');
                this._hapticSwitch();
            } else {
                this._osdNotice('Flashlight: ' + (res.state || 'unknown state'));
            }
            await this._syncFlashlight();
        } catch (error) {
            await this._syncFlashlight();
            this._osdNotice('Flashlight unchanged: ' + (error && error.message ? error.message : 'owner unavailable'));
        } finally {
            if (tile) delete tile.dataset.pending;
        }
    }

    // ---- persistent Do Not Disturb ------------------------------------
    async _syncDnd() {
        const tile = document.getElementById('qs-dnd');
        if (!tile) return;
        try {
            const st = await bridge.call('dnd', 'status', {});
            if (!st || st.success === false) {
                this.state.dnd = null;
                tile.dataset.enabled = 'unknown';
                tile.dataset.state = 'unavailable';
                const l = tile.querySelector('.qs-label'); if (l) l.innerHTML = 'DND<br>unknown';
                tile.title = 'DND provider unavailable' + (st && st.error ? ': ' + st.error : '');
                return;
            }
            this.state.dnd = st.active === true;
            tile.dataset.enabled = st.active === true ? 'true' : 'false';
            tile.dataset.state = st.active ? ('on-' + (st.reason || 'manual')) : 'off';
            const l = tile.querySelector('.qs-label');
            if (l) l.innerHTML = st.active
                ? (st.reason === 'schedule' ? 'DND<br>scheduled' : 'DND<br>on')
                : 'DND<br>off';
            tile.title = 'Do Not Disturb: ' + (st.active ? ('ON (' + (st.reason || 'manual') + ')') : 'OFF')
                + '\nSuppresses popups/sound/haptics/LED; notification history is preserved';
        } catch (e) {
            this.state.dnd = null;
            tile.dataset.enabled = 'unknown';
            tile.dataset.state = 'error';
            const l = tile.querySelector('.qs-label'); if (l) l.innerHTML = 'DND<br>unknown';
            tile.title = 'DND provider error: ' + (e && e.message ? e.message : 'bridge error');
        }
    }

    async _toggleDnd() {
        const tile = document.getElementById('qs-dnd');
        if (tile) tile.dataset.pending = 'true';
        try {
            const res = await bridge.call('dnd', 'toggle', {});
            if (!res || res.success === false) throw new Error((res && (res.error || res.detail)) || 'DND provider unavailable');
            this._osdNotice(res.active ? 'Do Not Disturb on (history preserved)' : 'Do Not Disturb off');
            this._hapticSwitch();
            await this._syncDnd();
        } catch (e) {
            await this._syncDnd();
            this._osdNotice('DND unchanged: ' + (e && e.message ? e.message : 'provider unavailable'));
        } finally {
            if (tile) delete tile.dataset.pending;
        }
    }

    async _setWifiEnabled(enabled) {
        const el = document.getElementById('qs-wifi');
        if (el) el.dataset.pending = 'true';
        try {
            const grant = await bridge.requestCapability('network:manage', 'Change Wi-Fi power');
            if (grant === false) throw new Error('Network control permission denied');
            const result = await bridge.call('network', 'wifi-enabled', { enabled: !!enabled });
            if (!result || result.success !== true || Boolean(result.wifi_enabled) !== Boolean(enabled)) {
                throw new Error((result && result.error) || 'NetworkManager did not confirm Wi-Fi state');
            }
            this.state.wifi = Boolean(result.wifi_enabled);
            if (!this.state.wifi) { this.wifiConnected = false; this.wifiLevel = null; }
            // A Wi-Fi power change briefly stalls the main loop; keep the
            // privacy poll from repainting Mic/Cam during that stall.
            this._invalidatePrivacy();
            this._updateUI();
            // Refresh the link separately; the radio result already confirmed
            // ON/OFF and must not be overwritten by a missing network field.
            this._syncState({ preserveRadio: true });
            document.dispatchEvent(new CustomEvent('qs:toggle', {
                detail: { id: 'wifi', enabled: this.state.wifi }, bubbles: true,
            }));
            if (window.NuxelHost && window.NuxelHost.available) window.NuxelHost.action('haptics-switch');
            else if (navigator.vibrate) navigator.vibrate(10);
        } catch (error) {
            await this._syncState();
            this._osdNotice('Wi-Fi unchanged: ' + (error && error.message ? error.message : 'backend unavailable'));
        } finally {
            if (el) delete el.dataset.pending;
        }
    }

    // ---- orientation: long-press selects all seven exact owner labels ----
    async _orientationState() {
        try {
            const res = await bridge.call('orientation', 'get', {});
            return (res && typeof res === 'object') ? res : { mode: 'portrait' };
        } catch (e) {
            return { mode: 'portrait', error: String(e && e.message || e) };
        }
    }

    async _toggleRotate() {
        // Binary toggle: AUTO <-> LOCKED.  The authoritative orientation
        // owner performs the whole transaction (lock the exact current
        // effective pose, or switch back to full Auto) so a rotation in
        // flight can never be raced by a frontend read/write pair.  The
        // seven advanced modes remain available via the long-press menu
        // and Settings.
        const tile = document.getElementById('qs-rotate');
        if (tile) tile.dataset.pending = 'true';
        try {
            const res = await bridge.call('orientation', 'toggle', {});
            if (!res || res.success !== true) {
                throw new Error((res && res.error) || 'orientation backend unavailable');
            }
            this.orientationMode = res.mode || this.orientationMode;
            await this._syncRotate();
            const auto = (res.global_auto !== undefined) ? !!res.global_auto : !!res.auto;
            const label = auto ? 'Auto' : 'Locked';
            const deg = res.effective_orientation === undefined ? '?' : res.effective_orientation + '°';
            const display = res.display || res.compositor || {};
            const applied = res.applied === true || display.applied === true;
            if (!applied) {
                this._osdNotice('Rotation NOT applied: '
                    + (res.last_error || display.error || 'compositor unavailable'));
            } else {
                const degraded = auto && res.sensor && res.sensor.available === false;
                this._osdNotice('Rotation: ' + label + ' · ' + deg
                    + ' · ' + (display.transform || 'transform?')
                    + (degraded ? ' · AUTO DEGRADED: no live sensor' : ''));
            }
            this._hapticSwitch();
        } catch (error) {
            await this._syncRotate();
            this._osdNotice('Rotation unchanged: ' + (error && error.message ? error.message : 'backend unavailable'));
        } finally {
            if (tile) delete tile.dataset.pending;
        }
    }

    async _setOrientation(mode) {
        const tile = document.getElementById('qs-rotate');
        if (tile) tile.dataset.pending = 'true';
        try {
            const res = await bridge.call('orientation', 'set', { mode: mode });
            if (!res || res.success !== true) {
                throw new Error((res && res.error) || 'orientation backend unavailable');
            }
            this.orientationMode = res.mode || mode;
            await this._syncRotate();
            const display = res.display || res.compositor || {};
            const applied = res.applied === true || display.applied === true;
            if (!applied) {
                this._osdNotice('Rotation NOT applied: '
                    + (res.last_error || display.error || 'compositor unavailable'));
            } else {
                const trial = res.trial || {};
                const secs = trial.pending_confirmation && trial.deadline_epoch
                    ? Math.max(0, Math.round(trial.deadline_epoch - Date.now() / 1000)) : 0;
                const degraded = res.auto && res.sensor && res.sensor.available === false;
                this._osdNotice('Rotation applied: ' + (res.mode_label || res.mode)
                    + ' · ' + (res.effective_orientation === undefined ? '?' : res.effective_orientation + '°')
                    + ' · ' + (display.transform || 'transform?')
                    + (degraded ? ' · AUTO DEGRADED: no live sensor' : '')
                    + (trial.pending_confirmation ? (' · confirm in Notes (' + secs + 's)') : ''));
            }
            this._hapticSwitch();
        } catch (error) {
            await this._syncRotate();
            this._osdNotice('Rotation unchanged: ' + (error && error.message ? error.message : 'backend unavailable'));
        } finally {
            if (tile) delete tile.dataset.pending;
        }
    }

    _hapticSwitch() {
        if (window.NuxelHost && window.NuxelHost.available) window.NuxelHost.action('haptics-switch');
        else if (navigator.vibrate) navigator.vibrate(10);
    }

    async _syncRotate() {
        const tile = document.getElementById('qs-rotate');
        if (!tile) return;
        const st = await this._orientationState();
        this.orientationMode = st.mode || 'portrait';
        // The binary tile reflects the GLOBAL orientation policy, never a
        // temporary application orientation override.
        const auto = (st.global_auto !== undefined) ? !!st.global_auto : !!(st.auto);
        const globalMode = st.global_mode || st.mode || 'portrait';
        this.globalOrientationMode = globalMode;
        const sensor = st.sensor;
        const sensorOk = !!(sensor && sensor.available);
        // Auto is only "enabled" (green) when a REAL sensor source is live.
        // A blocked Auto policy stays selected but is rendered as degraded.
        tile.dataset.enabled = (auto && sensorOk) ? 'true' : 'false';
        tile.dataset.degraded = (auto && !sensorOk) ? 'true' : 'false';
        tile.dataset.mode = this.orientationMode;
        tile.dataset.globalMode = globalMode;
        const label = tile.querySelector('.qs-label');
        // The Quick Settings tile is a binary AUTO <-> LOCKED surface: every
        // auto variant (auto, auto-portrait, auto-landscape) reads as Auto,
        // every fixed mode reads as Locked.  The seven exact labels remain
        // in long-press and Settings.
        if (label) label.textContent = auto ? 'Auto' : 'Locked';
        const display = st.display || st.compositor || {};
        const applied = st.applied === true || display.applied === true;
        tile.title = 'Rotation: ' + (st.mode_label || this._rotateModeLabel(this.orientationMode))
            + ' | global ' + this._rotateModeLabel(globalMode)
            + ' | effective ' + (st.effective_orientation === undefined ? '?' : st.effective_orientation + '°')
            + ' | ' + (applied ? 'APPLIED' : 'NOT APPLIED')
            + (display.output ? (' on ' + display.output) : '')
            + (display.transform ? (' (' + display.transform + ')') : '')
            + (auto ? (' | sensor ' + (sensorOk ? 'available' : 'DEGRADED - no live sensor')) : '')
            + (st.transition_state ? (' | state ' + st.transition_state) : '')
            + (st.vnc_status ? (' | VNC ' + st.vnc_status) : '')
            + '\nTap = Auto/Locked, long-press = all seven modes';
    }

    _rotateModes() {
        return [
            ['auto', 'Auto (FULL)'], ['auto-portrait', 'Auto (PT)'], ['auto-landscape', 'Auto (LS)'],
            ['portrait', 'Locked (PT)'], ['landscape', 'Locked (LS)'],
            ['reverse-portrait', 'Locked (RPT)'], ['reverse-landscape', 'Locked (RLS)'],
        ];
    }

    _rotateModeLabel(mode) {
        const hit = this._rotateModes().find(([m]) => m === mode);
        return hit ? hit[1] : (mode || 'Portrait');
    }

    _openRotateMenu() {
        if (document.getElementById('qs-rotate-menu')) return;
        const modes = this._rotateModes();
        const menu = document.createElement('div');
        menu.id = 'qs-rotate-menu';
        menu.className = 'qs-rotate-menu';
        modes.forEach(([id, label]) => {
            const item = document.createElement('button');
            item.type = 'button';
            item.className = 'qs-rotate-item';
            item.textContent = label;
            if (id === this.orientationMode) item.classList.add('selected');
            item.addEventListener('click', (ev) => {
                ev.stopPropagation();
                menu.remove();
                this._setOrientation(id);
            });
            menu.appendChild(item);
        });
        const dismiss = (ev) => { if (menu && !menu.contains(ev.target)) menu.remove(); };
        menu.addEventListener('pointerdown', (ev) => ev.stopPropagation());
        document.body.appendChild(menu);
        setTimeout(() => document.addEventListener('pointerdown', dismiss, { once: true }), 0);
    }

    // ---- Bluetooth (A73): real BlueZ/rfkill/HCI status + powered toggle ----
    //
    // The provider reports a tri-state:
    //   powered=true   radio ON
    //   powered=false  BlueZ says the adapter is Powered=false
    //   powered=null   controller/service not ready yet -> UNKNOWN, never OFF
    // A registered hci0 plus a powered BlueZ adapter is the verified S10+
    // state; a missing adapter shows the real kernel/firmware blocker.
    static bluetoothRadioState(st) {
        if (!st || typeof st !== 'object') return null;
        if (typeof st.powered === 'boolean') return st.powered;
        if (st.state === 'off') return false;
        if (st.state === 'on' || st.state === 'discovering') return true;
        return null;
    }

    _bluetoothLabel(st) {
        if (!st) return 'BT<br>unknown';
        const s = st.state;
        if (s === 'on') return st.discovering ? 'BT<br>discovering' : 'BT<br>on';
        if (s === 'off') return 'BT<br>off';
        if (s === 'hardware_blocked') return 'BT<br>blocked';
        if (s === 'service_unavailable') return 'BT<br>no radio';
        if (s === 'unknown') return 'BT<br>checking';
        return 'BT<br>unknown';
    }

    _bluetoothDetail(st) {
        if (!st) return 'Bluetooth: status unavailable';
        const lines = ['Bluetooth: ' + (st.state || 'unknown')];
        if (st.adapter_present === false) lines.push('controller: no hci0 registered');
        else if (st.hci_devices && st.hci_devices.length) lines.push('controller: ' + st.hci_devices.join(', '));
        if (st.adapter_address) lines.push('address: ' + st.adapter_address);
        if (st.rfkill_present) {
            lines.push('rfkill: ' + (st.rfkill_soft_blocked ? 'soft-blocked' : 'unblocked') +
                (st.rfkill_hard_blocked ? ', HARD-blocked' : ''));
        }
        if (st.discovering === true) lines.push('discovery: active');
        else if (st.discovering === false) lines.push('discovery: idle');
        if (st.blocker) lines.push('blocker: ' + st.blocker);
        if (st.detail) lines.push(st.detail);
        lines.push('Tap = power on/off (real BlueZ/rfkill state)');
        return lines.join('\n');
    }

    async _syncBluetooth() {
        const tile = document.getElementById('qs-bluetooth');
        if (!tile) return;
        try {
            const st = await bridge.call('bluetooth', 'status', {});
            if (!st || st.success === false) {
                // A bridge/provider failure is UNKNOWN, never a fabricated OFF.
                this.state.bluetooth = null;
                tile.dataset.enabled = 'unknown';
                tile.dataset.state = 'unavailable';
                const label = tile.querySelector('.qs-label');
                if (label) label.innerHTML = 'BT<br>unknown';
                tile.title = 'Bluetooth status unavailable' +
                    (st && st.error ? (': ' + st.error) : '');
                return;
            }
            const radio = QuickSettings.bluetoothRadioState(st);
            this.state.bluetooth = radio;
            const known = typeof radio === 'boolean';
            tile.dataset.enabled = known ? (radio ? 'true' : 'false') : 'unknown';
            tile.dataset.state = (st.state) ? st.state : 'unknown';
            tile.dataset.adapterPresent = st.adapter_present === true ? 'true' : 'false';
            if (st.adapter_present === false) tile.dataset.state = 'no_adapter';
            if (st.discovering === true) tile.dataset.discovering = 'true';
            else delete tile.dataset.discovering;
            const label = tile.querySelector('.qs-label');
            if (label) label.innerHTML = this._bluetoothLabel(st);
            tile.title = this._bluetoothDetail(st);
        } catch (e) {
            // Never turn a failed status read into OFF.
            this.state.bluetooth = null;
            tile.dataset.enabled = 'unknown';
            tile.dataset.state = 'error';
            const label = tile.querySelector('.qs-label');
            if (label) label.innerHTML = 'BT<br>unknown';
            tile.title = 'Bluetooth status read failed: ' +
                (e && e.message ? e.message : 'bridge error');
        }
    }

    async _setBluetoothEnabled(enabled) {
        const el = document.getElementById('qs-bluetooth');
        if (el) el.dataset.pending = 'true';
        try {
            const grant = await bridge.requestCapability('bluetooth:manage', 'Toggle Bluetooth radio');
            if (grant === false) throw new Error('Bluetooth control permission denied');
            const result = await bridge.call('bluetooth', 'power', { enabled: !!enabled });
            if (!result || result.success !== true) {
                throw new Error((result && (result.error || result.detail)) || 'Bluetooth radio did not confirm');
            }
            this.state.bluetooth = Boolean(result.powered);
            this._updateUI();
            this._hapticSwitch();
            await this._syncBluetooth();
        } catch (error) {
            await this._syncBluetooth();
            this._osdNotice('Bluetooth unchanged: ' + (error && error.message ? error.message : 'backend unavailable'));
        } finally {
            if (el) delete el.dataset.pending;
        }
    }

    // ---- Location (A73/27000): canonical provider state, never a fix claim ----
    _locationLabel(st) {
        const state = (st && st.state) || (!st ? 'unavailable' : (st.enabled ? 'no_fix' : 'disabled'));
        const kind = st && (st.fix_kind || '');
        const source = st && String(st.fix_source || '');
        const isNetwork = kind === 'network' || /^(network|wifi|ip)/.test(source);
        switch (state) {
            case 'fixed':
                if (kind === 'satellite' || st.gnss_fix === true) return 'Location<br>GNSS fix';
                if (isNetwork) return 'Location<br>network fix';
                return 'Location<br>provider fix';
            case 'stale':
                if (isNetwork) return 'Location<br>network stale';
                return 'Location<br>stale fix';
            case 'searching': return 'Location<br>searching';
            case 'no_fix': return 'Location<br>no fix';
            case 'disabled': return 'Location<br>off';
            case 'error': return 'Location<br>error';
            case 'unavailable':
            default: return 'Location<br>unavailable';
        }
    }

    async _syncLocation() {
        const tile = document.getElementById('qs-location');
        if (!tile) return;
        try {
            const st = await bridge.call('location', 'get-status', {});
            if (!st || st.success === false) throw new Error((st && (st.error || st.detail)) || 'provider unavailable');
            const state = st.state || (st.enabled ? (st.location_fix_available ? 'fixed' : 'no_fix') : 'disabled');
            // Global master semantics (PHASE H): the tile reflects the
            // authoritative master switch (enabled) for ALL providers, NOT a
            // satellite-only toggle.  Individual provider preferences (gnss,
            // network, assistance) are preserved underneath the master.
            this.state.location = st.enabled === true;
            tile.dataset.enabled = this.state.location ? 'true' : 'false';
            tile.dataset.state = state;
            const label = tile.querySelector('.qs-label');
            if (label) label.innerHTML = !this.state.location ? 'Location<br>off' :
                (st.gnss_fix === true && st.fix_kind === 'satellite' ? 'Location<br>GNSS fix' :
                (st.state === 'searching' ? 'Location<br>searching' : 'Location<br>on'));
            const age = (typeof st.last_fix_age_s === 'number') ? (' | last provider fix ' + Math.round(st.last_fix_age_s) + ' s ago') : '';
            const acc = (typeof st.accuracy === 'number') ? (' | accuracy ±' + Math.round(st.accuracy) + ' m') : '';
            const provider = (st.provider || 'unknown') + ' (' + (st.provider_ready ? 'ready' : (st.provider_available ? 'installed, not answering' : 'unavailable')) + ')';
            const source = st.fix_source ? (' | source=' + st.fix_source + (st.fix_kind ? ' (' + st.fix_kind + ')' : '')) : '';
            tile.title = 'Location: ' + state
                + ' | provider=' + provider
                + source + age + acc
                + (st.detail ? ('\n' + st.detail) : '')
                + (st.gnss && st.gnss.blocker ? ('\nGNSS: ' + st.gnss.blocker) : '')
                + '\nTap = GLOBAL location master switch (provider preferences are preserved independently in Settings)';
        } catch (e) {
            this.state.location = false;
            tile.dataset.enabled = 'false';
            tile.dataset.state = 'unavailable';
            const label = tile.querySelector('.qs-label');
            if (label) label.innerHTML = this._locationLabel(null);
            tile.title = 'Location provider unavailable: ' + (e && e.message ? e.message : 'bridge error');
        }
    }

    async _setLocationEnabled(enabled) {
        const el = document.getElementById('qs-location');
        if (el) el.dataset.pending = 'true';
        try {
            // Home owns this device-wide control through its per-app
            // location:manage grant.  Asking permissions.request here is wrong:
            // it targets the caller and returns the raw RPC envelope, whose
            // denied response is truthy, so the old code could continue to a
            // second denied call.  If an owner has explicitly revoked the
            // grant, report the exact permission instead of pretending to hold
            // an interactive consent surface on this handset.
            const check = await bridge.call('permissions', 'check', { capability: 'location:manage' });
            if (check && check.denied === true) {
                throw new Error('Location control permission is denied (enable it in Settings › Permissions)');
            }
            // GLOBAL master switch semantics (PHASE H): the tile toggles the
            // authoritative master `enabled` policy for ALL system location
            // providers.  It does NOT mutate the individual provider
            // preferences (gnss/network/assistance), which persist underneath
            // the master and are controlled independently in Settings.
            const policy = { enabled: !!enabled };
            const result = await bridge.call('location', 'set-source-policy', policy);
            if (result && result.error_code === 'CAPABILITY_DENIED') {
                throw new Error('Location control permission is not granted (Settings › Permissions)');
            }
            if (!result || result.success !== true) {
                throw new Error((result && (result.error || result.detail)) || 'Location policy did not confirm');
            }
            await this._syncLocation();
            this._updateUI();
            this._hapticSwitch();
            document.dispatchEvent(new CustomEvent('nuxel:location-policy', {
                detail: { enabled: this.state.location }, bubbles: true,
            }));
        } catch (error) {
            await this._syncLocation();
            this._osdNotice('Location unchanged: ' + (error && error.message ? error.message : 'backend unavailable'));
        } finally {
            if (el) delete el.dataset.pending;
        }
    }

    // One synchronous paint from the last-known radio state.  Used when the
    // panel opens so the tiles are interactive on the same frame as the
    // gesture; _render() then refreshes providers after paint.  No allocation
    // beyond the tile lookup loop and never touches the network.
    _paintCached() {
        try {
            const wifi = document.getElementById('qs-wifi');
            if (wifi) {
                const known = typeof this.state.wifi === 'boolean';
                wifi.dataset.enabled = known ? (this.state.wifi ? 'true' : 'false') : 'unknown';
                const linkKnown = typeof this.wifiConnected === 'boolean';
                wifi.dataset.connected = linkKnown ? (this.wifiConnected ? 'true' : 'false') : 'unknown';
            }
            for (const id of Object.keys(this.state)) {
                if (id === 'wifi') continue;
                const el = document.getElementById('qs-' + id);
                if (!el) continue;
                if (el.dataset.enabled === 'busy' || el.dataset.pending === 'true') continue;
                const v = this.state[id];
                if (typeof v === 'boolean') el.dataset.enabled = v ? 'true' : 'false';
            }
        } catch (e) { /* paint must never throw during a gesture */ }
    }

    _render() {
        // PWNAGE-43000: paint the panel from cached state first, then refresh
        // providers on the next frame.  The panel must become interactive
        // immediately even if NetworkManager/BlueZ/GeoClue are slow.
        this._syncVerboseBoot();
        const now = Date.now();
        const refresh = () => {
            if (!this.isOpen) return;
            // Privacy/connection-detail providers are secondary to first paint.
            // Start them only after the panel is already on screen; the panel is
            // interactive from cached state before these requests leave.
            if (this.expanded) {
                this._syncPrivacy();
                this._syncIndicators();
            }
            if (!this._lastSyncAt || now - this._lastSyncAt > 15000) {
                this._lastSyncAt = Date.now();
                this._syncState();
                this._syncRotate();
            }
        };
        const raf = (window.requestAnimationFrame || (fn => setTimeout(fn, 0)));
        raf(() => raf(refresh));
    }

    // Called after a radio toggle so the 5 s privacy poll cannot paint an
    // in-between state (mic/cam flashing) while the toggle's own refresh runs.
    _invalidatePrivacy() {
        this._privacyGeneration = (this._privacyGeneration || 0) + 1;
        this._lastPrivacyRender = 0;
    }

    async _syncState(options) {
        // One provider refresh at a time.  Opening the panel while the
        // startup refresh was still in flight used to start a second
        // NetworkManager/BlueZ/GeoClue round-trip and repaint every tile twice.
        if (this._stateSyncPromise) return this._stateSyncPromise;
        this._stateSyncPromise = this._syncStateOnce(options);
        try { return await this._stateSyncPromise; }
        finally { this._stateSyncPromise = null; }
    }

    async _syncStateOnce(options) {
        const syncT0 = (typeof performance !== 'undefined' ? performance.now() : Date.now());
        const preserveRadio = !!(options && options.preserveRadio);
        const retainRadio = preserveRadio && typeof this.state.wifi === 'boolean';
        // Start the independent provider reads immediately.  Previously they
        // waited for getPhoneStatus(), which is the slowest call (measured
        // 1.8-2.4 s), so hydrating Bluetooth/location/DND/flashlight added its
        // latency on top instead of overlapping it.  The panel is already
        // painted from cache; this only shortens the truthful state hydration.
        const timed = (name, promise) => {
            const p0 = (typeof performance !== 'undefined' ? performance.now() : Date.now());
            return Promise.resolve(promise).then((v) => {
                nuxelPerfDiag('QS_PERF', { event: 'provider', name: name,
                    ms: Math.round((((typeof performance !== 'undefined' ? performance.now() : Date.now()) - p0) * 10)) / 10 });
                return v;
            }, (e) => {
                nuxelPerfDiag('QS_PERF', { event: 'provider', name: name, error: true,
                    ms: Math.round((((typeof performance !== 'undefined' ? performance.now() : Date.now()) - p0) * 10)) / 10 });
                throw e;
            });
        };
        const secondary = [timed('bluetooth', this._syncBluetooth()),
                           timed('location', this._syncLocation()),
                           timed('dnd', this._syncDnd()),
                           timed('flashlight', this._syncFlashlight()),
                           timed('mobile-data', this._syncMobileData())];
        const phoneT0 = (typeof performance !== 'undefined' ? performance.now() : Date.now());
        try {
            const status = await bridge.getPhoneStatus();
            const phoneMs = Math.round((((typeof performance !== 'undefined' ? performance.now() : Date.now()) - phoneT0) * 10)) / 10;
            this._phoneStatusMs = phoneMs;
            nuxelPerfDiag('QS_PERF', { event: 'provider', name: 'phone_status', ms: phoneMs });
            const hasNetwork = status && status.network &&
                typeof status.network === 'object';
            if (hasNetwork) {
                const net = status.network;
                // Preserve the tri-state: missing fields remain UNKNOWN.
                const radio = QuickSettings.wifiRadioState(net);
                if (radio !== null || !retainRadio) this.state.wifi = radio;
                const link = QuickSettings.wifiLinkState(net);
                if (link !== null || !preserveRadio) this.wifiConnected = link;
                // Serving-link quality drives the Wi-Fi arc fan (cached for
                // the next open so the bar and QS agree on bars).
                const level = QuickSettings.wifiLevel(net);
                if (level !== null || !preserveRadio) this.wifiLevel = level;
                if (net && typeof net.wifi_ssid === 'string') this.wifiSsid = net.wifi_ssid;
            } else {
                if (!retainRadio) this.state.wifi = null;
                if (!preserveRadio) { this.wifiConnected = null; this.wifiLevel = null; }
            }
            if (status && status.cellular) {
                // Real LTE/IMS facts from radiod: CS registered OR IMS
                // registered counts as a usable bearer (LTE denies CS here).
                const cell = QuickSettings.cellularState(status);
                this.cellular = cell;
                if (cell.registered !== null) this.mobileRegistered = cell.registered;
                if (cell.bars !== null) this.mobileBars = cell.bars;
            } else if (status && status.modem) {
                // ModemManager is absent on this handset; if no cellular block
                // arrived, keep the last known registration instead of
                // fabricating "connected" from a mock modem field.
                if (typeof this.mobileRegistered !== 'boolean') this.mobileRegistered = null;
            }
        } catch (e) {
            // An unavailable bridge is UNKNOWN, not a fabricated OFF.
            if (!retainRadio) this.state.wifi = null;
            if (!preserveRadio) this.wifiConnected = null;
        }
        this._updateUI();
        // Independent providers run concurrently; one slow radio never blocks
        // the others.  Each keeps its own tri-state/generation guard.
        try { await Promise.allSettled(secondary); } catch (e) {}
        this._lastSyncMs = Math.round(((typeof performance !== 'undefined' ? performance.now() : Date.now()) - syncT0) * 10) / 10;
        nuxelPerfDiag('QS_PERF', { event: 'sync', ms: this._lastSyncMs,
                                   wifi: this.state.wifi, link: this.wifiConnected });
    }

    _wifiLinkLabel() {
        if (this.wifiConnected === null) return 'network unknown';
        return this.wifiConnected ? 'network connected' : 'radio on, not connected';
    }

    // State-only diagnostic for the live launcher log.  It emits when the
    // effective radio/link state changes, never on every poll, and never
    // includes an SSID, address or credential.
    _traceWifiState() {
        const radio = typeof this.state.wifi === 'boolean'
            ? (this.state.wifi ? 'ON' : 'OFF') : 'UNKNOWN';
        const link = typeof this.wifiConnected === 'boolean'
            ? (this.wifiConnected ? 'CONNECTED' : 'DISCONNECTED') : 'UNKNOWN';
        const key = radio + '/' + link;
        if (key === this._wifiTraceKey) return;
        this._wifiTraceKey = key;
        const line = 'QS_WIFI radio=' + radio + ' link=' + link;
        try {
            const diag = window.webkit && window.webkit.messageHandlers &&
                window.webkit.messageHandlers.nuxelDiag;
            if (diag) diag.postMessage(line);
            else if (window.NuxelHost && window.NuxelHost.available && window.NuxelHost.statusRead) {
                // No native diag channel on the desktop/VM host.
            } else if (console && console.log) console.log('[qs] ' + line);
        } catch (e) { /* evidence must never break the tile */ }
    }

    _updateUI() {
        for (const [id, enabled] of Object.entries(this.state)) {
            if (id === 'wifi') continue;
            const el = document.getElementById(`qs-${id}`);
            if (!el) continue;
            const next = enabled ? 'true' : 'false';
            if (el.dataset.enabled !== next) el.dataset.enabled = next;
        }

        const wifi = document.getElementById('qs-wifi');
        if (!wifi) return;
        const radioKnown = typeof this.state.wifi === 'boolean';
        const linkKnown = typeof this.wifiConnected === 'boolean';
        wifi.dataset.enabled = radioKnown ? (this.state.wifi ? 'true' : 'false') : 'unknown';
        wifi.dataset.radioEnabled = radioKnown ? (this.state.wifi ? 'true' : 'false') : 'unknown';
        wifi.dataset.connected = linkKnown ? (this.wifiConnected ? 'true' : 'false') : 'unknown';
        const label = wifi.querySelector('.qs-label');
        if (label) {
            label.textContent = 'WiFi';
        }
        const radio = radioKnown ? (this.state.wifi ? 'ON' : 'OFF') : 'CHECKING/UNKNOWN';
        wifi.title = 'Wi-Fi radio: ' + radio + ' | ' + this._wifiLinkLabel()
            + '\nTap = turn the Wi-Fi radio on/off';
        this._traceWifiState();
    }
}

document.addEventListener('DOMContentLoaded', () => {
    // Load the durable settings document first so the tile reflects the stored
    // value immediately (and migrates any pre-A33 local flag once).
    if (window.NuxelSettings) {
        try { window.NuxelSettings.load('verbose-boot'); } catch (e) { /* offline is fine */ }
    }
    window.qs = new QuickSettings();
});

/* OPERATION XXXVIII A73/27000: Quick Settings Location tile long-press opens
 * the Nuxel Settings Location tab.  Tap still toggles the master location
 * switch; long-press (600 ms) or context menu opens Settings on the location
 * panel, selecting the same tab the user would tap.  Uses the global
 * appRegistry / nuxel fallbacks so it works on whichever launcher build is
 * installed. */
(function () {
  'use strict';
  function openLocationSettings() {
    try {
      if (window.nuxel && typeof window.nuxel.openSettingsTab === 'function') {
        window.nuxel.openSettingsTab('location');
        return;
      }
    } catch (e) {}
    try {
      if (window.appRegistry && typeof window.appRegistry.launchApp === 'function') {
        window.appRegistry.launchApp('nuxel-settings');
      }
    } catch (e) {}
    try {
      document.dispatchEvent(new CustomEvent('nuxel:open-settings-tab', { detail: { tab: 'location' }, bubbles: true }));
    } catch (e) {}
    try {
      var frame = document.querySelector('iframe.pwa-frame[title="Settings"]');
      if (frame && frame.contentWindow) {
        frame.contentWindow.postMessage({ type: 'nuxel:open-settings-tab', tab: 'location' }, window.location.origin);
      }
    } catch (e) {}
  }
  function wire() {
    var tile = document.getElementById('qs-location');
    if (!tile || tile.dataset.longpressWired === '1') return;
    tile.dataset.longpressWired = '1';
    var timer = null, fired = false;
    function arm() { fired = false; if (timer) clearTimeout(timer); timer = setTimeout(function () { fired = true; tile.dataset.longpress = 'true'; setTimeout(function () { delete tile.dataset.longpress; }, 400); openLocationSettings(); }, 600); }
    function disarm() { if (timer) { clearTimeout(timer); timer = null; } }
    tile.addEventListener('contextmenu', function (ev) { ev.preventDefault(); openLocationSettings(); });
    tile.addEventListener('pointerdown', arm);
    tile.addEventListener('pointerup', disarm);
    tile.addEventListener('pointerleave', disarm);
    tile.addEventListener('pointercancel', disarm);
    tile.addEventListener('touchstart', arm, { passive: true });
    tile.addEventListener('touchend', disarm);
    tile.addEventListener('touchcancel', disarm);
    tile.addEventListener('click', function (ev) {
      if (fired || tile.dataset.longpress === 'true') { ev.preventDefault(); ev.stopImmediatePropagation(); }
    }, true);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', wire);
  else wire();
})();
