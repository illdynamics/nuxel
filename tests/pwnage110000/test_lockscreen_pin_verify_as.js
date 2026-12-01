/* Regression: the lockscreen keypad must verify PIN entries AS A PIN on the
 * FIRST attempt, not only in a transport-failure retry.
 *
 * Reproduced live on 10.11.12.99 (2026-11-30): the device is stored as
 * mode=pattern with a separate PIN fallback 3838.  Tapping 3838 on the keypad
 * sent `security/unlock {secret:"3838"}` with NO `verify_as`, so the provider
 * verified the digits as a *pattern* (none matches) and answered
 * invalid_credential -> "Auth failure"/"Try again", even though the stored PIN
 * was correct.  Only the directUnlock() retry added `verify_as:"pin"`, and that
 * path only runs on a transport failure.
 *
 * The JS surface never decides success on its own; this pins the RPC shape that
 * reaches the root provider.
 *
 * Run:  node --test tests/pwnage110000/test_lockscreen_pin_verify_as.js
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

function makeDom() {
  const ids = [
    'lockscreen-auth', 'lockscreen-auth-title', 'lockscreen-auth-hint',
    'lockscreen-auth-error', 'lockscreen-pattern', 'lockscreen-pattern-dots',
    'lockscreen-pattern-trail', 'lockscreen-pinpad', 'lockscreen-pin-display',
    'lockscreen-pin-fallback', 'lockscreen-fingerprint',
    'lockscreen-fingerprint-status', 'lockscreen-fingerprint-ring',
    'lockscreen-fingerprint-art',
  ];
  const html = '<!doctype html><html><body>' +
    ids.map((id) => `<div id="${id}"></div>`).join('') +
    '<div id="lockscreen-pinpad"><button id="lockscreen-pin-enter"></button>' +
    '<button id="lockscreen-pin-cancel"></button><button id="lockscreen-pin-del"></button></div>' +
    '</body></html>';
  const dom = new JSDOM(html, {
    url: 'http://127.0.0.1:8000/pwa/nuxel-home/index.html',
    pretendToBeVisual: true, runScripts: 'dangerously',
  });
  const w = dom.window;
  w.matchMedia = w.matchMedia || (() => ({ matches: false, addListener() {}, removeListener() {} }));
  return dom;
}

test('keypad PIN is sent with verify_as=pin on the first unlock attempt', async () => {
  const dom = makeDom();
  const w = dom.window;
  const calls = [];
  w.NuxelBridge = {
    appId: 'org.nuxel.Home', connected: true, mockMode: false,
    _appBoundToken: () => Promise.resolve('token'),
    _resolveToken: () => Promise.resolve('token'),
    _pageBoundToken: 'token', bridgeFetch: () => Promise.reject(new Error('no network')),
  };
  w.NuxelHost = { available: false };
  // No network miss: the FIRST unlock must still carry verify_as.
  w.fetch = (url, opts) => {
    let body = {};
    try { body = JSON.parse((opts && opts.body) || '{}'); } catch (e) { body = {}; }
    if (body.namespace === 'security' && body.verb === 'status') {
      return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({ result: {
        success: true, locked: true, mode: 'pattern', pin_fallback_set: true,
        pattern_set: true, fingerprint: { provider_ready: false, enrolled: false },
      } }) });
    }
    if (body.namespace === 'security' && body.verb === 'unlock') {
      calls.push(body.params || {});
      const p = body.params || {};
      // The provider ONLY accepts the digits when told it is a PIN entry.
      const ok = p.verify_as === 'pin' && p.secret === '3838';
      return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({ result: ok
        ? { success: true, unlocked: true, locked: false, via: 'pin-fallback' }
        : { success: false, error: 'invalid_credential', locked: true } }) });
    }
    return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({ result: { success: true } }) });
  };

  w.eval(read('pwa/nuxel-home/js/security-lock.js'));
  w.eval(read('pwa/nuxel-home/js/lockscreen-auth.js'));

  const Auth = w.NuxelLockscreenAuth;
  let unlocked = false;
  const auth = new Auth({ onUnlock: () => { unlocked = true; return Promise.resolve({ ok: true }); } });
  await auth.show();
  auth.showPinFallback();
  auth.pin = '3838';
  auth._paintPin();
  auth._submitPin();
  // Wait for the async submit chain to settle.
  for (let i = 0; i < 60 && !unlocked; i++) await new Promise((r) => setTimeout(r, 25));

  assert.ok(calls.length >= 1, 'unlock RPC was sent');
  assert.strictEqual(calls[0].secret, '3838');
  assert.strictEqual(calls[0].verify_as, 'pin', 'first unlock attempt must verify_as=pin');
  assert.strictEqual(unlocked, true, 'correct PIN unlocks');
});

test('a drawn pattern is never sent as a PIN', async () => {
  const dom = makeDom();
  const w = dom.window;
  const calls = [];
  w.NuxelBridge = { appId: 'org.nuxel.Home', connected: true,
    _appBoundToken: () => Promise.resolve('t'), _resolveToken: () => Promise.resolve('t'),
    _pageBoundToken: 't', bridgeFetch: () => Promise.reject(new Error('x')) };
  w.NuxelHost = { available: false };
  w.fetch = (url, opts) => {
    let body = {};
    try { body = JSON.parse((opts && opts.body) || '{}'); } catch (e) { body = {}; }
    if (body.verb === 'status') {
      return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({ result: {
        success: true, locked: true, mode: 'pattern', pin_fallback_set: true, pattern_set: true,
        fingerprint: { provider_ready: false, enrolled: false } } }) });
    }
    if (body.verb === 'unlock') calls.push(body.params || {});
    return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({ result: { success: false, error: 'invalid_credential' } }) });
  };
  w.eval(read('pwa/nuxel-home/js/security-lock.js'));
  w.eval(read('pwa/nuxel-home/js/lockscreen-auth.js'));
  const auth = new w.NuxelLockscreenAuth({});
  await auth.show();
  auth._submitPattern('0-1-2-5');
  for (let i = 0; i < 40 && !calls.length; i++) await new Promise((r) => setTimeout(r, 25));
  assert.ok(calls.length >= 1);
  assert.strictEqual(calls[0].secret, '0-1-2-5');
  assert.strictEqual(calls[0].verify_as, undefined, 'pattern must not carry verify_as');
});
