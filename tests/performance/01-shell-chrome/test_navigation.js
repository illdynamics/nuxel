#!/usr/bin/env node
'use strict';
// Run from any cwd: node tests/performance/01-shell-chrome/test_navigation.js
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const root = path.resolve(__dirname, '../../..');
const read = p => fs.readFileSync(path.join(root, p), 'utf8');
const nav = read('pwa/nuxel-home/js/navigation.js');
const html = read('pwa/nuxel-home/index.html');
const worker = read('pwa/nuxel-home/sw.js');
const inline = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)]
  .find(m => m[1].includes('browser-system-navigation'))[1];
for (const native of [true, false]) {
  const window = { webkit: native ? { messageHandlers: { nuxelHost: {} } } : undefined };
  let clones = 0, inserts = 0, removals = 0;
  const classes = [];
  const template = {
    content: { cloneNode(deep) { assert.equal(deep, true); clones++; return {}; } },
    parentNode: { insertBefore(node, before) { assert.equal(before, template); inserts++; } },
    remove() { removals++; }
  };
  const doc = {
    getElementById(id) { assert.equal(id, 'browser-system-navigation'); return template; },
    documentElement: { classList: { add(c) { classes.push(c); } } }
  };
  new Function('document', 'window', inline)(doc, window);
  assert.equal(clones, native ? 0 : 1);
  assert.equal(inserts, native ? 0 : 1);
  assert.equal(removals, 1);
  assert.equal(classes.includes('native-nav-present'), native);

  let removed = 0, binds = 0;
  const listeners = {};
  const legacy = { remove() { removed++; }, querySelectorAll() {
    return [{ dataset: { nav: 'home' }, querySelector() { return null; },
      addEventListener() { binds++; } }];
  } };
  const navDoc = {
    getElementById(id) { assert.equal(id, 'system-navigation'); return legacy; },
    documentElement: { classList: { add(c) { classes.push(c); } } },
    addEventListener(event, callback) { listeners[event] = callback; }
  };
  window.NuxelHost = { available: native, statusRead() { throw Error('unexpected status poll'); } };
  new Function('window', 'document', 'setInterval', nav)(window, navDoc,
    () => { throw Error('unexpected ownership interval'); });
  listeners.DOMContentLoaded();
  assert.equal(removed, native ? 1 : 0);
  assert.equal(binds > 0, !native);
  assert.equal(window.nuxelNavigation.nativeDock, native);
  assert.equal(window.nuxelNavigation.el, native ? null : legacy);
}
new Function(worker); // parse only; no service worker execution
console.log('PASS isolated handset/browser navigation ownership tests');
