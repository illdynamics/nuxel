/**
 * Nuxel shared bridge client (pwa/nuxel-common/bridge.js)
 *
 * A single bridge client shared by every PWA. Loaded as an ES module:
 *
 *     <script type="module" src=".../bridge.js"></script>
 *
 * As a module it both exports named entry points and sets the UMD-style
 * global `window.NuxelBridge` (and `window.NuxelBridgeClient`) so classic
 * scripts that defer until after load can also use the shared singleton.
 *
 * Exposes:
 *   - `call(namespace, verb, params)` — generic bridge RPC with a mock
 *     fallback when the bridge is unreachable.
 *   - `subscribe(capability, event, callback)` — SSE subscription via
 *     `/bridge/subscribe` (falls back to a local event bus if SSE fails).
 *   - `on` / `off` local event bus, capability helpers, native wrappers.
 *
 * Bridge protocol pin
 * -------------------
 * `NUXEL_BRIDGE_VERSION` is the PWA<->host PROTOCOL contract, pinned in
 * `pwa/nuxel-common/bridge-version.json` and declared by every app manifest as
 * `nuxel.bridge_version`. The host publishes it in `/ping` (`bridge_version`).
 * A mismatch is LOUD and terminal for this client: it is never downgraded to
 * mock mode, because a silent mock fallback on a version skew is exactly how an
 * app ends up "working" against a host that cannot serve it.
 *
 * Token resolution order (first source that yields a token wins):
 *   1. `window.__NUXEL_TOKEN__`   (injected by the native PWA launcher)
 *   2. `/var/lib/nuxel/.api-token` (local API token file)
 *   3. `localStorage['nuxel-bridge-token']` (dev fallback)
 *   Otherwise a per-session token is bootstrapped from `POST /auth/token`.
 */

const API_URL = (typeof globalThis !== 'undefined' && globalThis.NUXEL_API_URL) ||
    'http://127.0.0.1:8080/api/v1';

// Pinned PWA<->host protocol version. MUST equal pwa/nuxel-common/bridge-version.json's
// "bridge_version"; tools/s10plus/a33/verify-app-registry.py fails the build if
// these two ever disagree. (Literal on purpose: it must work with no network.)
export const NUXEL_BRIDGE_VERSION = '1';
export const NUXEL_BRIDGE_VERSION_PIN_URL = '/pwa/nuxel-common/bridge-version.json';

/** Thrown when the host's bridge_version does not match the pinned contract. */
export class NuxelBridgeVersionError extends Error {
    constructor(expected, got) {
        super('nuxel bridge_version mismatch: app pin=' + expected + ' host=' + got +
            ' — refusing to run against a skewed host (no silent mock fallback)');
        this.name = 'NuxelBridgeVersionError';
        this.code = 'NUXEL_BRIDGE_VERSION_MISMATCH';
        this.expected = expected;
        this.got = got;
    }
}

// Local fallback data used when the bridge is unreachable (mock mode).
const MOCK_STORE = {};

export class NuxelBridgeClient {
    constructor(opts) {
        opts = opts || {};
        this.apiUrl = opts.apiUrl || API_URL;
        this.appId = opts.appId || (typeof document !== 'undefined' && document.querySelector && document.querySelector('meta[name="nuxel-app-id"]')
            ? document.querySelector('meta[name="nuxel-app-id"]').content
            : 'org.nuxel.Platform');
        this.token = '';
        this.connected = false;
        this.mockMode = false;
        this.bridgeVersion = NUXEL_BRIDGE_VERSION;   // the pinned contract
        this.hostVersion = null;                     // implementation version reported by the host
        this.versionMismatch = null;                 // {expected, got} once a mismatch is seen
        this.pinVerified = false;                    // did bridge-version.json agree with the literal?
        this.capabilities = new Map();
        this.listeners = new Map();
        this._sseSources = new Map();
        this._seen = new Set();
        this._initPromise = null;
        // Keyring operations use a per-page token bound to this app id.  It is
        // kept in memory only and never written to localStorage/IndexedDB.
        this._keyringToken = '';
        this._keyringTokenExpiry = 0;
    }

    /* ---- Token acquisition ---- */

