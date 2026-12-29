// Nuxel Calculator service worker - cache-first (the app is fully offline).
const CACHE_NAME = 'nuxel-recorder-v6-usbc-r6';
const ASSETS = [
  './',
  './index.html',
  './css/recorder.css?v=p36502',
  './js/recorder.js?v=usbc-r6',
  './manifest.json',
  '../../nuxel-common/bridge.js',
  './js/recorder-wav.js',
  '../../nuxel-common/theme.css',
  '../../nuxel-common/responsive.css?v=p52000',
  './icons/icon-48.png',
  './icons/icon-72.png',
  './icons/icon-96.png',
  './icons/icon-128.png',
  './icons/icon-144.png',
  './icons/icon-152.png',
  './icons/icon-192.png',
  './icons/icon-384.png',
  './icons/icon-512.png'
];

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_NAME).then(cache =>
      // A single missing optional asset must not break the whole install.
      Promise.all(ASSETS.map(a => cache.add(a).catch(() => null)))
    )
  );
  self.skipWaiting();
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys().then(keys => Promise.all(
      keys.filter(k => k.startsWith('nuxel-recorder-') && k !== CACHE_NAME).map(k => caches.delete(k))
    ))
  );
  self.clients.claim();
});

self.addEventListener('fetch', event => {
  if (event.request.method !== 'GET') return;
  event.respondWith(
    caches.open(CACHE_NAME).then(cache => cache.match(event.request, { ignoreSearch: true })).then(cached => {
      if (cached) return cached;
      return fetch(event.request).then(response => {
        if (response && response.status === 200 && response.type === 'basic') {
          const copy = response.clone();
          caches.open(CACHE_NAME).then(cache => cache.put(event.request, copy));
        }
        return response;
      }).catch(() => cached || Response.error());
    })
  );
});
