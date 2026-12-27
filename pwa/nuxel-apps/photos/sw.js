// Nuxel Calculator service worker - cache-first (the app is fully offline).
const CACHE_NAME = 'nuxel-photos-v9-m15-video';
const ASSETS = [
  './',
  './index.html',
  './css/photos.css',
  './js/photos.js',
  './manifest.json',
  '../../nuxel-common/bridge.js',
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
      keys.filter(k => k !== CACHE_NAME).map(k => caches.delete(k))
    ))
  );
  self.clients.claim();
});

self.addEventListener('fetch', event => {
  if (event.request.method !== 'GET') return;
  const url = new URL(event.request.url);
  // The bridge is a separate origin with bearer-protected media. Never cache
  // its responses or intercept its authorization boundary.
  if (url.origin !== self.location.origin) return;
  const appShell = event.request.mode === 'navigate' || /\.(?:html|js|css)$/.test(url.pathname);
  if (appShell) {
    event.respondWith(fetch(event.request, { cache: 'no-store' }).then(response => {
      if (response && response.ok && response.type === 'basic') {
        const copy = response.clone();
        event.waitUntil(caches.open(CACHE_NAME).then(cache => cache.put(event.request, copy)));
      }
      return response;
    }).catch(() => caches.match(event.request)));
    return;
  }
  event.respondWith(
    caches.match(event.request).then(cached => {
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
