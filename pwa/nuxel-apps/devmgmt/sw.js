const CACHE = 'nuxel-devmgmt-v4-hardware120';
const ASSETS = ['./', './index.html', './css/devmgmt.css?v=hardware120', './js/devmgmt.js?v=hardware120',
  './js/devmgmt-parsers.js?v=hardware120', './js/hardware-inspector.js?v=hardware120', './manifest.json',
  '../_shared/sysinfo.js', '../_shared/samples/sys-snapshot.json', './icons/icon-192.png', './icons/icon-512.png', './icons/icon-48.png'];
const assetURLs = new Set(ASSETS.map(p => new URL(p, self.location.href).href));
self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(ASSETS)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k.startsWith('nuxel-devmgmt-') && k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET' || !assetURLs.has(e.request.url)) return;
  e.respondWith(fetch(e.request).catch(() => caches.open(CACHE).then(c => c.match(e.request)).then(h => h || Response.error())));
});