    async _resolveToken() {
        const g = typeof window !== 'undefined' ? window : globalThis;

        // 1. window.__NUXEL_TOKEN__ (injected by the native PWA launcher).
        // The launcher injects a process/device token, not an app identity.
        // Acting routes always use _appBoundToken(), so do not let this
        // process token masquerade as this frame's identity in /ping/etc.
        if (g.__NUXEL_TOKEN__) {
            this.token = g.__NUXEL_TOKEN__;
            return this.token;
        }

        // 2. /var/lib/nuxel/.api-token (local API token file)
        try {
            const fileRes = await fetch('/var/lib/nuxel/.api-token');
            if (fileRes && fileRes.ok) {
                const body = (await fileRes.text()).trim();
                if (body) {
                    this.token = body;
                    this._persistToken(body);
                    return body;
                }
            }
        } catch (e) { /* not reachable from a plain browser page */ }

        // 3. localStorage fallback
        try {
            const local = (g.localStorage && g.localStorage.getItem('nuxel-bridge-token')) || '';
            // G0: token app identity is enforced server-side on every route.
            // A cached token for a different app is never sent as this app.
            if (local && this._tokenMatchesApp(local)) {
                this.token = local;
                return local;
            }
            if (local) {
                try { g.localStorage.removeItem('nuxel-bridge-token'); } catch (e) { /* ignore */ }
            }
        } catch (e) { /* localStorage unavailable */ }

        // 4. No local token — bootstrap a per-session token from the server.
        try {
            const res = await fetch(this.apiUrl + '/auth/token', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ app_id: this.appId }),
            });
            if (res.ok) {
                const data = await res.json();
                if (data && data.token) {
                    this.token = data.token;
                    this._persistToken(data.token);
                    return this.token;
                }
            }
        } catch (e) { /* bridge unreachable — mock mode */ }

        return this.token;
    }

    /**
     * The HTTP bridge records token -> app_id server-side.  The browser copy is
     * only a cache, so it must carry that binding too; a value cached by an
     * earlier app must never be replayed as this app's identity.
     */
    _tokenMatchesApp(token) {
        try {
            const rec = typeof localStorage !== 'undefined' && localStorage
                ? JSON.parse(localStorage.getItem('nuxel-bridge-token-app') || 'null') : null;
            if (rec && rec.app_id) return rec.app_id === this.appId;
            // Legacy cache with no recorded owner: discard rather than guess.
            return false;
        } catch (e) {
            return false;
        }
    }

    _persistToken(token) {
        try {
            if (typeof localStorage !== 'undefined' && localStorage) {
                localStorage.setItem('nuxel-bridge-token', token);
                localStorage.setItem('nuxel-bridge-token-app', JSON.stringify({ app_id: this.appId }));
            }
        } catch (e) { /* ignore */ }
    }

    async _init() {
        // Only a SUCCESSFUL init is cached.  A transient failure (bridge
        // restarting, HTTP 409 during boot) previously stayed sticky for the
        // whole page lifetime and silently forced every later call into mock
        // mode.
        if (this._initPromise && (this.connected || this.versionMismatch)) return this._initPromise;
        this._initPromise = (async () => {
            try {
                await this._verifyVersionPin();
                await this._resolveToken();
                // /ping is a read-only status endpoint on the host (GET).  It
                // was POSTed here, answered 404 and put every app that raced
                // this init into mock mode — which then reported a healthy
                // bridge as "location provider is unavailable".
                const ping = await this._request('/ping');
                if (ping && (ping.status === 'ok' || ping.success === true)) {
                    this.hostVersion = ping.version || null;
                    const hostProto = ping.bridge_version;
                    if (hostProto !== this.bridgeVersion) {
                        // Loud, explicit, NON-recoverable-by-mock: the host contract
                        // does not match the pin this app was built against.
                        this.versionMismatch = { expected: this.bridgeVersion, got: hostProto === undefined ? null : hostProto };
                        this.connected = false;
                        this.mockMode = false;
                        console.error('[Bridge] VERSION MISMATCH — pinned bridge_version=' + this.bridgeVersion +
                            ' but host declares ' + JSON.stringify(hostProto) +
                            '. The bridge is NOT usable and will NOT fall back to mock data.');
                        this._emit('bridge:version-mismatch', this.versionMismatch);
                        return;
                    }
                    this.connected = true;
                    this.mockMode = false;
                    this._loadCapabilities();
                }
            } catch (e) {
                this.connected = false;
                this.mockMode = true;
                console.warn('[Bridge] not connected, using mock fallback:', e && e.message);
            }
        })();
        return this._initPromise;
    }

    /* ---- Version pin ---- */

    /**
     * Cross-check the compiled-in pin against pwa/nuxel-common/bridge-version.json.
     * A drift between the literal and the JSON is a packaging bug (the rootfs
     * installs /etc/nuxel/bridge-version.json from the same file), so it is
     * reported as an error and disables the client rather than being ignored.
     * Unreachable pin file (file://, offline node) is NOT an error: the literal
     * is authoritative and the verifier checks the two offline.
     */
    async _verifyVersionPin() {
        if (this.pinVerified) return true;
        let pinUrl = NUXEL_BRIDGE_VERSION_PIN_URL;
        try {
            if (typeof import.meta !== 'undefined' && import.meta.url) {
                const u = new URL('./bridge-version.json', import.meta.url);
                if (u.protocol === 'http:' || u.protocol === 'https:') pinUrl = u.href;
            }
        } catch (e) { /* keep the absolute path */ }
        try {
            const res = await fetch(pinUrl, { cache: 'no-store' });
            if (res && res.ok) {
                const doc = await res.json();
                if (doc && doc.bridge_version && doc.bridge_version !== NUXEL_BRIDGE_VERSION) {
                    this.versionMismatch = { expected: NUXEL_BRIDGE_VERSION, got: doc.bridge_version };
                    console.error('[Bridge] the pin file ' + pinUrl + ' declares bridge_version=' + doc.bridge_version +
                        ' but bridge.js is built with ' + NUXEL_BRIDGE_VERSION + ' — packaging bug.');
                    this._emit('bridge:version-mismatch', this.versionMismatch);
                    return false;
                }
                if (doc && doc.host_version) this.hostVersion = this.hostVersion || doc.host_version;
                this.pinVerified = true;
                return true;
            }
        } catch (e) { /* pin file not reachable from this surface — literal stands */ }
        this.pinVerified = true;
        return true;
    }

    /** True when the host and this client agree on the pinned protocol version. */
    isVersionCompatible() {
        return this.versionMismatch === null;
    }

    /** The pinned protocol version (what app manifests must declare). */
    getBridgeVersion() {
        return this.bridgeVersion;
    }

    /** The host implementation version reported by /ping, or null. */
    getHostVersion() {
        return this.hostVersion;
    }

    /**
     * Check an app manifest against the pin. Returns {compatible, declared, expected}.
     * `nuxel.bridge_version` is REQUIRED: a manifest without it is incompatible.
     */
    static checkManifest(manifest) {
        const declared = manifest && manifest.nuxel && manifest.nuxel.bridge_version;
        return { compatible: declared === NUXEL_BRIDGE_VERSION, declared: declared === undefined ? null : declared, expected: NUXEL_BRIDGE_VERSION };
    }

    /* ---- Low-level request ---- */

    async _request(endpoint, data, method, retried = false) {
        method = method || 'GET';
        const url = this.apiUrl + endpoint;
        const options = {
            method,
            headers: { 'Content-Type': 'application/json' },
        };
        // Acting routes (/rpc, /auth/*) require an app-bound token: a shared
        // host token authenticates the process but carries no app identity and
        // the G0 binding rejects it.  Get one from the launcher relay; if the
        // relay is unavailable, do not send an unrelated identity.
        const authority = ['/rpc', '/auth/app-token'].some((p) => endpoint.indexOf(p) === 0);
        let tok = '';
        if (authority) {
            // A cached self-bootstrap token (issuer=self-bootstrap) is an
            // app-scoped session but never carries launcher authority.  For
            // owner-level RPCs the caller asks _requestAuthority() to force a
            // fresh launcher-minted token instead of silently reusing the
            // cached general-purpose session token.
            tok = (this._authorityToken && this._authorityTokenExpiry > Date.now())
                ? this._authorityToken : '';
            if (!tok) tok = await this._appBoundToken();
        } else {
            tok = this.token || await this._appBoundToken();
        }
        if (tok) options.headers['Authorization'] = 'Bearer ' + tok;
        // Pin header (bridge-version.json "http_header"): the host answers 409
        // version_mismatch instead of silently serving a skewed contract.
        options.headers['X-Nuxel-Bridge-Version'] = NUXEL_BRIDGE_VERSION;
        if (method === 'POST') options.body = JSON.stringify(data || {});
        /* Acting routes: never send an anonymous request.  Retry the mint a
           couple of times (the native relay answer can lose a race with this
           page's own init), then use the classic 401 re-mint. */
        if (authority && !tok) {
            for (let i = 0; i < 3 && !tok; i++) {
                await new Promise((r) => setTimeout(r, 400));
                tok = await this._appBoundToken();
            }
            if (!tok) {
                const e = new Error('bridge authorization unavailable: no app-bound token');
                e.status = 401; e.code = 'authorization_unavailable';
                throw e;
            }
            options.headers['Authorization'] = 'Bearer ' + tok;
        }
        const res = await fetch(url, options);
        if (res.status === 401 && !retried) {
            this.token = ''; this._pageBoundToken = ''; this._keyringToken = '';
            this._authorityToken = ''; this._authorityTokenExpiry = 0;
            return this._request(endpoint, data, method, true);
        }
        if (!res.ok) {
            // A refusal body carries the machine-readable reason (error/detail).
            // Attach it so a caller can act on the refusal instead of string-
            // matching 'bridge HTTP 404' — the activation path depends on this
            // (unknown_app vs invalid_app_id are different UI states).
            let body = null;
            try { body = await res.json(); } catch (e) { body = null; }
            const err = new Error('bridge HTTP ' + res.status
                + (body && body.error ? ' (' + body.error + ')' : ''));
            err.status = res.status;
            err.code = (body && body.error) ? body.error : ('http_' + res.status);
            err.detail = (body && body.detail) || null;
            err.body = body;
            throw err;
        }
        return res.json();
    }

    async _loadCapabilities() {
        try {
            const caps = await this._request('/capabilities', { app_id: this.appId });
            const list = (caps && caps.capabilities) ? caps.capabilities : [];
            (list || []).forEach((c) => {
                const id = c && (c.id || c);
                if (id) this.capabilities.set(id, true);
            });
        } catch (e) { /* ignore */ }
    }

    /* ---- Launcher -> app activation (briq-04c rev 2) ---- */

    /**
     * Resolve an app id to an activation DESCRIPTOR through the privileged
     * service. This is the launcher-to-app bridge: the bridge — not the page —
     * decides what an app id means, and it never executes anything (it returns a
     * `url` for a PWA or a registry-listed `native_binary` for a native app).
     *
     * Returns the descriptor, or throws on a refusal (unknown_app /
     * invalid_app_id / registry_unavailable) so a caller cannot mistake a
     * refusal for a launch. `launchable: false` (e.g. an app tree that is
     * declared but not landed) is a successful answer, not an error.
     */
    async activateApp(targetId, source) {
        await this._init();
        if (this.versionMismatch) {
            throw new NuxelBridgeVersionError(this.versionMismatch.expected, this.versionMismatch.got);
        }
        const res = await this._request('/apps/activate', {
            app_id: this.appId, target: targetId, source: source || 'launcher',
        }, 'POST');
        if (res && res.success === false) {
            const err = new Error('activation refused: ' + (res.error || 'unknown'));
            err.code = res.error;
            err.detail = res.detail || null;
            throw err;
        }
        return res;
    }

    /** The bounded activation history the Console app observes. */
    async recentActivations() {
        await this._init();
        return this._request('/apps/recent', null, 'GET');
    }

    /** Read-only GET through the one shared client (token + version pin). */
    async request(endpoint, data, method) {
        return this._request(endpoint, data || null, method || 'GET');
    }

    async get(endpoint) {
        await this._init();
        if (this.versionMismatch) {
            throw new NuxelBridgeVersionError(this.versionMismatch.expected, this.versionMismatch.got);
        }
        return this._request(endpoint, null, 'GET');
    }

    /**
     * Wait (bounded) until the shared bridge has finished initialising.
     * Boot-time `call()`s used to run before the module's own load-time
     * `_init()` had verified the version pin, which made the host answer 409
     * and turned a healthy bridge into a fake "provider unavailable".  Resolves
     * true when the client is ready or has definitively failed, false on
     * timeout.
     */
    async whenReady(timeoutMs) {
        const deadline = Date.now() + (timeoutMs || 15000);
        while (Date.now() < deadline) {
            if (this.versionMismatch) return true;    // definitive refusal
            if (this.connected) return true;          // ready
            // No successful init yet (a boot race, a bridge restart, or the
            // module's own load-time init): drive ONE initialisation and wait
            // for its outcome instead of reporting the app unavailable.
            try { await this._init(); } catch (e) { /* retried below */ }
            if (this.versionMismatch || this.connected) return true;
            await new Promise((r) => setTimeout(r, 250));
        }
        return this.connected || !!this.versionMismatch;
    }

    /* ---- Generic RPC with mock fallback ---- */

    async call(namespace, verb, params) {
        // Keyring operations must NEVER use the generic mock fallback.  Route
        // them through the dedicated fail-closed client even if an app calls
        // the generic method by mistake.
        if (namespace === 'keyring') return this.keyring(verb, params);
        await this._init();
        if (this.versionMismatch) {
            // Protocol skew is not an availability problem: mock data would make a
            // skewed app look healthy. Fail the call instead.
            throw new NuxelBridgeVersionError(this.versionMismatch.expected, this.versionMismatch.got);
        }
        // A late initialisation (or a recovered boot race) must not leave the
        // client flagged as mock: every successful call clears both flags.
        this.mockMode = false;
        const payload = { app_id: this.appId, namespace, verb, params: params || {} };
        try {
            const res = await this._request('/rpc', payload, 'POST');
            if (res && res.result !== undefined) {
                this.connected = true;
                this.mockMode = false;
                return res.result;
            }
            if (res && res.success === false) throw new Error((res.error) || ('bridge error on ' + namespace + '.' + verb));
            return res;
        } catch (e) {
            if (namespace === 'penguru') throw e;
            // Graceful mock fallback when the bridge is unreachable.
            this.connected = false;
            this.mockMode = true;
            // Remote access is a real device capability.  A demo fallback here
            // would let an app display a fabricated connected state.
            if (namespace === 'system' && verb === 'remote-desktop') {
                return { success: false, offline: true, state: 'unavailable',
                    error: 'Nuxel bridge is unreachable; remote-desktop status/control was not performed' };
            }
            return this._mockCall(namespace, verb, payload.params);
        }
    }

    /**
     * Fetch a Bridge session token bound to this app via the trusted Home
     * relay.  Unlike a shared host token, this token carries an app_id and is
     * accepted by the app-identity binding; authority RPCs additionally
     * require that the native launcher minted it.  Never persisted: it is
     * short-lived and bound to this page's identity.
     */
    async _pageToken() {
        try {
            const t = await this._appBoundToken();
            if (t) return t;
        } catch (e) { /* fall through to the shared host token */ }
        try { return await this._resolveToken(); } catch (e) { return null; }
    }

    /** Exchange this device's launcher secret for a short-lived token bound to
     *  this page's app id.  Uses exactly the relay message the native host
     *  answers; resolves '' when the reply is denied or lost. */
    async _mintPageToken() {
        if (typeof window === 'undefined' || !window.postMessage) return '';
        const bytes = new Uint8Array(16);
        const c = window.crypto;
        if (!c || typeof c.getRandomValues !== 'function') return '';
        c.getRandomValues(bytes);
        const nonce = Array.prototype.map.call(bytes, (b) => ('0' + b.toString(16)).slice(-2)).join('');
        return new Promise((resolve) => {
            let done = false;
            const finish = (v) => { if (done) return; done = true; window.removeEventListener('message', onMessage); resolve(String(v || '')); };
            function onMessage(event) {
                if (event.source !== window || event.origin !== window.location.origin) return;
                const data = event.data || {};
                if (data.type !== 'nuxel-keyring-token' || data.nonce !== nonce) return;
                finish(data.token || '');
            }
            window.addEventListener('message', onMessage);
            setTimeout(() => finish(''), 4000);
            try {
                window.postMessage({ type: 'nuxel-keyring-mint', app_id: (this.appId || 'org.nuxel.Home'), nonce: nonce }, window.location.origin);
            } catch (e) { finish(''); }
        });
    }

    /** Return a cached app-bound session token, minted via the launcher relay. */
    async _appBoundToken() {
        if (this._pageBoundToken && Date.now() < (this._pageBoundExpiry || 0)) return this._pageBoundToken;
        /* Launcher top frame: the injected native relay mints for this same
           window.  An iframe-only path would wait forever and time out, which
           made every authority RPC (apps/exec, security) fail on a cold page. */
        const topFrame = (typeof window !== 'undefined') && window.top === window;
        if (topFrame) {
            try {
                const t = await this._mintPageToken();
                if (t) { this._pageBoundToken = t; this._pageBoundExpiry = Date.now() + 3000 * 1000; return t; }
            } catch (e) { /* fall through */ }
        }
        try {
            const t = await this._keyringLauncherToken();
            this._pageBoundToken = t || '';
            this._pageBoundExpiry = Date.now() + 3000 * 1000;
        } catch (e) {
            this._pageBoundToken = '';
        }
        return this._pageBoundToken;
    }

    /** Explicitly force a launcher-minted token for an authority RPC.
     *
     * General bridge calls may use a self-bootstrapped app session, which is
     * enough for read-only status but deliberately NOT enough for owner-level
     * operations.  Settings enrollment calls this first so the next /rpc
     * carries issuer=nuxel-launcher minted by the trusted top-frame relay.
     */
    async requestAuthorityToken() {
        if (this._authorityToken && this._authorityTokenExpiry > Date.now()) {
            return this._authorityToken;
        }
        this._pageBoundToken = ''; this._pageBoundExpiry = 0;
        this._keyringToken = ''; this._keyringTokenExpiry = 0;
        let tok = '';
        try {
            if (typeof window !== 'undefined' && window.parent && window.parent !== window) {
                tok = await this._keyringLauncherToken();
            } else {
                tok = await this._mintPageToken();
            }
        } catch (e) { tok = ''; }
        if (tok) {
            this._authorityToken = tok;
            this._authorityTokenExpiry = Date.now() + 3000 * 1000;
            this._pageBoundToken = tok;
            this._pageBoundExpiry = this._authorityTokenExpiry;
        }
        return tok || '';
    }

    /** Owner-authority RPC with a forced launcher-minted app token.
     *
     * Use for fingerprint enrollment and other actions that the bridge only
     * accepts from issuer=nuxel-launcher.  Never silently falls back to a
     * self-bootstrapped session or mock success.
     */
    async authorityCall(namespace, verb, params) {
        await this._init();
        if (this.versionMismatch) {
            throw new NuxelBridgeVersionError(this.versionMismatch.expected, this.versionMismatch.got);
        }
        const token = await this.requestAuthorityToken();
        if (!token) {
            return { success: false, error: 'launcher_token_required',
                     detail: 'The authenticated Settings launcher relay could not mint an enrollment token.' };
        }
        const body = { app_id: this.appId, namespace: namespace, verb: verb, params: params || {} };
        let res;
        try {
            res = await fetch(this.apiUrl + '/rpc', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': 'Bearer ' + token,
                    'X-Nuxel-Bridge-Version': NUXEL_BRIDGE_VERSION,
                },
                body: JSON.stringify(body),
            });
        } catch (e) {
            return { success: false, offline: true,
                     error: 'bridge_unreachable',
                     detail: 'The local Nuxel bridge could not be reached for ' + namespace + '.' + verb };
        }
        let doc = null;
        try { doc = await res.json(); } catch (e) { doc = null; }
        if (!res.ok) {
            const err = (doc && doc.error) || ('http_' + res.status);
            if (res.status === 401 || res.status === 403) {
                this._authorityToken = ''; this._authorityTokenExpiry = 0;
            }
            return { success: false, error: err,
                     detail: (doc && doc.detail) || 'The bridge refused the operation.',
                     status: res.status };
        }
        const result = doc && doc.result !== undefined ? doc.result : doc;
        if (!result || typeof result !== 'object') {
            return { success: false, error: 'invalid_bridge_response' };
        }
        return result;
    }

    /** Authenticated fetch against the local Bridge API (app-bound token). */
    async bridgeFetch(path, options) {
        const opts = Object.assign({}, options || {});
        const headers = Object.assign({}, opts.headers || {});
        const token = await this._pageToken();
        if (token) headers.Authorization = 'Bearer ' + token;
        headers['X-Nuxel-Bridge-Version'] = NUXEL_BRIDGE_VERSION;
        opts.headers = headers;
        return fetch(this.apiUrl + path, opts);
    }

    /* ---- Nuxel Vault / Authenticator keyring (fail closed) ---- */

    /**
     * Obtain a fresh per-page token bound to this app id.  It is deliberately
     * not persisted: the shared origin's localStorage may hold a token issued
     * for a different app, and replaying it must not grant keyring access.
     */
    _keyringLauncherToken() {
        return new Promise((resolve, reject) => {
            if (typeof window === 'undefined' || !window.parent) {
                reject(new Error('not-embedded'));
                return;
            }
            const parent = window.parent;
            const topFrame = parent === window;
            if (topFrame && this.appId !== 'org.nuxel.Home') { reject(new Error('not-launcher')); return; }
            const bytes = new Uint8Array(16);
            const cryptoObj = (typeof globalThis !== 'undefined' && globalThis.crypto) ||
                (typeof window !== 'undefined' && window.crypto) || null;
            if (!cryptoObj || !cryptoObj.getRandomValues) { reject(new Error('csprng-unavailable')); return; }
            cryptoObj.getRandomValues(bytes);
            const nonce = Array.prototype.map.call(bytes, (b) => ('0' + b.toString(16)).slice(-2)).join('');
            let done = false;
            const timer = setTimeout(() => {
                if (done) return;
                done = true;
                window.removeEventListener('message', onMessage);
                reject(new Error('launcher-token-timeout'));
            }, 5000);
            function onMessage(event) {
                if (event.source !== parent || event.origin !== window.location.origin) return;
                const data = event.data || {};
                if (data.type !== 'nuxel-keyring-token' || data.nonce !== nonce) return;
                if (done) return;
                done = true;
                clearTimeout(timer);
                window.removeEventListener('message', onMessage);
                if (!data.token) reject(new Error('launcher-token-denied'));
                else resolve(String(data.token));
            }
            window.addEventListener('message', onMessage);
            try {
                parent.postMessage({ type: topFrame ? 'nuxel-keyring-mint' : 'nuxel-keyring-token-request',
                    app_id: this.appId, nonce: nonce }, window.location.origin);
            } catch (e) {
                done = true;
                clearTimeout(timer);
                window.removeEventListener('message', onMessage);
                reject(new Error('launcher-token-post-failed'));
            }
        });
    }

    async _keyringAuthToken() {
        const now = Date.now();
        if (this._keyringToken && now < this._keyringTokenExpiry) return this._keyringToken;
        // Iframe path: ask the trusted Home relay for a token bound to this app
        // id.  WebKit sends no Referer from iframes, so this is the strong path.
        if (typeof window !== 'undefined' && window.parent && window.parent !== window) {
            try {
                const launcherToken = await this._keyringLauncherToken();
                this._keyringToken = launcherToken;
                this._keyringTokenExpiry = now + 3000 * 1000; // refresh well before the 1h TTL
                return launcherToken;
            } catch (e) {
                // Fail closed.  A self-issued token has no app-route proof and
                // the server rejects it; falling back would only hide the cause.
                throw new Error('launcher-token: ' + ((e && e.message) || 'failed'));
            }
        }
        const res = await fetch(this.apiUrl + '/auth/token', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-Nuxel-Bridge-Version': NUXEL_BRIDGE_VERSION,
            },
            body: JSON.stringify({ app_id: this.appId }),
        });
        if (!res || !res.ok) throw new Error('keyring token unavailable');
        const doc = await res.json();
        if (!doc || !doc.token) throw new Error('keyring token missing');
        this._keyringToken = String(doc.token);
        const ttl = Number(doc.ttl || 3600);
        this._keyringTokenExpiry = now + Math.max(30, ttl - 60) * 1000;
        return this._keyringToken;
    }

    /**
     * Scoped keyring RPC.  Returns a structured result and NEVER a mock success.
     *
     * Failure contract (asserted by tests):
     *   {success:false, offline:true, state:'unavailable', error:'bridge_unreachable'}
     * when the bridge/provider is absent.  No secret is written to any browser
     * storage on this path.
     */
    async keyring(verb, params) {
        if (typeof verb !== 'string' || !verb) {
            return { success: false, state: 'invalid_request', error: 'invalid_request' };
        }
        try {
            if (!this.pinVerified) await this._verifyVersionPin();
            if (this.versionMismatch) {
                return {
                    success: false, state: 'unavailable', offline: true,
                    error: 'bridge_version_mismatch',
                    detail: 'refusing keyring access against a skewed host',
                };
            }
            const token = await this._keyringAuthToken();
            const res = await fetch(this.apiUrl + '/rpc', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': 'Bearer ' + token,
                    'X-Nuxel-Bridge-Version': NUXEL_BRIDGE_VERSION,
                },
                body: JSON.stringify({
                    app_id: this.appId,
                    namespace: 'keyring',
                    verb: verb,
                    params: params || {},
                }),
            });
            let body = null;
            try { body = await res.json(); } catch (e) { body = null; }
            if (!res.ok) {
                const err = (body && body.error) || ('http_' + res.status);
                return {
                    success: false, state: res.status === 401 || res.status === 403 ? 'denied' : 'unavailable',
                    offline: res.status >= 500, error: err,
                    detail: (body && body.detail) || 'the bridge refused the keyring operation',
                };
            }
            const result = body && body.result !== undefined ? body.result : body;
            if (!result || typeof result !== 'object') {
                return { success: false, state: 'unavailable', offline: true,
                    error: 'invalid_bridge_response' };
            }
            if (result.success === false && !result.state) {
                if (result.error === 'provider_unavailable') result.state = 'unavailable';
                else if (result.error === 'collection_locked') result.state = 'collection_locked';
                else if (result.error === 'permission_denied') result.state = 'denied';
                else result.state = 'error';
            }
            return result;
        } catch (e) {
            return {
                success: false, offline: true, state: 'unavailable',
                error: 'bridge_unreachable',
                detail: 'Nuxel Bridge or the system keyring is unavailable; nothing was saved (' +
                    ((e && e.message) || 'unknown error') + ')',
            };
        }
    }

    _mockCall(namespace, verb, params) {
        const key = [namespace, verb].join('.');
        switch (key) {
            case 'permissions.respond':
            case 'permissions.pending':
            case 'permissions.consent-status':
                // Consent state lives ONLY on the phone.  Answering a prompt
                // from a mock could look like a grant the owner never made.
                return { success: false, offline: true, error: 'permission consent requires the phone bridge' };
            case 'storage.write':
                MOCK_STORE[params.key || params.path] = params.data;
                return { success: true, mock: true };
            case 'storage.read':
                return { success: true, data: MOCK_STORE[params.key || params.path] || null, mock: true };
            case 'caldav.list':
                return { success: true, events: (MOCK_STORE['caldav:events'] || []), mock: true };
            case 'caldav.put':
                MOCK_STORE['caldav:events'] = params.events || [];
                return { success: true, mock: true };
            case 'camera.list-captures':
                return { success: true, captures: (MOCK_STORE['camera:captures'] || []), mock: true };
            case 'camera.capture':
                MOCK_STORE['camera:captures'] = params.captures || MOCK_STORE['camera:captures'] || [];
                if (params && params.capture) MOCK_STORE['camera:captures'].unshift(params.capture);
                return { success: true, mock: true };
            case 'storage.list-dir':
                return { success: true, entries: (MOCK_STORE['storage:dir:' + (params.path || '/')] || []), mock: true };
            case 'mail.imap-list':
                return { success: true, messages: (MOCK_STORE['mail:messages'] || []), mock: true };
            case 'mail.smtp-send':
                return { success: true, mock: true };
            // Radio and privacy controls change real device state.  They must
            // never receive the development fallback that is useful for static
            // PWA demos: an unavailable provider is an error, not a successful
            // toggle or permission grant.
            case 'permissions.request':
            case 'network.wifi-enabled':
            case 'network.wifi-scan':
            case 'network.wifi-connect':
            case 'network.wifi-disconnect':
            case 'network.wifi-saved':
            case 'network.wifi-forget':
            case 'bluetooth.status':
            case 'bluetooth.set-powered':
            case 'bluetooth.power':
            case 'bluetooth.list-devices':
            case 'bluetooth.scan':
            case 'bluetooth.pair':
            case 'bluetooth.connect':
            case 'bluetooth.disconnect':
            case 'bluetooth.trust':
            case 'bluetooth.remove':
            case 'bluetooth.info':
            case 'audio.status':
            case 'audio.set-volume':
            case 'audio.set-muted':
            case 'audio.test-audio':
            case 'audio.play-sound':
            case 'audio.sinks':
            case 'sound.outputs':
            case 'sound.audio-status':
            case 'sound.set-routing':
            case 'sound.select-output':
            case 'sound.set-volume':
            case 'sound.set-muted':
            case 'sound.test-output':
            case 'display.status':
            case 'location.status':
            case 'location.request':
            case 'location.get-status':
            case 'location.set-enabled':
            case 'location.acquire':
            case 'location.stop':
            case 'location.gnss-probe':
            case 'location.gnss-power':
            case 'fingerprint.status':
            case 'fingerprint.get':
            case 'fingerprint.vault-status':
            case 'fingerprint.enroll':
            case 'fingerprint.authorize-enrollment':
            case 'fingerprint.delete':
            case 'fingerprint.cancel':
            case 'fingerprint.test':
            case 'fingerprint.verify':
            case 'biometrics.status':
            case 'biometrics.authorize-enrollment':
                return { success: false, offline: true,
                    state: 'unavailable',
                    error: 'Nuxel bridge fingerprint provider is unavailable; ' + key + ' was not performed' };
            // Transport readiness is a real capability claim. A demo fallback
            // here would make an unavailable console look connected.
            case 'system.tri-link':
                return { success: false, offline: true,
                    state: 'unavailable',
                    error: 'Nuxel bridge is unreachable; tri-link status was not read' };
            case 'system.remote-desktop':
                return { success: false, offline: true,
                    state: 'unavailable',
                    error: 'Nuxel bridge is unreachable; remote-desktop status/control was not performed' };
            default:
                // No secret operation may ever receive a development fallback.
                if (namespace === 'keyring') {
                    return { success: false, offline: true, state: 'unavailable',
                        error: 'keyring_provider_unavailable',
                        detail: 'the system keyring is unavailable; nothing was saved' };
                }
                return { success: true, mock: true, _key: key };
        }
    }

    /* ---- SSE subscription ---- */

    subscribe(capability, event, callback) {
        const subKey = capability + ':' + event;
        this.on(subKey, callback);

        // Attempt a real SSE connection; fall back to the local bus only.
        if (typeof EventSource === 'function') {
            if (!this._sseSources.has(subKey)) {
                let url = this.apiUrl + '/bridge/subscribe';
                url += '?capability=' + encodeURIComponent(capability) + '&event=' + encodeURIComponent(event);
                if (this.appId) url += '&app_id=' + encodeURIComponent(this.appId);
                try {
                    const es = new EventSource(url);
                    es.onmessage = (evt) => {
                        let data = evt.data;
                        try { data = JSON.parse(data); } catch (e) { /* keep string */ }
                        this._emit(subKey, data);
                        this._emit(event, data);
                    };
                    es.onerror = () => { /* SSE unavailable — local bus still works */ };
                    this._sseSources.set(subKey, es);
                } catch (e) { /* EventSource unsupported */ }
            }
        }
        return () => {
            this.off(subKey, callback);
            const es = this._sseSources.get(subKey);
            if (es) { es.close(); this._sseSources.delete(subKey); }
        };
    }

    /* ---- Capability + native wrappers ---- */

    async requestCapability(capability, reason) {
        return this.call('permissions', 'request', { capability, reason });
    }

    // Alias used by several PWA apps (e.g. calendar) for portal permission
    // requests. Returns { granted:boolean, ... } to match the portal contract.
    async requestPermission(capability, reason) {
        try {
            const res = await this.call('permissions', 'request', { capability, reason });
            if (res && res.success === false) return { granted: false, error: res.error };
            return { granted: true, ...((res && res.result) || {}) };
        } catch (e) {
            return { granted: false, error: e && e.message };
        }
    }

    async getLocation() {
        return this.call('location', 'request', {});
    }

    async sendSms(number, text) {
        return this.call('sms', 'send', { number, text });
    }

    async initiateCall(number) {
        return this.call('call', 'initiate', { number });
    }

    async getCameraNode() {
        return this.call('camera', 'request', {});
    }

    async sendNotification(title, body) {
        return this.call('notifications', 'send', { title, body });
    }

    async getDisplayStatus() {
        return this.call('display', 'status', {});
    }

    async setDisplayMode(mode) {
        return this.call('display', 'set-mode', { mode: String(mode || '') });
    }

    async getDisplayOutputs() {
        return this.call('display', 'outputs', {});
    }

    async notifyTestDisplay(displayName) {
        return this.call('display', 'notify-test', { display_name: displayName || 'Test display' });
    }

    async getCapabilities() {
        await this._init();
        const caps = [];
        this.capabilities.forEach((v, k) => v && caps.push(k));
        return caps;
    }

    isConnected() {
        return this.connected;
    }

    isMockMode() {
        return this.mockMode;
    }

    /* ---- Local event bus ---- */

    on(event, cb) {
        if (!this.listeners.has(event)) this.listeners.set(event, []);
        this.listeners.get(event).push(cb);
    }

    off(event, cb) {
        const list = this.listeners.get(event) || [];
        this.listeners.set(event, list.filter((x) => x !== cb));
    }

    _emit(event, data) {
        (this.listeners.get(event) || []).forEach((cb) => {
            try { cb(data); } catch (e) { console.error(e); }
        });
    }
}

// Shared singleton instance + UMD-style global exposure.
const g = typeof window !== 'undefined' ? window : globalThis;
const shared = (g.NuxelBridge instanceof NuxelBridgeClient)
    ? g.NuxelBridge
    : new NuxelBridgeClient();
g.NuxelBridge = shared;
// Lowercase convenience alias so existing app code that referenced
// `window.nuxelBridge` keeps working against the same shared singleton.
g.nuxelBridge = shared;
g.NuxelBridgeClient = NuxelBridgeClient;

if (typeof addEventListener === 'function') {
    addEventListener('load', () => shared && shared._init && shared._init());
}

export { shared as bridge };
export const NuxelBridge = shared;
export const bridgeVersion = NUXEL_BRIDGE_VERSION;
try {
    g.NUXEL_BRIDGE_VERSION = NUXEL_BRIDGE_VERSION;
    g.NuxelBridgeVersionError = NuxelBridgeVersionError;
} catch (e) { /* no global (node ESM) */ }
