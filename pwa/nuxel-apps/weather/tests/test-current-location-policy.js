// Weather may consume an authorized fix; it may never turn master Location on
// or transmit a cached provider coordinate after that master is switched off.
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const source = fs.readFileSync(path.join(__dirname, '../js/weather.js'), 'utf8');

function makeHarness({ status, acquisition, cache, settings } = {}) {
  const calls = [];
  const elements = new Map();
  const documentListeners = {};
  let fetches = 0;
  let clock = 0;
  const store = new Map();
  if (cache) store.set('nuxel-weather-cache', JSON.stringify(cache));
  if (settings) store.set('nuxel-weather-settings', JSON.stringify(settings));

  function element(id) {
    if (!elements.has(id)) elements.set(id, {
      id, value: '', checked: false, disabled: false, textContent: '',
      innerHTML: '', className: '', dataset: {}, listeners: {},
      classList: { add() {}, remove() {} },
      addEventListener(name, callback) { this.listeners[name] = callback; },
      appendChild() {}, querySelectorAll() { return []; },
    });
    return elements.get(id);
  }
  class TestDate extends Date {
    static now() { clock += 30000; return clock; }
  }
  const bridge = {
    whenReady: async () => true,
    call: async (namespace, verb, params) => {
      calls.push([namespace, verb, params]);
      if (namespace === 'permissions' && verb === 'check') return { granted: true };
      if (namespace === 'location' && verb === 'get-status') return status;
      if (namespace === 'location' && verb === 'acquire') return acquisition;
      if (namespace === 'location' && verb === 'stop') return { success: true };
      throw new Error('unexpected bridge call: ' + namespace + '.' + verb);
    },
  };
  const sandbox = {
    console, Date: TestDate, Promise,
    setTimeout(callback) { Promise.resolve().then(callback); return 1; },
    clearTimeout() {},
    localStorage: {
      getItem(key) { return store.get(key) || null; },
      setItem(key, value) { store.set(key, value); },
    },
    document: {
      readyState: 'loading', getElementById: element,
      addEventListener(name, callback) { documentListeners[name] = callback; },
      createElement: () => element('created'),
    },
    fetch: async () => { fetches++; throw new Error('forecast network forbidden in this test'); },
  };
  sandbox.window = sandbox;
  sandbox.parent = sandbox;
  sandbox.NuxelBridge = bridge;
  vm.createContext(sandbox);
  vm.runInContext(source, sandbox);
  return { calls, elements, onReady: () => documentListeners.DOMContentLoaded(),
    fetches: () => fetches };
}

(async () => {
  const launch = makeHarness({ status: { success: true, enabled: true, state: 'fixed' } });
  launch.onReady();
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(launch.elements.get('auto-loc').checked, false);
  assert(!launch.calls.some(([ns]) => ns === 'location'));

  const off = makeHarness({ status: { success: true, enabled: false, state: 'disabled' } });
  await off.elements.get('use-location').listeners.click();
  assert(!off.calls.some(([ns, verb]) => ns === 'location' && verb === 'set-enabled'));
  assert(!off.calls.some(([ns, verb]) => ns === 'location' && verb === 'acquire'));
  assert(off.elements.get('io-report').textContent.includes('Location is switched off'));
  assert.equal(off.fetches(), 0);

  const stale = makeHarness({
    status: { success: true, enabled: true, state: 'searching' },
    acquisition: { success: true, state: 'stale', fix_valid: false, stale: true,
      latitude: 52.3, longitude: 4.9, fix_timestamp: 1 },
  });
  await stale.elements.get('use-location').listeners.click();
  assert.equal(stale.calls.filter(([ns, verb]) => ns === 'location' && verb === 'acquire').length, 1);
  assert.equal(stale.calls.filter(([ns, verb]) => ns === 'location' && verb === 'stop').length, 1);
  assert.equal(stale.fetches(), 0);

  const cached = {
    place: 'Current location', latitude: 52.3, longitude: 4.9,
    source: 'provider', current: { at: 1, temp_c: 20, humidity: 50,
      wind: 2, code: 0 }, forecast: [],
  };
  const refresh = makeHarness({
    status: { success: true, enabled: false, state: 'disabled' },
    cache: cached, settings: { autoLoc: false, unit: 'C' },
  });
  await refresh.elements.get('refresh').listeners.click();
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(refresh.fetches(), 0);
  assert(!refresh.calls.some(([ns, verb]) => ns === 'location' && verb === 'set-enabled'));
  console.log('PASS Weather master OFF, stale-fix rejection, lease release and cached-coordinate refresh');
})().catch(error => { console.error(error); process.exitCode = 1; });
