// P36500 Quick Settings tile-isolation + status-bar signal regressions.
//
// Owner defects pinned here:
//   * the microphone tile flickered and fingerprint/NFC/camera went grey while
//     unrelated tiles were being used;
//   * the bottom-row (privacy) tiles turned grey when other controls were
//     pressed;
//   * the cellular icon disappeared and Wi-Fi always looked like full bars.
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const ROOT = path.join(__dirname, '../../..');
const QS_SRC = fs.readFileSync(path.join(ROOT, 'pwa/nuxel-home/js/qs.js'), 'utf8');
const SB_SRC = fs.readFileSync(path.join(ROOT, 'pwa/nuxel-home/js/status-bar.js'), 'utf8');

let failures = 0;
function check(name, cond, extra) {
  console.log((cond ? 'PASS ' : 'FAIL ') + name + (cond ? '' : '  ' + (extra === undefined ? '' : extra)));
  if (!cond) failures++;
}

function tile(id) {
  const label = { textContent: '', innerHTML: '' };
  return {
    id, dataset: {}, title: '', hidden: false,
    classList: { add() {}, remove() {}, toggle() {} },
    querySelector(sel) { return sel === '.qs-label' ? label : null; },
    setAttribute() {}, addEventListener() {}, removeEventListener() {},
    getBoundingClientRect() { return { width: 100, height: 40, left: 0, top: 0 }; },
    appendChild() {}, style: { setProperty() {} },
    label,
  };
}

