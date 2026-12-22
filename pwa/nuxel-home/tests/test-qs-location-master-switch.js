// PHASE H regression: Quick Settings location tile is the GLOBAL master switch.
const fs = require('fs');
const path = require('path');
const vm = require('vm');
let failures = 0;
function check(name, cond, extra) {
  console.log((cond ? 'PASS ' : 'FAIL ') + name + (cond ? '' : '  ' + (extra === undefined ? '' : extra)));
  if (!cond) failures++;
}
const src = fs.readFileSync(path.join(__dirname, '../js/qs.js'), 'utf8');
const classStart = src.indexOf('class QuickSettings');
const bootStart = src.indexOf("\ndocument.addEventListener('DOMContentLoaded'", classStart);
if (classStart < 0 || bootStart < 0) throw new Error('Quick Settings class boundary changed');
const classSrc = src.slice(classStart, bootStart);

function makeCtx(locationStatus, policyCapture) {
  const els = {};
  function el(id) {
    return { id, hidden: false, dataset: {}, title: '', innerHTML: '',
      querySelector(sel) { return sel === '.qs-label' ? (this._label || (this._label = { innerHTML: '' })) : null; } };
  }
  const sandbox = {
    console: { log() {}, warn() {} },
    document: {
      getElementById(id) { return els[id] || (els[id] = el(id)); },
      querySelectorAll() { return []; }, addEventListener() {}, dispatchEvent() {},
      body: { appendChild() {} }, createElement() { return el('x'); },
    },
    CustomEvent: function (t, o) { this.type = t; Object.assign(this, o || {}); },
    setTimeout, clearTimeout, setInterval, clearInterval, navigator: {},
    bridge: {
      call: async (ns, verb, params) => {
        if (ns === 'permissions' && verb === 'check') return { granted: true, denied: false };
        if (ns === 'location' && verb === 'get-status') return locationStatus;
        if (ns === 'location' && verb === 'set-source-policy') { policyCapture.push(params); return { success: true }; }
        return { success: false };
      },
    },
  };
  sandbox.window = sandbox;
  vm.createContext(sandbox);
  vm.runInContext(classSrc + '\nthis.__QS = QuickSettings;', sandbox);
  const qs = Object.create(sandbox.__QS.prototype);
  qs.isOpen = true; qs.expanded = true; qs.state = {};
  qs._updateUI = function () {}; qs._hapticSwitch = function () {};
  return { qs, els };
}

(async () => {
  // Case 1: master=true, gnss=false (network-only). Tile must still be ON
  // because it reflects the GLOBAL master, NOT satellite-only state.
  let status = { success: true, enabled: true, gnss_enabled: false, network_enabled: true,
                 state: 'fixed', fix_kind: 'network', fix_source: 'network' };
  let cap = [];
  let { qs, els } = makeCtx(status, cap);
  await qs._syncLocation();
  check('master ON + gnss OFF => tile still ON (global master, not satellite-only)',
        qs.state.location === true, 'got ' + qs.state.location);
  check('master ON + gnss OFF => tile enabled=true', els['qs-location'].dataset.enabled === 'true');

  // Case 2: master=false (but gnss pref true). Tile must be OFF.
  status = { success: true, enabled: false, gnss_enabled: true, network_enabled: true,
             state: 'disabled' };
  cap = [];
  ({ qs, els } = makeCtx(status, cap));
  await qs._syncLocation();
  check('master OFF + gnss ON => tile OFF (master OFF means all providers off)',
        qs.state.location === false, 'got ' + qs.state.location);

  // Case 3: toggling OFF must set enabled:false (the master), NOT gnss_enabled:false.
  status = { success: true, enabled: true, gnss_enabled: true, network_enabled: false,
             state: 'fixed', fix_kind: 'satellite', fix_source: 'gnss' };
  cap = [];
  ({ qs, els } = makeCtx(status, cap));
  await qs._setLocationEnabled(false);
  check('toggle OFF sends enabled:false (global master)',
        cap.length === 1 && cap[0].enabled === false, JSON.stringify(cap));
  check('toggle OFF does NOT mutate gnss_enabled (preserve provider preference)',
        cap.length === 1 && cap[0].gnss_enabled === undefined, JSON.stringify(cap));

  // Case 4: toggling ON must set enabled:true only, preserving provider prefs.
  cap = [];
  ({ qs, els } = makeCtx({ success: true, enabled: false, gnss_enabled: false, network_enabled: true, state: 'disabled' }, cap));
  await qs._setLocationEnabled(true);
  check('toggle ON sends enabled:true (global master)',
        cap.length === 1 && cap[0].enabled === true, JSON.stringify(cap));
  check('toggle ON does NOT force every provider on (no gnss/network override)',
        cap.length === 1 && cap[0].gnss_enabled === undefined && cap[0].network_enabled === undefined,
        JSON.stringify(cap));

  console.log(failures ? ('FAILURES: ' + failures) : 'ALL PASS');
  process.exit(failures ? 1 : 0);
})();
