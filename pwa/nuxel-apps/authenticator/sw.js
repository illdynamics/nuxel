// Nuxel Authenticator service worker: static shell only.
//
// It MUST NOT cache /api/, /rpc, /auth/, Secret Service results, decrypted
// vault content, TOTP codes, QR enrollment payloads or form state.
const CACHE_PREFIX = 'nuxel-authenticator-';
const CACHE_NAME = 'nuxel-authenticator-v4-p63000-v100-hardening';
const ASSETS = [
  './', 'index.html', 'css/authenticator.css', 'js/authenticator.js', 'js/totp.js',
  'js/vault.js', 'vendor/jsQR.js', 'vendor/jsQR.LICENSE.txt',
  'samples/otpauth-examples.json', '../../nuxel-common/bridge.js', '../../nuxel-common/responsive.css?v=p52000', '../../nuxel-common/zoom-policy.js?v=p80000', 'manifest.json',
  'icons/icon-48.png', 'icons/icon-72.png', 'icons/icon-96.png', 'icons/icon-128.png',
  'icons/icon-144.png', 'icons/icon-152.png', 'icons/icon-192.png', 'icons/icon-384.png',
  'icons/icon-512.png', 'icons/icon.svg'
];
const STATIC_URLS = ASSETS.map((asset) => new URL(asset, self.registration.scope).href);
const STATIC_SET = new Set(STATIC_URLS);
self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE_NAME).then((c) => c.addAll(STATIC_URLS)));
  self.skipWaiting();
});
self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys().then((keys) =>
    Promise.all(keys.filter((k) => k.startsWith(CACHE_PREFIX) && k !== CACHE_NAME).map((k) => caches.delete(k)))));
  self.clients.claim();
});
self.addEventListener('fetch', (e) => {
  const req = e.request;
  const url = new URL(req.url);
  if (req.method !== 'GET') return;
  if (url.origin !== self.location.origin) return;
  if (url.pathname.indexOf('/api/') === 0 || url.pathname.indexOf('/rpc') === 0 ||
      url.pathname.indexOf('/auth/') === 0) return;
  if (!STATIC_SET.has(url.href)) return;
  e.respondWith(
    caches.open(CACHE_NAME).then(async (c) => {
      const cached = await c.match(req);
      if (cached) return cached;
      const res = await fetch(req);
      if (res && res.status === 200 && res.type === 'basic') {
        await c.put(req, res.clone());
      }
      return res;
    })
  );
});