function loadQs(phoneStatus, bridgeCalls) {
  const classSrc = QS_SRC.slice(QS_SRC.indexOf('const PRIVACY_TILE_IDS'), QS_SRC.lastIndexOf('document.addEventListener'));
  const elements = {};
  for (const id of ['wifi', 'bluetooth', 'mobile', 'nfc', 'fingerprint', 'camera', 'microphone',
                    'flashlight', 'dnd', 'location', 'rotate', 'hotspot']) {
    elements['qs-' + id] = tile('qs-' + id);
  }
  const sandbox = {
    console: { log() {}, warn() {}, error() {} },
    document: {
      getElementById(id) { return elements[id] || null; },
      querySelector(id) { return elements[id.replace(/^#/, '')] || null; },
      querySelectorAll() { return []; },
      addEventListener() {}, dispatchEvent() {},
      body: { appendChild() {}, classList: { add() {}, remove() {} } },
      createElement() { return { style: {}, appendChild() {}, addEventListener() {}, classList: { add() {}, remove() {} } }; },
    },
    CustomEvent: function (t, o) { this.type = t; Object.assign(this, o || {}); },
    MutationObserver: function () { this.observe = () => {}; },
    setTimeout, clearTimeout, setInterval, clearInterval,
    requestAnimationFrame: (fn) => setTimeout(fn, 0),
    performance: { now: () => Date.now() },
    navigator: {},
    bridge: {
      getPhoneStatus: async () => phoneStatus,
      call: async (ns, verb, params) => {
        bridgeCalls.push({ ns, verb, params });
        if (ns === 'privacy' && verb === 'microphone-status') {
          return { success: true, supported: true, enabled: true, muted: false, capture_active: true,
                   source_count: 1, state: 'ENABLED', schema: 'nuxel.microphone-privacy/2' };
        }
        if (ns === 'privacy' && verb === 'microphone-enable') {
          return { success: true, supported: true, enabled: !!params.enabled, muted: !params.enabled,
                   source_count: 1, state: params.enabled ? 'ENABLED' : 'MUTED' };
        }
        if (ns === 'privacy') return { success: true, supported: true, blocked: false };
        if (ns === 'fingerprint') return { success: true, ready: true, supported: true };
        if (ns === 'security') return { success: true, fingerprint_unlock: { enabled: true } };
        if (ns === 'nfc') return { success: true, supported: true, enabled: true, state: 'ON' };
        if (ns === 'network') return { success: true, supported: false };
        return { success: false, offline: true, ts: Date.now() + Math.random() };
      },
      requestCapability: async () => true,
    },
    NuxelSettings: null,
  };
  sandbox.window = sandbox;
  vm.createContext(sandbox);
  vm.runInContext('const window = this;' + classSrc + '\nthis.QS = QuickSettings;', sandbox);
  return { QS: sandbox.QS, elements, sandbox };
}

async function main() {
  const calls = [];
  const { QS, elements } = loadQs({
    modem: { connected: true, signal_quality: 66, operator: 'TNL', radio: 'LTE' },
    network: { wifi_enabled: true, wifi_connected: true, wifi_state: 'internet', wifi_signal: 52,
               mobile_data_enabled: false },
  }, calls);
  const qs = new QS();
  qs.isOpen = true; qs.expanded = true;

  elements['qs-microphone'].dataset.enabled = 'unknown';
  await qs._syncState();
  qs._updateUI();
  check('base refresh keeps mic tile unknown until privacy read', elements['qs-microphone'].dataset.enabled === 'unknown',
        elements['qs-microphone'].dataset.enabled);
  await qs._syncPrivacy();
  check('mic tile shows PREFERENCE enabled (idle/capture independent)',
        elements['qs-microphone'].dataset.enabled === 'true', elements['qs-microphone'].dataset.enabled);
  check('fingerprint tile not repainted by base loop',
        elements['qs-fingerprint'].dataset.enabled === 'true', elements['qs-fingerprint'].dataset.enabled);

  // A base-state refresh while the privacy row is shown must not turn any
  // privacy tile grey/unknown: that was the "four bottom tiles grey" defect.
  await qs._syncState();
  qs._updateUI();
  for (const id of ['microphone', 'fingerprint', 'camera', 'nfc']) {
    check('unrelated refresh does not grey ' + id, elements['qs-' + id].dataset.enabled !== 'unknown',
          elements['qs-' + id].dataset.enabled);
  }

  // Mobile tile = owner preference (data OFF), never modem registration.
  check('mobile tile follows ordinary-data preference (off)',
        elements['qs-mobile'].dataset.enabled === 'false', elements['qs-mobile'].dataset.enabled);

  // Status bar: cellular icon visible while registered with data OFF, and the
  // Wi-Fi arcs use the measured strength rather than a fixed full icon.
  const phoneStatus = {
    modem: { connected: true, signal_quality: 66, operator: 'TNL', radio: 'LTE' },
    network: { wifi_enabled: true, wifi_connected: true, wifi_state: 'internet', wifi_signal: 52,
               mobile_data_enabled: false, telephony: { registration: 'registered', ims_state: 'registered' } },
    battery: { level: 100, charging: false },
  };
  const sb = loadStatusBar(phoneStatus);
  sb._onStatusUpdate(phoneStatus);
  check('cellular state registered', sb.state.cellularState === 'registered', sb.state.cellularState);
  check('cellular bars from measured quality (not full by default)', sb.state.signalLevel === 3, sb.state.signalLevel);
  check('cellular indicator visible with mobile data off', sb._visible['status-signal'] === true);
  check('wifi signal captured from measurement', sb.state.wifiSignal === 52, sb.state.wifiSignal);
  const wifiHtml = sb.elements.wifi.innerHTML;
  check('wifi icon draws measured arcs (2 of 4)',
        /wifi-arc l2 on/.test(wifiHtml) && !/wifi-arc l3 on/.test(wifiHtml) && !/wifi-arc l4 on/.test(wifiHtml),
        wifiHtml);
  const noSignal = Object.assign({}, phoneStatus, { modem: { connected: true, signal_quality: 0 } });
  sb._onStatusUpdate(noSignal);
  check('unknown signal is never full bars', sb.state.signalLevel === null, sb.state.signalLevel);

  // Status-bar JavaScript syntax gate for the deployed file.
  new Function(SB_SRC);
  // Sink eviction is limited to telephony audio clients from the call lease.
  const audioc = fs.readFileSync(path.join(ROOT, 'tools/s10plus/s5000ap-05/src/audio_call.c'), 'utf8');
  check('call teardown never drains (blocking) the event loop',
        !/pa_simple_drain\s*\([^\)]*\);/.test(audioc.split('void audio_call_close')[1].split('#ifdef NUXEL_HAVE_ALSA')[0]));

  console.log(failures ? ('\n' + failures + ' failing check(s)') : '\nall p36500 QS/status checks passed');
  process.exit(failures ? 1 : 0);
}

function loadStatusBar(phoneStatus) {
  // Minimal harness around the real renderer methods.
  const elements = {};
  for (const id of ['status-signal', 'status-wifi', 'status-battery', 'status-time', 'status-bluetooth',
                    'status-location', 'status-notification', 'status-location']) {
    elements[id] = {
      dataset: {}, title: '', innerHTML: '', textContent: '', hidden: false,
      classList: { add() {}, remove() {}, toggle() {} },
      setAttribute() {}, replaceChildren() {}, appendChild() {},
      style: { setProperty() {}, removeProperty() {} },
      querySelector() { return null; },
    };
  }
  const sandbox = {
    console: { log() {}, warn() {} },
    document: {
      getElementById(id) { return elements[id] || null; },
      querySelector() { return null; }, querySelectorAll() { return []; },
      addEventListener() {}, dispatchEvent() {},
      createElement() { return { className: '', style: {}, appendChild() {}, addEventListener() {}, setAttribute() {}, replaceChildren() {} }; },
      body: { classList: { add() {}, remove() {} }, appendChild() {} },
    },
    CustomEvent: function (t, o) { this.type = t; Object.assign(this, o || {}); },
    MutationObserver: function () { this.observe = () => {}; },
    setTimeout, clearTimeout, setInterval, clearInterval,
    performance: { now: () => Date.now() },
    navigator: {}, location: { pathname: '/' },
    bridge: { getPhoneStatus: async () => phoneStatus, call: async () => ({ success: false }) },
    localStorage: { getItem() { return null; }, setItem() {} },
    Date, Math, Number, String, Boolean, JSON, Array, Object,
  };
  sandbox.window = sandbox;
  vm.createContext(sandbox);
  // Execute the whole file; it registers a DOMContentLoaded listener the
  // sandbox never fires, so nothing runs on its own.
  vm.runInContext(SB_SRC + '\nthis.StatusBar = StatusBar;', sandbox);
  const proto = sandbox.StatusBar && sandbox.StatusBar.prototype;
  if (!proto) throw new Error("StatusBar class not exposed");
  const inst = Object.create(proto);
  inst.elements = {};
  for (const [k, v] of Object.entries(elements)) inst.elements[k.replace('status-', '')] = v;
  inst._visible = {};
  inst.state = {
    signalLevel: 0, signalMax: 4, cellularState: 'unknown', mobileNetwork: false, operator: '',
    wifiState: 'unavailable', wifiConnected: false, wifiRadioOn: null, wifiSignal: null,
    mobileDataEnabled: null, networkTech: '', bluetoothOn: null, bluetoothState: 'unknown',
    locationState: 'unknown', batteryLevel: 100, batteryCharging: false,
  };
  inst._setProviderVisible = function (el, visible) {
    const id = Object.keys(elements).find((k) => elements[k] === el);
    if (id) this._visible[id] = !!visible;
    if (el) el.hidden = !visible;
  };
  inst._applySafeZones = function () {};
  inst._assertNoOverlap = function () {};
  inst._acceptBatteryLevel = function () {};
  inst._renderBattery = function () {};
  inst._renderBluetooth = function () {};
  inst._renderLocation = function () {};
  inst._publishCanonicalModel = function () {};
  inst.signalHtml = function () { return elements['status-signal'].innerHTML; };
  return inst;
}

main().catch((e) => { console.error(e); process.exit(1); });
