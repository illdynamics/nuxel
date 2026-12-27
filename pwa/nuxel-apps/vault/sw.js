// Nuxel Vault service worker: static shell only.
//
// It never caches /api/, /auth/, /rpc, Secret Service results, decrypted items,
// passwords, notes or form state.  Only same-origin GET shell assets are kept.
const CACHE_PREFIX = 'nuxel-vault-';
const CACHE_NAME = 'nuxel-vault-v2-p63000-v100-hardening';
const ASSETS = [
  '/pwa/nuxel-apps/vault/',
  '/pwa/nuxel-apps/vault/index.html',
  '/pwa/nuxel-apps/vault/css/vault.css',
  '/pwa/nuxel-apps/vault/js/app.js',
  '/pwa/nuxel-apps/vault/js/boot-guard.js',
  '/pwa/nuxel-apps/vault/js/archive.js',
  '/pwa/nuxel-apps/vault/js/pwgen.js',
  '/pwa/nuxel-apps/vault/manifest.json',
  '/pwa/nuxel-apps/vault/app.json',
  '/pwa/nuxel-common/bridge.js',
  '/pwa/nuxel-common/responsive.css?v=p63000', '/pwa/nuxel-common/zoom-policy.js?v=p80000',
  '/pwa/nuxel-apps/vault/icons/icon-48.png',
  '/pwa/nuxel-apps/vault/icons/icon-192.png',
  '/pwa/nuxel-apps/vault/icons/icon-512.png',
  '/pwa/nuxel-apps/vault/icons/icon.svg'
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
