globalThis.window = globalThis;
globalThis.document = { querySelector: () => ({ content: 'org.nuxel.Home' }), querySelectorAll: () => [] };
globalThis.location = { origin: 'http://127.0.0.1:8000' };
const listeners = [];
globalThis.addEventListener = (t, f) => listeners.push(f);
globalThis.removeEventListener = () => {};
globalThis.postMessage = (m) => {
  setTimeout(() => listeners.forEach((f) => f({ source: globalThis, origin: 'http://127.0.0.1:8000',
    data: { type: 'nuxel-keyring-token', nonce: m.nonce, token: 'TKN-' + m.app_id } })), 5);
};
const mod = await import('./bridge.js');
const t = await mod.NuxelBridge._appBoundToken();
console.log('token=', t);
const token2 = await mod.NuxelBridge._resolveToken();
console.log('resolve=', token2);
