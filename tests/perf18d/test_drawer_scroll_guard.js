'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const source = fs.readFileSync(path.join(__dirname, '../../pwa/nuxel-home/js/launcher.js'), 'utf8');
const listeners = new Map(), timers = new Map();
let serial = 0, now = 1000;
const grid = {scrollTop: 0};
const context = {window: {}, Date: {now: () => now}, document: {
    getElementById: () => grid,
    addEventListener(type, fn, options) { listeners.set(fn, {type, options}); },
    removeEventListener(type, fn) { assert.equal(listeners.get(fn).type, type); listeners.delete(fn); }
}, setTimeout(fn) { timers.set(++serial, fn); return serial; }, clearTimeout(id) { timers.delete(id); }};
vm.runInNewContext(source + '\nthis.TestLauncher = Launcher;', context);
const obj = Object.create(context.TestLauncher.prototype);
obj.drawerOpen = true; obj.drawerList = {scrollTop: 0};
obj._bindPointerEvents();
const active = () => Array.from(listeners.entries()).filter(([, e]) => e.type === 'touchmove' && e.options.passive === false);
assert.equal(active().length, 0);
obj._armDrawerOpenGuard();
assert.equal(active().length, 1);
let prevented = 0;
active()[0][0]({cancelable: true, preventDefault() { prevented++; }});
assert.equal(prevented, 1);
const fresh = Array.from(listeners.entries()).find(([,e]) => e.type === 'touchstart')[0];
fresh({target: {closest: () => true}, touches: [{clientX: 1, clientY: 2}]});
assert.equal(active().length, 0);
assert.equal(timers.size, 0);
obj._armDrawerOpenGuard();
now += 251;
active()[0][0]({cancelable: true, preventDefault() { prevented++; }});
assert.equal(prevented, 1);
assert.equal(active().length, 0);
obj._armDrawerOpenGuard();
const expire = Array.from(timers.values())[0];
expire();
assert.equal(active().length, 0);
console.log('PASS: opening guard is bounded; fresh scrolling is passive');
