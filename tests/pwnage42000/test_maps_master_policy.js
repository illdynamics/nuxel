// Run from the repository root: node tests/pwnage42000/test_maps_master_policy.js
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const src = fs.readFileSync(process.argv[2] || path.join(__dirname, '../../pwa/nuxel-apps/maps/js/maps.js'), 'utf8');
const start = src.indexOf('  var providerBridgeTries = 0;');
const end = src.indexOf('  /* ---------- boot', start);
assert.ok(start >= 0 && end > start, 'refreshProvider source exists');
async function run(statuses, opts = {}) {
  const calls = [];
  const state = { provider: {} };
  const b = { whenReady: () => true,
    call: async (svc, action, args) => {
      calls.push([svc, action, args]);
      if (action === 'check') return opts.deny ? {denied:true} : {granted:true};
      if (action === 'get-status') return statuses.shift();
      if (action === 'acquire') return opts.consent ? {error_code:'CAPABILITY_DENIED'} :
        {enabled:true, state:'acquiring'};
      if (action === 'set-enabled') return {success:true};
      throw Error('unexpected action ' + action);
    },
    requestCapability: async () => true
  };
  const ctx = vm.createContext({ bridge: () => b, state,
    applyProviderStatus: raw => {state.provider = raw;},
    C: {providerSummary: () => ''}, toast: () => {}, setTimeout,
    persistView: () => {} });
  vm.runInContext(src.slice(start, end), ctx);
  await ctx.refreshProvider(true);
  assert.ok(!calls.some(c => c[1] === 'set-enabled' || (c[2] && c[2].capability === 'location:manage')));
  return { calls, state: state.provider };
}
(async () => {
  for (const status of [{enabled:false, fix:{lat:1,lon:2}}, null, {enabled:'false'}]) {
    const r = await run([status]);
    assert.equal(r.calls.filter(c=>c[1]==='acquire').length, 0);
    assert.equal(r.state.enabled, false);
    assert.equal(r.state.state, 'disabled');
    assert.equal(r.state.fix, undefined);
  }
  const enabled = await run([{enabled:true}], {});
  assert.equal(enabled.calls.filter(c=>c[1]==='acquire').length, 1);
  const revoked = await run([{enabled:true}, {enabled:false}], {consent:true});
  assert.equal(revoked.calls.filter(c=>c[1]==='acquire').length, 1);
  assert.equal(revoked.state.state, 'disabled');
  const denied = await run([{enabled:true}], {deny:true});
  assert.equal(denied.calls.filter(c=>c[1]==='acquire').length, 0);
  // maps-core.js lives in a package with type=module; its classic-script UMD
  // branch publishes on globalThis when loaded by Node from this path.
  require(process.argv[3] || path.join(__dirname, '../../pwa/nuxel-common/maps-core.js'));
  const core = globalThis.NuxelMapsCore;
  const contradictory = core.providerView({enabled:false, state:'fixed', latitude:51, longitude:5,
    last_fix_timestamp:Date.now()/1000, gnss_fix:true}, Date.now()/1000);
  assert.equal(contradictory.state, 'disabled');
  assert.equal(contradictory.fix, null);
  console.log('PASS Maps master policy (7 cases)');
})().catch(err => {console.error(err); process.exitCode = 1;});
