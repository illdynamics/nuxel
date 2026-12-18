'use strict';
// Offline harness for pwa/nuxel-apps/settings/hardware-settings.js — verifies
// the Bluetooth wizard renders live device facts (type/signal/flags), offers
// Untrust for a trusted device, and shows the soundd media audio output.
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const assert = require('assert');

const code = fs.readFileSync(path.join(__dirname, '..', '..', 'pwa', 'nuxel-apps', 'settings', 'hardware-settings.js'), 'utf8');

function makeEl(id) {
  const el = {
    id, textContent: '', disabled: false, innerHTML: '', children: [], className: '',
    listeners: {},
    addEventListener(k, fn) { this.listeners[k] = fn; },
    appendChild(c) { this.children.push(c); return c; },
    querySelectorAll() { return this.children; },
  };
  return el;
}
const ids = ['bt-state','bt-detail','bt-devices','bt-device-actions','bt-action-result',
  'bt-refresh','bt-power','bt-scan','bt-list','bt-refresh',
  'bt-audio-state','bt-audio-devices','bt-audio-detail','bt-audio-refresh'];
const els = {};
ids.forEach((id) => { els[id] = makeEl(id); });
const document = {
  readyState: 'complete',
  getElementById: (id) => els[id] || null,
  createElement: (tag) => makeEl(tag + '-' + Math.random()),
  addEventListener: () => {},
};
const calls = [];
const bridge = {
  call(ns, verb, params) {
    calls.push([ns, verb, params]);
    if (ns === 'bluetooth' && verb === 'status') {
      return Promise.resolve({ success: true, state: 'ready', adapter_present: true, powered: true,
        hci_devices: ['hci0'], rfkill_present: true, rfkill_soft_blocked: false, firmware_present: true });
    }
    if (ns === 'bluetooth' && verb === 'list-devices') {
      return Promise.resolve({ success: true, devices: [
        { mac: 'AA:BB:CC:DD:EE:FF', alias: 'JBL Charge 4', connected: true, paired: true, trusted: true,
          icon: 'audio-card', rssi: -55, class: 786956 },
      ]});
    }
    if (ns === 'bluetooth' && verb === 'trust') {
      return Promise.resolve({ success: true });
    }
    if (ns === 'audio' && verb === 'status') {
      return Promise.resolve({ success: true,
        selected_output: { stable_id: 'pipewire:bluez_output.aa_bb_cc_dd_ee_ff.1', description: 'JBL Charge 4', kind: 'bluetooth', volume_percent: 35 },
        outputs: [
          { stable_id: 'pipewire:bluez_output.aa_bb_cc_dd_ee_ff.1', description: 'JBL Charge 4', kind: 'bluetooth', available: true, volume_percent: 35 },
          { stable_id: 'alsa:beyond-madera:rdma1', description: 'Phone speaker', kind: 'speaker', available: true, volume_percent: 80 },
        ],
        output_policy: { mode: 'manual' } });
    }
    return Promise.resolve({ success: true });
  },
};
const window = { NuxelBridge: bridge };
window.window = window;
const ctx = { window, document, console, setTimeout, clearTimeout, Promise, Array, Object, Math, String };
vm.createContext(ctx);
vm.runInContext(code, ctx);

setTimeout(() => {
  try {
    const lines = els['bt-devices'].textContent;
    assert(lines.includes('JBL Charge 4'), 'alias in list: ' + lines);
    assert(lines.includes('type=audio-card'), 'type derived from icon: ' + lines);
    assert(lines.includes('signal=-55 dBm'), 'signal shown: ' + lines);
    assert(lines.includes('connected,paired,trusted'), 'flags shown: ' + lines);
    // Buttons for a connected+trusted device: Pair & connect / Disconnect / Untrust / Forget (no Trust/Pair)
    const labels = [];
    els['bt-device-actions'].children.forEach(function (row) {
      row.children.forEach(function (b) { labels.push(b.textContent); });
    });
    assert(labels.some((l) => l.startsWith('Untrust ')), 'untrust offered: ' + labels.join('|'));
    assert(!labels.some((l) => l.startsWith('Trust ') && !l.startsWith('Untrust ')), 'no Trust for trusted: ' + labels.join('|'));
    assert(labels.some((l) => l.startsWith('Disconnect ')), 'disconnect offered: ' + labels.join('|'));
    assert(!labels.some((l) => l.startsWith('Connect ')), 'connect hidden when connected: ' + labels.join('|'));
    // Trigger untrust: it must call bluetooth.trust with trusted=false.
    let untrustBtn = null;
    els['bt-device-actions'].children.forEach(function (row) {
      row.children.forEach(function (b) { if (b.textContent.indexOf('Untrust ') === 0) untrustBtn = b; });
    });
    untrustBtn.listeners.click();
    setTimeout(() => {
      try {
        const t = calls.filter((c) => c[0] === 'bluetooth' && c[1] === 'trust').pop();
        assert(t && t[2].trusted === false, 'untrust sent trusted=false: ' + JSON.stringify(t));
        const audio = els['bt-audio-state'].textContent;
        assert(audio.includes('JBL Charge 4'), 'selected Bluetooth output shown: ' + audio);
        assert(audio.includes('Bluetooth outs : JBL Charge 4'), 'available Bluetooth output listed: ' + audio);
        console.log('bluetooth wizard js: PASS');
      } catch (e) { console.error(e.message); process.exit(1); }
    }, 30);
  } catch (e) { console.error(e.message); process.exit(1); }
}, 30);
