/* Regression: lock screen must show the PROVIDER's credential mode, and a
 * verified credential must unlock - not remain on a guessed PIN keypad.
 *
 * Reproduces the 2026-11-30 device report:
 *   "lockscreen is not doing pattern lock but pin lock AND my 3838 pin
 *    doesn't work even".
 * Live evidence captured from the phone:
 *   boot diag  -> `auth-status-fallback keep=pin` (status never answered)
 *   submit     -> `auth-result ... error=TypeError: Load failed`
 *   status     -> mode=pattern, pin_fallback_set=true, locked=true
 *   surface    -> effectiveMode='pin', pinFallbackSet=false  (drift)
 *
 * Run:  node --test tests/pwnage110000/test_lockscreen_mode_reconcile.js
 * Needs jsdom (dev dependency of this harness).
 */
'use strict';

const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

let JSDOM;
try {
  ({ JSDOM } = require('jsdom'));
} catch (e) {
  console.error('jsdom is required: npm install jsdom');
  throw e;
}

const ROOT = path.resolve(__dirname, '..', '..');
const read = (rel) => fs.readFileSync(path.join(ROOT, rel), 'utf8');

const IDS = [
  'lockscreen', 'lockscreen-handle', 'lockscreen-handle-wrap', 'lockscreen-hint',
  'lockscreen-time', 'lockscreen-date', 'lockscreen-battery',
  'lockscreen-touch-warning', 'lockscreen-touch-warning-detail',
  'lockscreen-auth', 'lockscreen-auth-title', 'lockscreen-auth-hint',
  'lockscreen-auth-error', 'lockscreen-auth-actions',
  'lockscreen-pattern', 'lockscreen-pattern-dots', 'lockscreen-pattern-trail',
  'lockscreen-pinpad', 'lockscreen-pin-display', 'lockscreen-pin-fallback',
  'lockscreen-pin-enter', 'lockscreen-pin-cancel', 'lockscreen-pin-del',
  'lockscreen-fingerprint', 'lockscreen-fingerprint-status',
  'lockscreen-fingerprint-ring', 'lockscreen-fingerprint-art',
];

function makeDom() {
  const html = '<!doctype html><html><body>' +
    IDS.map((id) => `<div id="${id}"></div>`).join('') +
    '<div id="lockscreen-pinpad"><button id="lockscreen-pin-enter"></button>' +
    '<button id="lockscreen-pin-cancel"></button><button id="lockscreen-pin-del"></button></div>' +
    '</body></html>';
  const dom = new JSDOM(html, { url: 'http://127.0.0.1:8000/pwa/nuxel-home/index.html',
                                pretendToBeVisual: true, runScripts: 'dangerously' });
  const w = dom.window;
  w.matchMedia = w.matchMedia || (() => ({ matches: false, addListener() {}, removeListener() {} }));
  // This harness never touches the network: fetch is replaced per test.
  w.fetch = () => Promise.reject(new TypeError('Load failed'));
  return dom;
}

/* A provider stub.  `statusMode` is the authority.  unlock() verifies the
 * device credentials (pattern 1-2-4-8, PIN fallback 3838) like
 * security_provider.SecurityProvider does after the fix. */
function makeProvider(state) {
  return {
    status: () => ({
      success: true, locked: state.locked, mode: state.mode,
      pin_fallback_set: true, pattern_set: true, secret_kind: state.mode,
      fingerprint: { provider_ready: false, enrolled: false },
      available_modes: ['swipe', 'pin', 'pattern'],
    }),
    unlock: (params) => {
      const s = String(params.secret || '');
      const okPin = (params.verify_as === 'pin' || state.mode === 'pattern') && s === '3838';
      const okPattern = s === '1-2-4-8';
      if (okPin || okPattern) {
        state.locked = false;
        return { success: true, unlocked: true, locked: false, via: 'x' };
      }
      return { success: false, error: 'invalid_credential', locked: true };
    },
  };
}

/* The real security client is installed by security-lock.js when it loads,
 * so the model is made available through the globals the page itself reads
 * (fetch for the transport, a provider hook for the verdict).  This keeps the
 * production scripts under test, not a copy of them. */
