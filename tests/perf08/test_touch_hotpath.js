#!/usr/bin/env node
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.join(__dirname, '../..');
const read = p => fs.readFileSync(path.join(root, p), 'utf8');
const dir = 'pwa/nuxel-home/';
const events = {}, windowEvents = {}, frames = new Map(), timers = new Map();
let next = 1, mutations = 0, order = [], nodes = [];
class Element {
    constructor() { this.connected = true; this.top = 40; this.left = 20; this.y = 100; this.x = 50; this._hidden = false; this.style = {}; Object.defineProperty(this.style, 'cssText', {set: v => { this.css = v; mutations++; order.push('write'); }}); }
    get hidden() { return this._hidden; }
    set hidden(v) { this._hidden = v; mutations++; order.push('write'); }
    get clientHeight() { order.push('read'); return 200; }
    get clientWidth() { order.push('read'); return 100; }
    get scrollHeight() { order.push('read'); return 400; }
    get scrollWidth() { order.push('read'); return 200; }
    get scrollTop() { order.push('read'); return this.y; }
    get scrollLeft() { order.push('read'); return this.x; }
    getBoundingClientRect() { order.push('read'); return {top: this.top, left: this.left, right: this.left + 100, bottom: this.top + 200}; }
}
const doc = { createElement: () => new Element(), body: {append: (...xs) => nodes.push(...xs), contains: e => e.connected}, addEventListener: (k,f) => {events[k] = f;} };
const sandbox = {Element, document: doc, window: {addEventListener: (k,f) => {windowEvents[k] = f;}}, innerHeight: 760, innerWidth: 360,
    requestAnimationFrame: f => {const id = next++; frames.set(id,f); return id;},
    setTimeout: (f,ms) => {assert.equal(ms,1400); const id=next++; timers.set(id,f); return id;},
    clearTimeout: id => timers.delete(id)};
vm.runInNewContext(read(dir+'js/scroll-indicators.js'), sandbox);
const flush = q => {const pending = [...q.values()]; q.clear(); pending.forEach(f=>f());};
const target = new Element();
const scroll = () => events.scroll({target});
windowEvents.resize(); assert.equal(frames.size,0);
scroll(); scroll(); scroll(); assert.equal(frames.size,1); assert.equal(timers.size,1);
flush(frames);
assert.equal(nodes.length,2);
assert.equal(nodes[0].hidden,false); assert.equal(nodes[1].hidden,false);
assert.match(nodes[0].css,/height:100px;top:90px;left:118px/);
assert.match(nodes[1].css,/width:50px;left:45px;top:238px/);
mutations=0; order=[]; scroll(); flush(frames);
assert.equal(mutations,0,'unchanged position must not mutate either indicator');
target.y=200; target.x=100; order=[]; scroll(); flush(frames);
assert.equal(order.filter(x=>x==='read').length,7);
assert.equal(order.filter(x=>x==='write').length,2);
assert.ok(order.lastIndexOf('read') < order.indexOf('write'),'all layout reads precede both writes');
assert.match(nodes[0].css,/top:140px/); assert.match(nodes[1].css,/left:70px/);
scroll(); flush(timers); flush(frames);
assert.ok(nodes.every(n=>n.hidden),'expired timer wins over a delayed frame');
windowEvents.resize(); assert.equal(frames.size,0);
scroll(); flush(frames); assert.ok(nodes.every(n=>!n.hidden));
target.connected=false; scroll(); flush(frames); assert.ok(nodes.every(n=>n.hidden));
const launcher = read(dir+'js/launcher.js');
const handlers = [];
const grid = {addEventListener: (type,fn) => handlers.push(['grid',type,fn])};
const context = {window:{}, document:{getElementById: () => grid, addEventListener:(type,fn,opts)=>handlers.push(['document',type,fn,opts])}};
vm.runInNewContext(launcher+'\nthis.LauncherForTest = Launcher;',context);
const obj = Object.create(context.LauncherForTest.prototype);
obj._bindPointerEvents();
const scrollHandlers = handlers.filter(x=>x[1]==='scroll');
assert.equal(scrollHandlers.length,1); assert.equal(scrollHandlers[0][0],'document');
assert.equal(scrollHandlers[0][3].capture,true); assert.equal(scrollHandlers[0][3].passive,true);
scrollHandlers[0][2]({target:{closest:()=>true}});
assert.equal(obj._scrollDirty,true); assert.ok(obj.suppressClickUntil>Date.now());
let rectReads=0, inserted=-1;
obj.dragData={id:'a'}; obj.pageAssignments={}; obj.currentPage=0;
obj._entries=()=>[{id:'b'}]; obj._ensureLayout=()=>({insertApp: (id,i)=>{assert.equal(id,'a'); inserted=i;}}); obj._renderAppGrid=()=>{};
const tile={dataset:{appId:'b'},getBoundingClientRect:()=>{rectReads++; return {top:10,height:20};}};
obj._insertAtTarget(tile,0,25,{top:10,height:20});
assert.equal(inserted,1); assert.equal(rectReads,0);
assert.match(launcher, /_insertAtTarget\(targetItem, e\.clientX, e\.clientY, rect\)/);
// PERF10 supersedes PERF08's cache namespace; retain the explicit epoch assertion.
const cacheVersion = JSON.parse(read(dir+'manifest.json')).nuxel.cache_version;
const osVersion = read('VERSION').trim().match(/^v?(\d+)\.(\d+)\.(\d+)/);
assert.ok(osVersion && cacheVersion.startsWith('v' + osVersion.slice(1).join('') + '-'));
assert.ok(read(dir+'sw.js').includes("const CACHE_VERSION = '" + cacheVersion + "'"));
console.log('PASS PERF08: frame coalescing, geometry, mutation deduplication, hide race, scroll capture, drag bounds and cache epoch');
