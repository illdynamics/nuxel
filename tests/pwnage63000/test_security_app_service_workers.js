// Security regression: each worker owns only its static cache and never handles API data.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const root = path.resolve(__dirname, '../..');
(async () => {
  for (const app of ['authenticator', 'vault']) {
    const origin = 'http://127.0.0.1:8080';
    const scope = origin + '/pwa/nuxel-apps/' + app + '/';
    const handlers = {}, deleted = [], preloaded = [];
    let opened = '';
    const cache = { addAll: async urls => preloaded.push(...urls), match: async () => ({status: 200}), put: async () => {} };
    const context = { URL, Set, Promise, self: {
      registration: {scope}, location: {origin}, addEventListener: (type, f) => {handlers[type] = f;},
      skipWaiting() {}, clients: {claim() {}}
    }, caches: {open: async name => {opened = name; return cache;},
      keys: async () => ['nuxel-' + app + '-old', 'nuxel-home-keep', 'unrelated-cache'],
      delete: async k => {deleted.push(k);}
    }, fetch: async () => {throw Error('unexpected network fetch');} };
    vm.runInNewContext(fs.readFileSync(path.join(root, 'pwa/nuxel-apps', app, 'sw.js'), 'utf8'), context);
    let work;
    handlers.install({waitUntil(p) {work = p;}}); await work;
    assert(preloaded.includes(scope + 'index.html'));
    assert(preloaded.includes(origin + '/pwa/nuxel-common/bridge.js'));
    assert(!preloaded.includes(origin + '/'));
    handlers.activate({waitUntil(p) {work = p;}}); await work;
    assert.deepEqual(deleted, ['nuxel-' + app + '-old']);
    for (const [url, method, shouldHandle] of [
      [origin + '/api/v1/keyring', 'GET', false], [origin + '/rpc', 'GET', false],
      [origin + '/auth/token', 'GET', false], [scope + 'secret.json', 'GET', false],
      [scope + 'index.html?token=test-only', 'GET', false],
      [scope + 'index.html', 'POST', false], [scope + 'index.html', 'GET', true]
    ]) {
      let response;
      handlers.fetch({request: {url, method}, respondWith(p) {response = p;}});
      assert.equal(Boolean(response), shouldHandle, app + ': ' + url + ' ' + method);
      if (response) await response;
    }
    assert(opened.startsWith('nuxel-' + app + '-'));
    console.log('PASS isolated static cache: ' + app);
  }
})().catch(err => {console.error(err); process.exitCode = 1;});