function installBridge(w, provider) {
  w.__nuxelTestProvider = provider;
  w.NuxelBridge = {
    appId: 'org.nuxel.Home', connected: true, mockMode: false,
    _appBoundToken: () => Promise.resolve('token'),
    _resolveToken: () => Promise.resolve('token'),
    _pageBoundToken: '',
    bridgeFetch: () => Promise.reject(new Error('no network')),
  };
  w.NuxelHost = { available: false };
  w.fetch = (url, opts) => {
    const isRpc = String(url).indexOf('/rpc') >= 0;
    if (!isRpc) return Promise.reject(new TypeError('Load failed'));
    if (provider.failFirstStatus > 0) {
      provider.failFirstStatus -= 1;
      return Promise.reject(new TypeError('Load failed'));
    }
    let body = {};
    try { body = JSON.parse((opts && opts.body) || '{}'); } catch (e) { body = {}; }
    let result;
    if (body.namespace === 'security' && body.verb === 'status') {
      result = provider.status();
    } else if (body.namespace === 'security' && body.verb === 'unlock') {
      result = provider.unlock(body.params || {});
    } else if (body.namespace === 'fingerprint' && body.verb === 'status') {
      result = { success: true, provider_ready: false };
    } else {
      result = { success: false, error: 'unsupported ' + body.namespace + '.' + body.verb };
    }
    return Promise.resolve({
      ok: true, status: 200,
      json: () => Promise.resolve({ result: result }),
    });
  };
}

