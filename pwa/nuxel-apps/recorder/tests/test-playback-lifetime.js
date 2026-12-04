// Run from any directory: node pwa/nuxel-apps/recorder/tests/test-playback-lifetime.js
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync(require('node:path').join(__dirname, '../js/recorder.js'), 'utf8');
const start = source.indexOf('  function stopPlayback()');
const end = source.indexOf('  function renderList()', start);
assert(start >= 0 && end > start);
class Target {
  constructor() { this.handlers = new Map(); }
  addEventListener(name, fn) { if (!this.handlers.has(name)) this.handlers.set(name, new Set()); this.handlers.get(name).add(fn); }
  removeEventListener(name, fn) { this.handlers.get(name)?.delete(fn); }
  emit(name, event = {}) { for (const fn of [...(this.handlers.get(name) || [])]) fn(event); }
  count(name) { return this.handlers.get(name)?.size || 0; }
}
const audios = [], live = new Set(), frames = new Map(), requests = [], toasts = [];
let next = 0;
class Audio extends Target {
  constructor() { super(); this.paused = true; this.duration = 10; this.currentTime = 0; audios.push(this); }
  play() { this.paused = false; this.emit('play'); return Promise.resolve(); }
  pause() { this.paused = true; this.emit('pause'); }
  removeAttribute() { this.src = ''; }
  load() {}
}
const window = new Target();
const context = vm.createContext({
  playing: null, Audio, window, Blob, Uint8Array, atob, AbortController,
  localStorage: { getItem: key => key.endsWith(':local') ? 'AAAA' : null },
  REC_KEY: 'rec', drawWave() {}, wavDuration: () => 10, fmtClock: String,
  mediaUrl: rec => '/'+rec.id, recordingFormat: () => 'wav', toast: text => toasts.push(text),
  URL: { createObjectURL() { const id = 'blob:' + (++next); live.add(id); return id; },
         revokeObjectURL(id) { assert(live.delete(id), 'URL must be released exactly once'); } },
  requestAnimationFrame(fn) { const id = ++next; frames.set(id, fn); return id; },
  cancelAnimationFrame(id) { frames.delete(id); },
  fetch(url, opts) { return new Promise((resolve, reject) => requests.push({ resolve, reject, opts })); }
});
vm.runInContext(source.slice(start, end), context);
function card(id) {
  const wave = new Target(); wave.getBoundingClientRect = () => ({left: 0, width: 100});
  return { rec: {id}, wave, button: {classList: {add(){}, remove(){}}}, progress: {} };
}
function play(c) { context.playRecording(c.rec, null, c.wave, c.button, c.progress); }
function stop() { context.stopPlayback(); }
const flush = () => new Promise(resolve => setImmediate(resolve));
(async () => {
  const a = card('local'), b = card('disk');
  for (let i=0; i<100; i++) {
    play(a); assert.equal(live.size, 1); assert.equal(a.wave.count('click'), 1);
    a.wave.emit('click', {clientX: 50}); assert.equal(audios.at(-1).currentTime, 5);
    stop(); assert.equal(live.size, 0); assert.equal(a.wave.count('click'), 0);
    assert.equal(audios.at(-1).count('error'), 0); assert.equal(frames.size, 0);
  }
  assert(!('__sessionUrl' in a.rec));
  play(b); const first = audios.at(-1); first.error = {code: 2}; first.emit('error');
  play(a); assert(requests[0].opts.signal.aborted);
  requests[0].resolve({ok: true, blob: async () => new Blob(['wav'], {type:'audio/wav'})});
  await flush(); assert.equal(live.size, 1); assert.equal(context.playing.rec, a.rec);
  stop(); play(b); const second = audios.at(-1); second.error = {code: 2}; second.emit('error');
  requests[1].resolve({ok: true, blob: async () => new Blob(['wav'], {type:'audio/wav'})});
  await flush(); assert.equal(live.size, 1); assert(!('__retriedBlob' in b.rec));
  second.paused = true; second.ended = true; second.emit('ended');
  assert.equal(frames.size, 0);
  window.emit('pagehide'); assert.equal(live.size, 0); assert.equal(b.wave.count('click'), 0);
  play(b); audios.at(-1).error = {code: 2}; audios.at(-1).emit('error');
  play(a); requests[2].reject(new Error('late failure')); await flush();
  assert.equal(context.playing.rec, a.rec); assert.equal(toasts.length, 0);
  stop(); assert.equal(live.size, 0); assert.equal(frames.size, 0);
  console.log('PASS Recorder session URL, listener, seek, RAF, recovery and pagehide lifetime');
})().catch(err => { console.error(err); process.exitCode = 1; });
