// Run the real tile with a pending pre-tap poll and an externally changed AP.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync(require.resolve('../js/qs.js'), 'utf8');
let click, release, enabled = true, polls = 0, refreshes = 0;
const mutations = [];
const tile = {
    dataset: {},
    querySelector: () => ({}),
    addEventListener: (_, handler) => { click = handler; },
};
const context = {
    document: { getElementById: () => tile, addEventListener() {} },
    window: { statusBar: { _pollSharingLinks() { refreshes++; } } },
    setTimeout() {}, clearTimeout() {},
    bridge: { async call(namespace, verb) {
        assert.equal(namespace, 'network');
        if (verb === 'hotspot-status') {
            if (++polls === 1) return new Promise(resolve => { release = resolve; });
        } else {
            mutations.push(verb);
            enabled = verb === 'hotspot-start';
        }
        return { success: true, enabled, clients: 0 };
    } },
};
const QS = vm.runInNewContext(source.slice(0, source.indexOf('\ndocument.addEventListener')) +
    '\nQuickSettings', context);
(async () => {
    QS.prototype._buildHotspotTile.call({ _osdNotice() {} });
    await Promise.all([click(), click()]);
    assert.equal(tile.dataset.enabled, 'false');
    release({ success: true, enabled: true });
    await new Promise(resolve => setImmediate(resolve));
    assert.equal(tile.dataset.enabled, 'false');
    await click();
    assert.equal(tile.dataset.hotspot, 'on');
    enabled = false;
    await click();
    assert.deepEqual(mutations, ['hotspot-stop', 'hotspot-start', 'hotspot-start']);
    assert.equal(refreshes, 3);
    console.log('PASS hotspot initial poll, double tap, restart and external stop');
})().catch(err => { console.error(err); process.exitCode = 1; });