function loadScripts(w) {
  // Evaluate in the page's global.  `window` is provided explicitly because
  // jsdom's eval scope does not expose it as a bare identifier, and the
  // scripts are classic (non-module) files that expect it.
  for (const f of ['pwa/nuxel-home/js/security-lock.js',
                   'pwa/nuxel-home/js/lockscreen-auth.js',
                   'pwa/nuxel-home/js/lockscreen.js']) {
    w.eval(read(f));
  }
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

test('a locked pattern device paints the pattern matrix, not the PIN keypad', async () => {
  const dom = makeDom();
  const w = dom.window;
  const state = { locked: true, mode: 'pattern' };
  installBridge(w, makeProvider(state));
  loadScripts(w);

  const ls = new w.NuxelLockscreen();
  ls.show('boot');
  await sleep(300); // let show()'s status read settle

  assert.strictEqual(ls.auth.effectiveMode, 'pattern',
    'effective mode must follow the provider (pattern), not the boot fallback (pin)');
  assert.strictEqual(ls.mode, 'pattern');
  assert.strictEqual(ls.auth.pinFallbackSet, true,
    'the stored PIN fallback must be advertised so the PIN button works');
  dom.window.close();
});

test('the mode reconciler repairs a surface stuck on pin (the live drift)', async () => {
  const dom = makeDom();
  const w = dom.window;
  const state = { locked: true, mode: 'pattern' };
  installBridge(w, makeProvider(state));
  loadScripts(w);

  const ls = new w.NuxelLockscreen();
  ls.show('boot');
  await sleep(50);

  // Simulate the failure the phone showed: the panel is open but the surface
  // was painted with the transient PIN fallback (boot `keep=pin`).
  ls.auth._showMode('pin', { open: true });
  ls.auth.pinFallbackSet = false;
  assert.strictEqual(ls.auth.effectiveMode, 'pin', 'precondition: drifted to pin');

  // The lockscreen opens its reconciler with the panel; one tick fixes it.
  await ls.auth.reconcileMode();

  assert.strictEqual(ls.auth.effectiveMode, 'pattern',
    'reconciler must restore the provider mode');
  assert.strictEqual(ls.auth.pinFallbackSet, true);
  dom.window.close();
});

test('correct PIN 3838 verifies through the keypad path even on a pattern device', async () => {
  const dom = makeDom();
  const w = dom.window;
  const state = { locked: true, mode: 'pattern' };
  let unlockedWith = null;
  installBridge(w, makeProvider(state));
  loadScripts(w);

  const ls = new w.NuxelLockscreen();
  ls.auth.onUnlock = (req) => { unlockedWith = req; return { ok: true }; };
  ls.show('boot');
  await sleep(200);

  ls.auth.showPinFallback();
  ls.auth.pin = '3838';
  ls.auth._submitPin();
  await sleep(200);

  assert.ok(unlockedWith, 'a correct fallback PIN must reach onUnlock');
  assert.strictEqual(unlockedWith.result.unlocked, true);
  dom.window.close();
});

test('correct pattern 1-2-4-8 verifies through the matrix path', async () => {
  const dom = makeDom();
  const w = dom.window;
  const state = { locked: true, mode: 'pattern' };
  let unlockedWith = null;
  installBridge(w, makeProvider(state));
  loadScripts(w);

  const ls = new w.NuxelLockscreen();
  ls.auth.onUnlock = (req) => { unlockedWith = req; return { ok: true }; };
  ls.show('boot');
  await sleep(200);

  ls.auth._submitPattern('1-2-4-8');
  await sleep(200);

  assert.ok(unlockedWith, 'the correct pattern must reach onUnlock');
  assert.strictEqual(unlockedWith.via, 'pattern');
  dom.window.close();
});

test('wrong PIN reports a rejection (never a fake success)', async () => {
  const dom = makeDom();
  const w = dom.window;
  const state = { locked: true, mode: 'pattern' };
  let unlockedWith = null;
  installBridge(w, makeProvider(state));
  loadScripts(w);

  const ls = new w.NuxelLockscreen();
  ls.auth.onUnlock = (req) => { unlockedWith = req; return { ok: true }; };
  ls.show('boot');
  await sleep(200);

  ls.auth.showPinFallback();
  ls.auth.pin = '1472';
  ls.auth._submitPin();
  await sleep(200);

  assert.strictEqual(unlockedWith, null, 'a wrong PIN must not unlock');
  assert.strictEqual(ls.auth.effectiveMode !== undefined, true);
  dom.window.close();
});

test('cold-boot status miss does not leave a pattern device on the PIN keypad', async () => {
  const dom = makeDom();
  const w = dom.window;
  // Exactly the live failure: the first boot status RPC does not answer, so
  // show() used its `keep=pin` fallback; the bridge then enables the panel.
  const state = { locked: true, mode: 'pattern', failFirstStatus: 1 };
  installBridge(w, makeProvider(state));
  loadScripts(w);

  const ls = new w.NuxelLockscreen();
  ls.show('boot');
  await sleep(50);
  ls.auth.openPanel(); // the owner swipes the lockhead up
  await sleep(120);

  // Give the surface its 3 s reconcile, or drive one tick directly.
  await ls.auth.reconcileMode();

  assert.strictEqual(ls.auth.effectiveMode, 'pattern',
    'after the bridge answers, the keypad must yield to the pattern matrix');
  dom.window.close();
});

test('show() resolves the authoritative status (not undefined -> "mode=-")', async () => {
  const dom = makeDom();
  const w = dom.window;
  const state = { locked: true, mode: 'pattern' };
  installBridge(w, makeProvider(state));
  loadScripts(w);

  const auth = new w.NuxelLockscreenAuth({});
  const st = await auth.show();
  assert.ok(st && typeof st === 'object', 'show() must resolve a status object');
  assert.strictEqual(st.mode, 'pattern');
  assert.strictEqual(st.success, true);
  dom.window.close();
});

test('a boot with NO revealed credential surface is repaired by the reconciler', async () => {
  const dom = makeDom();
  const w = dom.window;
  const state = { locked: true, mode: 'pattern' };
  installBridge(w, makeProvider(state));
  loadScripts(w);

  const ls = new w.NuxelLockscreen();
  ls.show('boot');
  await sleep(200);
  // Reproduce the live dead-surface state: the lock is up, the provider says
  // pattern, but nothing valid is revealed and a tap would not open the pad.
  assert.strictEqual(ls.auth.effectiveMode, 'pattern', 'precondition: pattern painted');
  ls.auth.effectiveMode = '';

  // Tap-to-open must still reach the keypad/pattern (not silently do nothing).
  const opened = ls.auth.openPanel();
  assert.strictEqual(opened, true, 'openPanel must open the provider surface');
  assert.strictEqual(ls.auth.effectiveMode, 'pattern');

  // And if the mode is lost again, the reconciler re-arms the real surface.
  ls.auth.effectiveMode = '';
  await ls.auth.reconcileMode();
  assert.strictEqual(ls.auth.effectiveMode, 'pattern',
    'reconciler must re-arm the provider mode when no surface is revealed');
  dom.window.close();
});
