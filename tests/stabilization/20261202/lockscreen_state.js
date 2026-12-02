// DOM tests; no hardware or physical acceptance is claimed.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {JSDOM} = require('jsdom');
const root = path.resolve(__dirname, '../../..');
const html = fs.readFileSync(path.join(root, 'pwa/nuxel-home/index.html'), 'utf8')
  .replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi, '');
const dom = new JSDOM(html, {url: 'http://localhost', runScripts: 'outside-only', pretendToBeVisual: true});
const w = dom.window;
const tick = () => new Promise(resolve => setImmediate(resolve));
const source = name => fs.readFileSync(path.join(root, 'pwa/nuxel-home/js', name), 'utf8');
(async () => {
  let status = {success: false};
  w.NuxelSecurityLock = {call: async () => status};
  w.eval(source('lockscreen-auth.js'));
  const auth = new w.NuxelLockscreenAuth({});
  await auth.show(); auth.openPanel();
  assert.equal(auth.effectiveMode, 'loading');
  assert(auth.pinpad.hidden && auth.patternEl.hidden);
  assert.equal(auth.swipeDirect, false);
  status = {success: true, mode: 'pattern', locked: true, pin_fallback_set: true};
  await new Promise(resolve => setTimeout(resolve, 600));
  assert.equal(auth.effectiveMode, 'pattern');
  assert.equal(auth.panelOpen, true, 'pending panel request survives readiness');
  assert(!auth.patternEl.hidden && auth.pinpad.hidden);
  for (let i = 0; i < 10; i++) {
    await auth.show(); auth.openPanel();
    assert(!auth.patternEl.hidden && auth.pinpad.hidden);
    auth.showPinFallback(); assert(!auth.pinpad.hidden);
    auth.cancelToLockhead(); auth.openPanel(); assert(!auth.patternEl.hidden);
    auth.hide();
  }
  status = {success: true, mode: 'pin', locked: true};
  await auth.show(); auth.openPanel(); assert(!auth.pinpad.hidden);
  auth.hide();

  const lock = w.document.getElementById('lockscreen');
  lock.hidden = false; lock.style.display = 'block';
  lock.classList.remove('lockscreen-panel-open');
  w.localStorage.setItem('nuxel.lockscreen.viz', '0');
  let resolveStatus;
  w.bridge = {call: () => new Promise(resolve => { resolveStatus = resolve; })};
  w.eval(source('lockscreen-controls.js'));
  const media = w.document.getElementById('lockscreen-controls');
  const playing = {success: true, playback: 'Playing', metadata: {title: 'test'}};
  resolveStatus(playing); await tick(); assert(!media.hidden);
  lock.classList.add('lockscreen-panel-open'); await tick(); assert(media.hidden);
  lock.classList.remove('lockscreen-panel-open'); await tick();
  // An outstanding response must not repaint media over authentication.
  lock.classList.add('lockscreen-panel-open'); await tick();
  resolveStatus(playing); await tick(); assert(media.hidden);
  lock.classList.remove('lockscreen-panel-open'); await tick();
  resolveStatus(playing); await tick(); assert(!media.hidden);
  w.document.dispatchEvent(new w.Event('nuxel:screen-off')); assert(media.hidden);
  w.document.dispatchEvent(new w.Event('nuxel:display-on')); await tick();
  resolveStatus(playing); await tick(); assert(!media.hidden);
  lock.hidden = true; await tick(); assert(media.hidden);
  console.log('PASS: delayed provider, ten simulated method/fallback cycles, PIN primary, media visibility and response races');
})().catch(err => {console.error(err); process.exitCode = 1;}).finally(() => w.close());
