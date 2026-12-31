// Network first for the app shell; a role-control update cannot keep old JS.
const CACHE_NAME = 'nuxel-camera-v7-m23a-wide-gate';
const ASSETS = ['./', './index.html', './css/camera.css', './js/camera.js',
  './js/capability-model.js', './js/capability-model.json', './manifest.json'];

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_NAME).then(cache => cache.addAll(ASSETS))
  );
  self.skipWaiting();
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys().then(keys => Promise.all(
      keys.filter(k => k.startsWith('nuxel-camera-') && k !== CACHE_NAME)
        .map(k => caches.delete(k))
    ))
  );
  self.clients.claim();
});

self.addEventListener('fetch', event => {
  if (event.request.method !== 'GET' ||
      new URL(event.request.url).origin !== self.location.origin) return;
  // Mission 14: the authenticated MJPEG preview stream is an endless
  // close-delimited response — never clone or cache it.
  if (new URL(event.request.url).pathname.startsWith('/api/')) return;
  if (!new URL(event.request.url).pathname.startsWith(
      new URL(self.registration.scope).pathname)) return;
  event.respondWith(fetch(event.request).then(response => {
    if (response.ok) {
      const copy = response.clone();
      caches.open(CACHE_NAME).then(cache => cache.put(event.request, copy));
    }
    return response;
  }).catch(() => caches.match(event.request)));
});
